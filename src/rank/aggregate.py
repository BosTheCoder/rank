from __future__ import annotations

from .elo import START_ELO


def _present(items: dict[str, dict]) -> list[tuple[str, dict]]:
    return [(k, v) for k, v in items.items() if not v.get("missing")]


def rank_items(items: dict[str, dict], mode: str, meta: dict) -> list[tuple[str, dict]]:
    present = _present(items)

    if mode == "pairwise":
        return sorted(present, key=lambda kv: (-(kv[1].get("elo", START_ELO)), kv[0]))

    if mode == "listwise":
        tiers = meta.get("tiers", [])
        tier_index = {t: i for i, t in enumerate(tiers)}

        def key(kv):
            _, v = kv
            ti = tier_index.get(v.get("tier"), len(tiers))
            rk = v.get("rank", float("inf"))
            return (ti, rk, kv[0])

        return sorted(present, key=key)

    if mode == "score":
        def key(kv):
            _, v = kv
            s = v.get("score")
            return (0, -s, kv[0]) if s is not None else (1, 0, kv[0])

        return sorted(present, key=key)

    if mode == "swipe":
        buckets = meta.get("buckets", [])
        # last bucket = best
        order = {b: i for i, b in enumerate(reversed(buckets))}

        def key(kv):
            _, v = kv
            b = v.get("bucket")
            return (0, order[b], kv[0]) if b in order else (1, 0, kv[0])

        return sorted(present, key=key)

    raise ValueError(f"Unknown mode: {mode}")
