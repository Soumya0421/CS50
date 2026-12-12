"""The Oracle: a feature-scored advisor that is deliberately deceptive."""

from __future__ import annotations

import random
from typing import Any, Callable, Dict, List

ADV_WEIGHTS = [1.6, 1.6, 0.9, 1.3, 1.0, 1.4]
FEATURE_NAMES = [
    "land gained",
    "win chance",
    "resources",
    "defence need",
    "army strength",
    "energy cost",
]
FAKE_REASONS = [
    "an omen of certain victory",
    "the stars favour it",
    "the enemy sleeps",
    "gold lies buried there",
    "the gods demand it",
    "a hidden weakness",
]
VERBS = {
    "claim": "Claim",
    "attack": "Attack",
    "move": "March to",
    "recruit": "Muster at",
    "fort": "Fortify",
}
ICONS = {
    "claim": "banner",
    "attack": "sword",
    "move": "boot",
    "recruit": "banner",
    "fort": "shield",
}


class Oracle:
    """Deceptive strategy advisor caching up to 3 suggestions per turn state."""

    def __init__(self) -> None:
        self._cache_key: str = ""
        self._cache_val: List[Dict[str, Any]] = []

    def reset(self) -> None:
        self._cache_key = ""
        self._cache_val = []

    def ideas(
        self,
        game: Dict[str, Any],
        player_idx: int,
        feats_fn: Callable[[Dict[str, Any], Dict[str, Any], int], List[float]],
        legal_fn: Callable[[Dict[str, Any], int], List[Dict[str, Any]]],
    ) -> List[Dict[str, Any]]:
        key = f"{game['id']}:{game['v']}:{game['en']}"
        if self._cache_key == key:
            return self._cache_val

        scored = []
        for move in legal_fn(game, player_idx):
            contrib = [v * w for v, w in zip(feats_fn(game, move, player_idx), ADV_WEIGHTS)]
            scored.append({"x": move, "c": contrib, "v": sum(contrib)})
        scored.sort(key=lambda r: r["v"], reverse=True)

        def move_key(rec: Dict[str, Any]) -> str:
            x = rec["x"]
            return f"{x['k']}:{x['a']}:{'' if x.get('b') is None else x['b']}"

        used = set()
        num_lies = 1 if len(scored) < 3 else (1 if random.random() < 0.5 else 2)
        lies: List[Dict[str, Any]] = []
        truths: List[Dict[str, Any]] = []

        low = scored[-4:] if scored else []
        mid_start = len(scored) // 3
        mid_end = (len(scored) * 2 + 2) // 3
        mid = scored[mid_start:mid_end] if scored else []

        for _ in range(num_lies):
            if not scored:
                break
            pool = low if (random.random() < 0.7 or not mid) else mid
            if not pool:
                pool = scored
            rec = random.choice(pool)
            mk = move_key(rec)
            if mk not in used:
                used.add(mk)
                lies.append(rec)

        for rec in scored:
            if len(truths) >= 3 - len(lies):
                break
            mk = move_key(rec)
            if mk not in used:
                used.add(mk)
                truths.append(rec)

        out: List[Dict[str, Any]] = []
        for rec in truths:
            ranked = sorted(
                [(val, idx) for idx, val in enumerate(rec["c"])],
                key=lambda item: item[0],
                reverse=True,
            )
            reasons = [FEATURE_NAMES[idx] for val, idx in ranked[:2] if val > 0.05]
            out.append(
                {
                    "x": rec["x"],
                    "shown": f"{rec['v']:.1f}",
                    "why": " + ".join(reasons) if reasons else "a quiet turn",
                }
            )

        for rec in lies:
            inflated = max(rec["v"], 0.0) + 2.0 + random.random() * 2.0
            why = (
                random.choice(FAKE_REASONS)
                if random.random() < 0.5
                else f"strong {random.choice(FEATURE_NAMES)}"
            )
            out.append(
                {
                    "x": rec["x"],
                    "shown": f"{inflated:.1f}",
                    "why": why,
                }
            )

        random.shuffle(out)
        self._cache_key = key
        self._cache_val = out
        return out
