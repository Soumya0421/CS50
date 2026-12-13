import math, random, time, uuid

MAX_ROUNDS, GRID_SIZE, NUM_PLAYERS = 25, 12, 4
CORNERS = [(0, 0), (0, GRID_SIZE - 1), (GRID_SIZE - 1, GRID_SIZE - 1), (GRID_SIZE - 1, 0)]
ACTION_COSTS = {"move": 1, "attack": 3, "recruit": 3, "fort": 2, "claim_base": 2}
AI_DEFAULT_NAMES = ["", "Grimjaw", "Sigrun", "Thorne"]
AI_STYLES = ["Aggressive", "Defensive", "Economic"]
MAP_KINDS = ["Highlands", "Archipelago", "Fortress", "Wildwood"]
MAP_PROFILES = {"Highlands": (0.10, 0.30, 0.05, 0), "Archipelago": (0.10, 0.05, 0.30, 0), "Fortress": (0.08, 0.08, 0.06, 1), "Wildwood": (0.35, 0.08, 0.06, 0)}
TERRAIN_DEFENSE, TERRAIN_CLAIM_EXTRA = [0, 2, 4], [0, 1, 2]
BASE_ENERGY, MAX_ENERGY, RECRUIT_AMOUNT, MAX_TROOPS, MAX_FORT = 4, 14, 2, 8, 3
START_TROOPS, START_FORT, TROOP_MULT, FORT_MULT, DICE_SIDES, LOG_LIMIT = 4, 1, 3, 3, 20, 30

def neighbors(r, c, grid_size=GRID_SIZE):
    return [(nr, nc) for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if 0 <= nr < grid_size and 0 <= nc < grid_size]

def cell_name(idx, grid_size=GRID_SIZE):
    return f"{chr(65 + (idx % grid_size))}{(idx // grid_size) + 1}"

def roll_d20(sides=DICE_SIDES):
    return random.randint(1, sides)

def action_cost(game, action, costs=ACTION_COSTS, claim_extra=TERRAIN_CLAIM_EXTRA):
    return costs["claim_base"] + claim_extra[game["cells"][action["b"]]["t"]] if action["k"] == "claim" else costs[action["k"]]

