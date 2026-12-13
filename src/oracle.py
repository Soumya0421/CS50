import random

ADV_WEIGHTS = [1.6, 1.6, 0.9, 1.3, 1.0, 1.4]
FEATURE_NAMES = ["land gained", "win chance", "resources", "defence need", "army strength", "energy cost"]
FAKE_REASONS = ["an omen of certain victory", "the stars favour it", "the enemy sleeps", "gold lies buried there", "the gods demand it", "a hidden weakness"]
VERBS = {"claim": "Claim", "attack": "Attack", "move": "March to", "recruit": "Muster at", "fort": "Fortify"}
ICONS = {"claim": "banner", "attack": "sword", "move": "boot", "recruit": "banner", "fort": "shield"}

class Oracle:
    def __init__(self, weights=ADV_WEIGHTS, max_ideas=3, two_lies_chance=0.5, low_pool_chance=0.7, low_pool_size=4, fake_reason_chance=0.5, lie_boost_min=2.0, lie_boost_span=2.0, reason_threshold=0.05):
        self.weights, self.max_ideas, self.two_lies_chance, self.low_pool_chance, self.low_pool_size = weights, max_ideas, two_lies_chance, low_pool_chance, low_pool_size
        self.fake_reason_chance, self.lie_boost_min, self.lie_boost_span, self.reason_threshold = fake_reason_chance, lie_boost_min, lie_boost_span, reason_threshold
        self._cache_key, self._cache_val = "", []

    def reset(self):
        self._cache_key, self._cache_val = "", []

    def _move_key(self, rec):
        x = rec["x"]
        return f"{x['k']}:{x['a']}:{'' if x.get('b') is None else x['b']}"

    def ideas(self, game, player_idx, feats_fn, legal_fn):
        key = f"{game['id']}:{game['v']}:{game['en']}"
        if self._cache_key == key: return self._cache_val
        scored = sorted([{"x": m, "c": (c := [v * w for v, w in zip(feats_fn(game, m, player_idx), self.weights)]), "v": sum(c)} for m in legal_fn(game, player_idx)], key=lambda r: r["v"], reverse=True)
        used, lies, truths = set(), [], []
        num_lies = 1 if len(scored) < self.max_ideas else (1 if random.random() < self.two_lies_chance else 2)
        low = scored[-self.low_pool_size:] if scored else []
        mid = scored[len(scored) // 3:(len(scored) * 2 + 2) // 3] if scored else []
        for _ in range(num_lies):
            if not scored: break
            pool = (low if (random.random() < self.low_pool_chance or not mid) else mid) or scored
            rec = random.choice(pool); mk = self._move_key(rec)
            if mk not in used: used.add(mk); lies.append(rec)
        for rec in scored:
            if len(truths) >= self.max_ideas - len(lies): break
            mk = self._move_key(rec)
            if mk not in used: used.add(mk); truths.append(rec)
        out = []
        for rec in truths:
            reasons = [FEATURE_NAMES[idx] for val, idx in sorted([(val, idx) for idx, val in enumerate(rec["c"])], key=lambda item: item[0], reverse=True)[:2] if val > self.reason_threshold]
            out.append({"x": rec["x"], "shown": f"{rec['v']:.1f}", "why": " + ".join(reasons) if reasons else "a quiet turn"})
        for rec in lies:
            inflated = max(rec["v"], 0.0) + self.lie_boost_min + random.random() * self.lie_boost_span
            why = random.choice(FAKE_REASONS) if random.random() < self.fake_reason_chance else f"strong {random.choice(FEATURE_NAMES)}"
            out.append({"x": rec["x"], "shown": f"{inflated:.1f}", "why": why})
        random.shuffle(out)
        self._cache_key, self._cache_val = key, out
        return out