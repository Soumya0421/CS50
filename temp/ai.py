"""Territory Wars AI opponents: personalities are weight sets, intelligence is noise + tactics."""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Optional

from game_rules import GRID_SIZE, TERRAIN_DEFENSE, action_cost, neighbors

WEIGHTS: Dict[str, List[float]] = {
    "Aggressive": [1.2, 2.5, 0.5, 0.3, 1.2, 1.0],
    "Defensive": [0.8, 0.6, 0.6, 2.0, 1.0, 1.0],
    "Economic": [1.4, 0.6, 2.2, 0.8, 0.6, 1.2],
}

TAUNTS: List[str] = [
    "Your walls will crumble!",
    "Bend the knee.",
    "The map will bear my banner.",
    "Is that all you have?",
    "Steel answers steel.",
]


def random_taunt() -> str:
    """Pick a random AI taunt line."""
    return random.choice(TAUNTS)


def extract_features(game: Dict[str, Any], action: Dict[str, Any], player_idx: int) -> List[float]:
    """Compute the 6-element heuristic feature vector for a candidate action."""
    cells = game["cells"]
    src = cells[action["a"]]
    dst = cells[action["b"]] if action.get("b") is not None else None

    def enemy_adj_ratio(idx: int) -> float:
        r, c = divmod(idx, GRID_SIZE)
        count = 0
        for nr, nc in neighbors(r, c):
            owner = cells[nr * GRID_SIZE + nc]["o"]
            if owner >= 0 and owner != player_idx:
                count += 1
        return count / 4.0

    feats = [0.0, 0.0, 0.0, 0.0, 0.0, -action_cost(game, action) / 10.0]
    kind = action["k"]

    if kind == "claim":
        feats[0] = 1.0
        feats[2] = 0.8 if dst["t"] == 1 else (0.3 if dst["t"] == 2 else 0.5)
    elif kind == "attack":
        atk_exp = (src["u"] - 1) * 3 + 10.5
        def_exp = dst["u"] * 3 + TERRAIN_DEFENSE[dst["t"]] + dst["f"] * 3 + 10.5
        win_prob = 1.0 / (1.0 + math.exp(-(atk_exp - def_exp) / 4.0))
        feats[0] = win_prob
        feats[1] = win_prob
        feats[4] = win_prob * dst["u"] / 6.0
    elif kind == "recruit":
        feats[3] = enemy_adj_ratio(action["a"]) + 0.1
        feats[4] = 0.5
    elif kind == "fort":
        feats[3] = enemy_adj_ratio(action["a"]) * 1.2
        feats[4] = 0.2
    else:  # move
        feats[4] = 0.1 + enemy_adj_ratio(action["b"]) * 0.5

    return feats


def choose_action(
    game: Dict[str, Any],
    player_idx: int,
    moves: List[Dict[str, Any]],
    player_cfg: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Select the best legal action for an AI commander, or None to end turn."""
    weights = WEIGHTS.get(player_cfg.get("style", "Aggressive"), WEIGHTS["Aggressive"])
    iq = int(player_cfg.get("iq", 2))
    best: Optional[Dict[str, Any]] = None
    best_score = -9.0

    for move in moves:
        feats = extract_features(game, move, player_idx)
        score = sum(v * w for v, w in zip(feats, weights))
        score += (random.random() - 0.5) * (3 - iq) * 1.4

        if iq > 1 and move["k"] == "attack" and feats[1] < 0.3:
            score -= 0.8
        if iq > 2:
            if move["k"] == "attack" and feats[1] > 0.75:
                score += 0.4
            if move["k"] == "recruit" and feats[3] > 0.3:
                score += 0.3

        if score > best_score:
            best_score = score
            best = move

    return None if best_score < -0.35 else best