def calc_energy(game, player_idx, base=BASE_ENERGY, cap=MAX_ENERGY):
    owned = [c for c in game["cells"] if c["o"] == player_idx]
    return min(cap, base + int(math.sqrt(len(owned))) + (sum(1 for c in owned if c["t"] == 1) // 2))

def _imul32(a, b):
    res = (a * b) & 0xFFFFFFFF
    return res - 0x100000000 if res & 0x80000000 else res

def make_seeded_rng(seed):
    h = 1779033703
    for ch in seed: h = _imul32(h ^ ord(ch), 3432918353)
    def _next():
        nonlocal h
        h = (h + 0x6D2B79F5) & 0xFFFFFFFF
        if h & 0x80000000: h -= 0x100000000
        hu = h & 0xFFFFFFFF
        t = _imul32(hu ^ (hu >> 15), 1 | hu)
        tu = t & 0xFFFFFFFF
        t = (t + _imul32(tu ^ (tu >> 7), 61 | tu)) ^ t
        return (((t & 0xFFFFFFFF) ^ ((t & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 4294967296.0
    return _next

def gen_map(seed, kind="Random", grid_size=GRID_SIZE, profiles=MAP_PROFILES, max_attempts=30):
    corners = [(0, 0), (0, grid_size - 1), (grid_size - 1, grid_size - 1), (grid_size - 1, 0)]
    for attempt in range(max_attempts):
        rng = make_seeded_rng(f"{seed}{attempt}")
        chosen_kind = MAP_KINDS[int(rng() * 4)] if kind == "Random" else kind
        pr = profiles.get(chosen_kind, profiles["Highlands"])
        grid = [[0 for _ in range(grid_size)] for _ in range(grid_size)]
        for tid, density in ((1, pr[0]), (2, pr[1]), (3, pr[2])):
            for _ in range(round(density * grid_size * grid_size / 4)):
                r, c = int(rng() * grid_size), int(rng() * grid_size)
                for _ in range(2 + int(rng() * 4)):
                    grid[r][c] = tid; nbs = neighbors(r, c, grid_size); r, c = nbs[int(rng() * len(nbs))]
        if pr[3]:
            for _ in range(3):
                horiz, line, gate = rng() < 0.5, 3 + int(rng() * 6), 2 + int(rng() * 8)
                for j in range(1, grid_size - 1):
                    if j != gate and j != gate + 1:
                        if horiz: grid[line][j] = 4
                        else: grid[j][line] = 4
        for cr, cc in corners:
            for a in range(2):
                for b in range(2): grid[cr - a if cr else a][cc - b if cc else b] = 0
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            r, c = stack.pop()
            for nr, nc in neighbors(r, c, grid_size):
                if grid[nr][nc] < 3 and (nr, nc) not in seen: seen.add((nr, nc)); stack.append((nr, nc))
        if all(corner in seen for corner in corners): return grid, chosen_kind
    return [[0 for _ in range(grid_size)] for _ in range(grid_size)], "Plains"

def new_game(match_data, code, rematch_salt="", grid_size=GRID_SIZE, start_troops=START_TROOPS, start_fort=START_FORT):
    grid, map_kind = gen_map(code + rematch_salt, match_data.get("map", "Random"), grid_size=grid_size)
    players = [{"id": p["id"], "name": p["name"], "ai": False, "dead": False} for p in match_data["players"]]
    for i in range(len(players), NUM_PLAYERS): players.append({"id": f"ai{i}", "name": AI_DEFAULT_NAMES[i], "ai": True, "dead": False})
    style_setting, iq_setting = match_data.get("style", "Mixed"), int(match_data.get("iq", 2))
    for i, p in enumerate(players):
        if p["ai"]: p["style"], p["iq"] = (AI_STYLES[i % 3] if style_setting == "Mixed" else style_setting), iq_setting
    cells = [{"t": grid[r][c], "o": -1, "u": 0, "f": 0} for r in range(grid_size) for c in range(grid_size)]
    for i in range(len(players)):
        cr, cc = CORNERS[i]; cell = cells[cr * grid_size + cc]; cell["o"], cell["u"], cell["f"] = i, start_troops, start_fort
    game = {"id": uuid.uuid4().hex[:12], "code": code, "map": map_kind, "cells": cells, "ps": players, "turn": 0, "round": 1, "en": 0, "em": 0, "ts": time.time(), "log": [f"The war begins on the {map_kind} map."], "over": None, "dice": None, "v": 1}
    game["em"] = game["en"] = calc_energy(game, 0)
    return game

def legal_actions(game, player_idx, max_troops=MAX_TROOPS, max_fort=MAX_FORT, grid_size=GRID_SIZE):
    actions, cells = [], game["cells"]
    for i, cell in enumerate(cells):
        if cell["o"] != player_idx: continue
        if cell["u"] < max_troops: actions.append({"k": "recruit", "a": i})
        if cell["f"] < max_fort: actions.append({"k": "fort", "a": i})
        r, c = divmod(i, grid_size)
        for nr, nc in neighbors(r, c, grid_size):
            j = nr * grid_size + nc; target = cells[j]
            if target["t"] >= 3: continue
            if target["o"] == -1 and cell["u"] > 1: actions.append({"k": "claim", "a": i, "b": j})
            elif target["o"] == player_idx and cell["u"] > 1 and target["u"] < cell["u"]: actions.append({"k": "move", "a": i, "b": j})
            elif target["o"] != player_idx and target["o"] != -1 and cell["u"] > 1: actions.append({"k": "attack", "a": i, "b": j})
    return [act for act in actions if action_cost(game, act) <= game["en"]]

def apply_action(game, action, recruit_amt=RECRUIT_AMOUNT, troop_mult=TROOP_MULT, fort_mult=FORT_MULT, log_limit=LOG_LIMIT):
    src, dst = game["cells"][action["a"]], (game["cells"][action["b"]] if action.get("b") is not None else None)
    player_idx, kind = src["o"], action["k"]
    name = game["ps"][player_idx]["name"]
    game["en"] -= action_cost(game, action)
    if kind == "recruit": src["u"] += recruit_amt
    elif kind == "fort": src["f"] += 1
    elif kind == "claim": src["u"] -= 1; dst["o"], dst["u"] = player_idx, 1; game["log"].insert(0, f"{name} claims ground.")
    elif kind == "move": dst["u"] += src["u"] - 1; src["u"] = 1
    elif kind == "attack":
        attackers, ra, rd = src["u"] - 1, roll_d20(), roll_d20()
        atk_total, def_total = attackers * troop_mult + ra, dst["u"] * troop_mult + TERRAIN_DEFENSE[dst["t"]] + dst["f"] * fort_mult + rd
        src["u"], defender_idx = 1, dst["o"]
        game["dice"] = {"id": uuid.uuid4().hex[:10], "a": ra, "d": rd, "A": atk_total, "D": def_total, "by": player_idx, "to": defender_idx}
        if atk_total > def_total: dst["o"], dst["u"], dst["f"] = player_idx, max(1, attackers - math.ceil(dst["u"] / 2)), max(0, dst["f"] - 1); game["log"].insert(0, f"{name} wins the clash (d20 {ra} vs {rd}).")
        else: dst["u"] = max(1, dst["u"] - (attackers // 2)); game["log"].insert(0, f"{name} is repelled (d20 {ra} vs {rd}).")
    del game["log"][log_limit:]
    for i, player in enumerate(game["ps"]):
        if not player.get("dead") and not any(c["o"] == i for c in game["cells"]): player["dead"] = True

def end_turn(game, max_rounds=MAX_ROUNDS, num_players=NUM_PLAYERS):
    while True:
        game["turn"] = (game["turn"] + 1) % num_players
        if game["turn"] == 0: game["round"] += 1
        if not game["ps"][game["turn"]].get("dead"): break
    alive = [i for i, p in enumerate(game["ps"]) if not p.get("dead")]
    if len(alive) < 2 or game["round"] > max_rounds:
        alive.sort(key=lambda idx: sum(1 for c in game["cells"] if c["o"] == idx), reverse=True)
        game["over"] = alive[0] if alive else 0; return
    game["em"] = game["en"] = calc_energy(game, game["turn"])
    game["ts"] = time.time()