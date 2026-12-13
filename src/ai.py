import math, random
from game_rules import GRID_SIZE, TERRAIN_DEFENSE, action_cost, legal_actions, neighbors

WEIGHTS = {"Aggressive": [1.2, 2.5, 0.5, 0.3, 1.2, 1.0], "Defensive": [0.8, 0.6, 0.6, 2.0, 1.0, 1.0], "Economic": [1.4, 0.6, 2.2, 0.8, 0.6, 1.2]}
STYLE_EVAL = {"Aggressive": {"land": 2.2, "forest": 0.9, "troop": 0.8, "fort": 0.7, "front": 0.9, "threat": -0.7, "kill": 14.0}, "Defensive": {"land": 1.8, "forest": 1.0, "troop": 0.9, "fort": 2.1, "front": 0.5, "threat": -1.6, "kill": 10.0}, "Economic": {"land": 2.6, "forest": 2.3, "troop": 0.7, "fort": 1.1, "front": 0.6, "threat": -1.1, "kill": 11.0}}
AI_CONFIG = {"beam_width": {1: 4, 2: 6, 3: 8}, "search_depth": {1: 1, 2: 2, 3: 3}, "noise": {1: 0.75, 2: 0.2, 3: 0.0}, "min_gain": 0.05, "d20_avg": 10.5, "win_scale": 4.0, "troop_mult": 3, "fort_mult": 3}
TAUNTS = ["Your walls will crumble!", "Bend the knee.", "The map will bear my banner.", "Is that all you have?", "Steel answers steel."]

def random_taunt():
    return random.choice(TAUNTS)

def _enemy_adj(cells, idx, player_idx):
    r, c = divmod(idx, GRID_SIZE)
    return sum(1 for nr, nc in neighbors(r, c) if 0 <= cells[nr * GRID_SIZE + nc]["o"] != player_idx)

def _win_prob(src, dst, cfg=AI_CONFIG):
    atk_exp = (src["u"] - 1) * cfg["troop_mult"] + cfg["d20_avg"]
    def_exp = dst["u"] * cfg["troop_mult"] + TERRAIN_DEFENSE[dst["t"]] + dst["f"] * cfg["fort_mult"] + cfg["d20_avg"]
    return 1.0 / (1.0 + math.exp(-(atk_exp - def_exp) / cfg["win_scale"]))

def extract_features(game, action, player_idx):
    cells, kind = game["cells"], action["k"]
    src, dst = cells[action["a"]], (cells[action["b"]] if action.get("b") is not None else None)
    feats = [0.0, 0.0, 0.0, 0.0, 0.0, -action_cost(game, action) / 10.0]
    if kind == "claim": feats[0], feats[2] = 1.0, (0.8 if dst["t"] == 1 else (0.3 if dst["t"] == 2 else 0.5))
    elif kind == "attack": wp = _win_prob(src, dst); feats[0], feats[1], feats[4] = wp, wp, wp * dst["u"] / 6.0
    elif kind == "recruit": feats[3], feats[4] = _enemy_adj(cells, action["a"], player_idx) / 4.0 + 0.1, 0.5
    elif kind == "fort": feats[3], feats[4] = (_enemy_adj(cells, action["a"], player_idx) / 4.0) * 1.2, 0.2
    else: feats[4] = 0.1 + (_enemy_adj(cells, action["b"], player_idx) / 4.0) * 0.5
    return feats

def _clone_state(cells, en):
    return [{"t": c["t"], "o": c["o"], "u": c["u"], "f": c["f"]} for c in cells], en

