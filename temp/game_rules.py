"""Core rules, deterministic map generation, combat, and turn logic for Territory Wars: Conquest."""

from __future__ import annotations

import math
import random
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

MAX_ROUNDS = 25
GRID_SIZE = 12
CORNERS: List[Tuple[int, int]] = [
    (0, 0),
    (0, GRID_SIZE - 1),
    (GRID_SIZE - 1, GRID_SIZE - 1),
    (GRID_SIZE - 1, 0),
]
ACTION_COSTS: Dict[str, int] = {
    "move": 1,
    "attack": 3,
    "recruit": 3,
    "fort": 2,
}
AI_DEFAULT_NAMES = ["", "Grimjaw", "Sigrun", "Thorne"]
AI_STYLES = ["Aggressive", "Defensive", "Economic"]
MAP_KINDS = ["Highlands", "Archipelago", "Fortress", "Wildwood"]
TERRAIN_DEFENSE = [0, 2, 4]  # Plains, Forest, Mountain
TERRAIN_CLAIM_EXTRA = [0, 1, 2]  # Plains +0, Forest +1, Mountain +2


def neighbors(r: int, c: int) -> List[Tuple[int, int]]:
    """Return orthogonal in-bounds neighbors for (r, c)."""
    out: List[Tuple[int, int]] = []
    if r > 0:
        out.append((r - 1, c))
    if r + 1 < GRID_SIZE:
        out.append((r + 1, c))
    if c > 0:
        out.append((r, c - 1))
    if c + 1 < GRID_SIZE:
        out.append((r, c + 1))
    return out


def cell_name(idx: int) -> str:
    """Return algebraic coordinate name (e.g. A1..L12) for cell index."""
    return f"{chr(65 + (idx % GRID_SIZE))}{(idx // GRID_SIZE) + 1}"


def roll_d20() -> int:
    """Roll a 20-sided die (1..20)."""
    return random.randint(1, 20)


def action_cost(game: Dict[str, Any], action: Dict[str, Any]) -> int:
    """Compute energy cost for a given action."""
    if action["k"] == "claim":
        terrain = game["cells"][action["b"]]["t"]
        return 2 + TERRAIN_CLAIM_EXTRA[terrain]
    return ACTION_COSTS[action["k"]]


