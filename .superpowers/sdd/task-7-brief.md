### Task 7: Ranking aggregation

**Files:**
- Create: `src/rank/aggregate.py`
- Test: `tests/test_aggregate.py`

**Interfaces:**
- Consumes: `store` data shape (`items` dict), `DEFAULTS` (bucket/tier order).
- Produces:
  - `aggregate.rank_items(items: dict[str, dict], mode: str, meta: dict) -> list[tuple[str, dict]]` — returns `(item_id, entry)` pairs ordered best→worst for the given mode, excluding `missing` items:
    - `pairwise` → by `elo` desc (missing elo treated as START_ELO 1200).
    - `listwise` → by tier order (meta["tiers"] index), then `rank` asc within tier.
    - `score` → by `score` desc (missing score last), tie-break by id.
    - `swipe` → by bucket order reversed (last bucket = best, i.e. "yes" > "maybe" > "no"); unbucketed last.

- [ ] **Step 1: Write the failing test** — `tests/test_aggregate.py`

```python
from rank.aggregate import rank_items
from rank.store import DEFAULTS


def _meta():
    return dict(DEFAULTS)


def test_rank_pairwise_by_elo():
    items = {"a": {"elo": 1300}, "b": {"elo": 1100}, "c": {"elo": 1200}}
    order = [i for i, _ in rank_items(items, "pairwise", _meta())]
    assert order == ["a", "c", "b"]


def test_rank_score_desc():
    items = {"a": {"score": 2}, "b": {"score": 5}, "c": {}}
    order = [i for i, _ in rank_items(items, "score", _meta())]
    assert order[:2] == ["b", "a"]
    assert order[-1] == "c"  # unscored last


def test_rank_swipe_yes_first():
    items = {"a": {"bucket": "no"}, "b": {"bucket": "yes"}, "c": {"bucket": "maybe"}}
    order = [i for i, _ in rank_items(items, "swipe", _meta())]
    assert order == ["b", "c", "a"]


def test_rank_listwise_tier_then_rank():
    items = {
        "a": {"tier": "A", "rank": 2},
        "b": {"tier": "S", "rank": 1},
        "c": {"tier": "A", "rank": 1},
    }
    order = [i for i, _ in rank_items(items, "listwise", _meta())]
    assert order == ["b", "c", "a"]


def test_rank_excludes_missing():
    items = {"a": {"elo": 1300}, "b": {"elo": 1400, "missing": True}}
    order = [i for i, _ in rank_items(items, "pairwise", _meta())]
    assert order == ["a"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_aggregate.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/aggregate.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_aggregate.py -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: per-mode ranking aggregation

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