def _apply_sim(cells, en, action, player_idx, win_attack=True):
    nc, nen = _clone_state(cells, en - action_cost({"cells": cells}, action))
    src, dst, kind = nc[action["a"]], (nc[action["b"]] if action.get("b") is not None else None), action["k"]
    if kind == "recruit": src["u"] += 2
    elif kind == "fort": src["f"] += 1
    elif kind == "claim": src["u"] -= 1; dst["o"], dst["u"] = player_idx, 1
    elif kind == "move": dst["u"] += src["u"] - 1; src["u"] = 1
    elif kind == "attack":
        attackers = src["u"] - 1; src["u"] = 1
        if win_attack: dst["o"], dst["u"], dst["f"] = player_idx, max(1, attackers - math.ceil(dst["u"] / 2)), max(0, dst["f"] - 1)
        else: dst["u"] = max(1, dst["u"] - (attackers // 2))
    return nc, nen

def evaluate_board(cells, player_idx, style="Aggressive", eval_cfg=STYLE_EVAL):
    w, score, my_lands, enemy_counts = eval_cfg.get(style, eval_cfg["Aggressive"]), 0.0, 0, {}
    for idx, c in enumerate(cells):
        o = c["o"]
        if o == player_idx:
            my_lands += 1; r, col = divmod(idx, GRID_SIZE)
            nbs = [cells[nr * GRID_SIZE + nc] for nr, nc in neighbors(r, col)]
            e_nbs = [nb for nb in nbs if 0 <= nb["o"] != player_idx]
            open_nbs = sum(1 for nb in nbs if nb["o"] == -1 and nb["t"] < 3)
            max_e = max((nb["u"] for nb in e_nbs), default=0)
            score += w["land"] + (w["forest"] if c["t"] == 1 else 0.0) + c["u"] * w["troop"]
            score += c["f"] * (w["fort"] if e_nbs else w["fort"] * 0.25)
            if e_nbs or open_nbs: score += c["u"] * w["front"] * 0.25
            if max_e > c["u"] + c["f"]: score += (max_e - c["u"] - c["f"]) * w["threat"] * 0.35
        elif o >= 0:
            enemy_counts[o] = enemy_counts.get(o, 0) + 1
            score -= (w["land"] * 0.35 + c["u"] * w["troop"] * 0.25)
    if my_lands == 0: return -999.0
    if not enemy_counts: return 999.0
    score += (3 - len(enemy_counts)) * w["kill"]
    return score

def _expectimax_eval(cells, en, action, player_idx, style):
    if action["k"] == "attack":
        wp = _win_prob(cells[action["a"]], cells[action["b"]])
        wc, wen = _apply_sim(cells, en, action, player_idx, True)
        lc, _ = _apply_sim(cells, en, action, player_idx, False)
        return wp * evaluate_board(wc, player_idx, style) + (1.0 - wp) * evaluate_board(lc, player_idx, style), wc, wen
    nc, nen = _apply_sim(cells, en, action, player_idx, True)
    return evaluate_board(nc, player_idx, style), nc, nen

def choose_action(game, player_idx, moves, player_cfg, cfg=AI_CONFIG):
    if not moves: return None
    style, iq = player_cfg.get("style", "Aggressive"), max(1, min(3, int(player_cfg.get("iq", 2))))
    weights, beam_w, max_d, noise = WEIGHTS.get(style, WEIGHTS["Aggressive"]), cfg["beam_width"][iq], cfg["search_depth"][iq], cfg["noise"][iq]
    base_score = evaluate_board(game["cells"], player_idx, style)
    scored_first = []
    for mv in moves:
        ev, nc, nen = _expectimax_eval(game["cells"], game["en"], mv, player_idx, style)
        prior = sum(v * w for v, w in zip(extract_features(game, mv, player_idx), weights)) * 0.15
        scored_first.append((ev + prior, mv, nc, nen))
    scored_first.sort(key=lambda x: x[0], reverse=True)
    beam = scored_first[:beam_w]
    best_move, best_score = None, base_score + cfg["min_gain"]
    for ev, mv, _, _ in beam:
        s = ev + (random.random() - 0.5) * noise
        if s > best_score: best_score, best_move = s, mv
    for _ in range(1, max_d):
        nxt_beam = []
        for _, root_mv, cells, en in beam:
            if en <= 0: continue
            sub_moves = legal_actions({"cells": cells, "en": en}, player_idx)
            if not sub_moves: continue
            sub_scored = []
            for sm in sub_moves:
                ev, nc, nen = _expectimax_eval(cells, en, sm, player_idx, style)
                sub_scored.append((ev, root_mv, nc, nen))
                s = ev + (random.random() - 0.5) * noise
                if s > best_score: best_score, best_move = s, root_mv
            sub_scored.sort(key=lambda x: x[0], reverse=True)
            nxt_beam.extend(sub_scored[:3])
        if not nxt_beam: break
        nxt_beam.sort(key=lambda x: x[0], reverse=True)
        beam = nxt_beam[:beam_w]
    return best_move