def calc_energy(game: Dict[str, Any], player_idx: int) -> int:
    """Compute turn energy: 4 + floor(sqrt(lands)) + floor(forests / 2), capped at 14."""
    owned = [c for c in game["cells"] if c["o"] == player_idx]
    forests = sum(1 for c in owned if c["t"] == 1)
    return min(14, 4 + int(math.sqrt(len(owned))) + (forests // 2))


def _imul32(a: int, b: int) -> int:
    """32-bit signed integer multiplication matching JS Math.imul."""
    res = (a * b) & 0xFFFFFFFF
    return res - 0x100000000 if res & 0x80000000 else res


def make_seeded_rng(seed: str):
    """Deterministic Mulberry32-style PRNG matching the original JS implementation."""
    h = 1779033703
    for ch in seed:
        h = _imul32(h ^ ord(ch), 3432918353)

    def _next() -> float:
        nonlocal h
        h = (h + 0x6D2B79F5) & 0xFFFFFFFF
        if h & 0x80000000:
            h -= 0x100000000
        hu = h & 0xFFFFFFFF
        t = _imul32(hu ^ (hu >> 15), 1 | hu)
        tu = t & 0xFFFFFFFF
        t = (t + _imul32(tu ^ (tu >> 7), 61 | tu)) ^ t
        tu2 = t & 0xFFFFFFFF
        return ((tu2 ^ (tu2 >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return _next


def gen_map(seed: str, kind: str = "Random") -> Tuple[List[List[int]], str]:
    """Generate a 12x12 terrain grid where all 4 corners are mutually reachable."""
    profiles = {
        "Highlands": (0.10, 0.30, 0.05, 0),
        "Archipelago": (0.10, 0.05, 0.30, 0),
        "Fortress": (0.08, 0.08, 0.06, 1),
        "Wildwood": (0.35, 0.08, 0.06, 0),
    }

    for attempt in range(30):
        rng = make_seeded_rng(f"{seed}{attempt}")
        chosen_kind = MAP_KINDS[int(rng() * 4)] if kind == "Random" else kind
        pr = profiles.get(chosen_kind, profiles["Highlands"])
        grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

        def place_blobs(terrain_id: int, density: float) -> None:
            count = round(density * GRID_SIZE * GRID_SIZE / 4)
            for _ in range(count):
                r = int(rng() * GRID_SIZE)
                c = int(rng() * GRID_SIZE)
                length = 2 + int(rng() * 4)
                for _ in range(length):
                    grid[r][c] = terrain_id
                    nbs = neighbors(r, c)
                    r, c = nbs[int(rng() * len(nbs))]

        place_blobs(1, pr[0])  # Forest
        place_blobs(2, pr[1])  # Mountain
        place_blobs(3, pr[2])  # Water

        if pr[3]:
            # Fortress walls with 2-tile gates
            for _ in range(3):
                horizontal = rng() < 0.5
                line = 3 + int(rng() * 6)
                gate = 2 + int(rng() * 8)
                for j in range(1, GRID_SIZE - 1):
                    if j != gate and j != gate + 1:
                        if horizontal:
                            grid[line][j] = 4
                        else:
                            grid[j][line] = 4

        # Clear 2x2 spawn corners
        for cr, cc in CORNERS:
            for a in range(2):
                for b in range(2):
                    rr = cr - a if cr else a
                    cc2 = cc - b if cc else b
                    grid[rr][cc2] = 0

        # Flood-fill reachability check across passable terrain (t < 3)
        seen = {(0, 0)}
        stack = [(0, 0)]
        while stack:
            r, c = stack.pop()
            for nr, nc in neighbors(r, c):
                if grid[nr][nc] < 3 and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    stack.append((nr, nc))

        if all(corner in seen for corner in CORNERS):
            return grid, chosen_kind

    return [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)], "Plains"


def new_game(match_data: Dict[str, Any], code: str, rematch_salt: str = "") -> Dict[str, Any]:
    """Create a fresh game state dict from match lobby metadata."""
    grid, map_kind = gen_map(code + rematch_salt, match_data.get("map", "Random"))
    players: List[Dict[str, Any]] = [
        {"id": p["id"], "name": p["name"], "ai": False, "dead": False}
        for p in match_data["players"]
    ]
    for i in range(len(players), 4):
        players.append(
            {
                "id": f"ai{i}",
                "name": AI_DEFAULT_NAMES[i],
                "ai": True,
                "dead": False,
            }
        )

    style_setting = match_data.get("style", "Mixed")
    iq_setting = int(match_data.get("iq", 2))
    for i, p in enumerate(players):
        if p["ai"]:
            p["style"] = AI_STYLES[i % 3] if style_setting == "Mixed" else style_setting
            p["iq"] = iq_setting

    cells: List[Dict[str, int]] = []
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            cells.append({"t": grid[r][c], "o": -1, "u": 0, "f": 0})

    for i, _ in enumerate(players):
        cr, cc = CORNERS[i]
        cell = cells[cr * GRID_SIZE + cc]
        cell["o"] = i
        cell["u"] = 4
        cell["f"] = 1

    game: Dict[str, Any] = {
        "id": uuid.uuid4().hex[:12],
        "code": code,
        "map": map_kind,
        "cells": cells,
        "ps": players,
        "turn": 0,
        "round": 1,
        "en": 0,
        "em": 0,
        "ts": time.time(),
        "log": [f"The war begins on the {map_kind} map."],
        "over": None,
        "dice": None,
        "v": 1,
    }
    game["em"] = game["en"] = calc_energy(game, 0)
    return game


def legal_actions(game: Dict[str, Any], player_idx: int) -> List[Dict[str, Any]]:
    """Return all legal actions affordable with the current turn's energy."""
    actions: List[Dict[str, Any]] = []
    cells = game["cells"]
    for i, cell in enumerate(cells):
        if cell["o"] != player_idx:
            continue
        if cell["u"] < 8:
            actions.append({"k": "recruit", "a": i})
        if cell["f"] < 3:
            actions.append({"k": "fort", "a": i})
        r, c = divmod(i, GRID_SIZE)
        for nr, nc in neighbors(r, c):
            j = nr * GRID_SIZE + nc
            target = cells[j]
            if target["t"] >= 3:
                continue
            if target["o"] == -1:
                if cell["u"] > 1:
                    actions.append({"k": "claim", "a": i, "b": j})
            elif target["o"] == player_idx:
                if cell["u"] > 1 and target["u"] < cell["u"]:
                    actions.append({"k": "move", "a": i, "b": j})
            else:
                if cell["u"] > 1:
                    actions.append({"k": "attack", "a": i, "b": j})

    return [act for act in actions if action_cost(game, act) <= game["en"]]


def apply_action(game: Dict[str, Any], action: Dict[str, Any]) -> None:
    """Mutate game state in place to execute a legal action."""
    src = game["cells"][action["a"]]
    dst = game["cells"][action["b"]] if action.get("b") is not None else None
    player_idx = src["o"]
    name = game["ps"][player_idx]["name"]

    game["en"] -= action_cost(game, action)
    kind = action["k"]

    if kind == "recruit":
        src["u"] += 2
    elif kind == "fort":
        src["f"] += 1
    elif kind == "claim":
        src["u"] -= 1
        dst["o"] = player_idx
        dst["u"] = 1
        game["log"].insert(0, f"{name} claims ground.")
    elif kind == "move":
        dst["u"] += src["u"] - 1
        src["u"] = 1
    elif kind == "attack":
        attackers = src["u"] - 1
        ra = roll_d20()
        rd = roll_d20()
        atk_total = attackers * 3 + ra
        def_total = dst["u"] * 3 + TERRAIN_DEFENSE[dst["t"]] + dst["f"] * 3 + rd
        src["u"] = 1
        defender_idx = dst["o"]
        game["dice"] = {
            "id": uuid.uuid4().hex[:10],
            "a": ra,
            "d": rd,
            "A": atk_total,
            "D": def_total,
            "by": player_idx,
            "to": defender_idx,
        }
        if atk_total > def_total:
            dst["o"] = player_idx
            dst["u"] = max(1, attackers - math.ceil(dst["u"] / 2))
            dst["f"] = max(0, dst["f"] - 1)
            game["log"].insert(0, f"{name} wins the clash (d20 {ra} vs {rd}).")
        else:
            dst["u"] = max(1, dst["u"] - (attackers // 2))
            game["log"].insert(0, f"{name} is repelled (d20 {ra} vs {rd}).")

    del game["log"][30:]

    # Eliminate players who no longer control any land
    for i, player in enumerate(game["ps"]):
        if not player.get("dead") and not any(c["o"] == i for c in game["cells"]):
            player["dead"] = True


def end_turn(game: Dict[str, Any]) -> None:
    """Advance to the next living commander, update round & energy, or finish the war."""
    while True:
        game["turn"] = (game["turn"] + 1) % 4
        if game["turn"] == 0:
            game["round"] += 1
        if not game["ps"][game["turn"]].get("dead"):
            break

    alive = [i for i, p in enumerate(game["ps"]) if not p.get("dead")]

    def land_count(idx: int) -> int:
        return sum(1 for c in game["cells"] if c["o"] == idx)

    if len(alive) < 2 or game["round"] > MAX_ROUNDS:
        alive.sort(key=land_count, reverse=True)
        game["over"] = alive[0] if alive else 0
        return

    game["em"] = game["en"] = calc_energy(game, game["turn"])
    game["ts"] = time.time()
