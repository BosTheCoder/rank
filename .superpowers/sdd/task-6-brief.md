### Task 6: ELO + adaptive pairing

**Files:**
- Create: `src/rank/elo.py`
- Test: `tests/test_elo.py`

**Interfaces:**
- Produces:
  - `elo.START_ELO = 1200`, `elo.K = 32`.
  - `elo.expected(a: float, b: float) -> float` — logistic expectation that `a` beats `b`.
  - `elo.update(ra: float, rb: float, winner: str) -> tuple[float, float]` — `winner` in `{"a","b","="}`; returns new `(ra, rb)`. A draw scores 0.5 each.
  - `elo.next_pair(ids: list[str], elos: dict[str, float], counts: dict[str, int]) -> tuple[str, str] | None` — deterministic adaptive pick: prefer the least-compared item, pair it with the un-/under-compared item whose elo is closest. Returns `None` if fewer than 2 ids. No randomness (deterministic for testability).

- [ ] **Step 1: Write the failing test** — `tests/test_elo.py`

```python
from rank.elo import expected, update, next_pair, START_ELO


def test_expected_symmetric_is_half():
    assert abs(expected(1200, 1200) - 0.5) < 1e-9


def test_update_winner_gains():
    ra, rb = update(1200, 1200, "a")
    assert ra > 1200
    assert rb < 1200
    assert abs((ra - 1200) + (rb - 1200)) < 1e-9  # zero-sum


def test_update_draw_symmetric():
    ra, rb = update(1200, 1200, "=")
    assert abs(ra - 1200) < 1e-9 and abs(rb - 1200) < 1e-9


def test_next_pair_prefers_least_compared():
    ids = ["a", "b", "c"]
    elos = {"a": START_ELO, "b": START_ELO, "c": START_ELO}
    counts = {"a": 5, "b": 0, "c": 1}
    pair = next_pair(ids, elos, counts)
    assert "b" in pair  # least compared must be involved


def test_next_pair_none_when_too_few():
    assert next_pair(["a"], {"a": 1200}, {"a": 0}) is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_elo.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/elo.py`**

```python
from __future__ import annotations

START_ELO = 1200
K = 32


def expected(a: float, b: float) -> float:
    return 1.0 / (1.0 + 10 ** ((b - a) / 400.0))


def update(ra: float, rb: float, winner: str) -> tuple[float, float]:
    ea = expected(ra, rb)
    eb = expected(rb, ra)
    if winner == "a":
        sa, sb = 1.0, 0.0
    elif winner == "b":
        sa, sb = 0.0, 1.0
    else:  # draw
        sa, sb = 0.5, 0.5
    return ra + K * (sa - ea), rb + K * (sb - eb)


def next_pair(
    ids: list[str], elos: dict[str, float], counts: dict[str, int]
) -> tuple[str, str] | None:
    if len(ids) < 2:
        return None
    # least-compared item first (ties broken by id for determinism)
    anchor = min(ids, key=lambda i: (counts.get(i, 0), i))
    others = [i for i in ids if i != anchor]
    anchor_elo = elos.get(anchor, START_ELO)
    # closest elo, preferring under-compared (ties broken by id)
    other = min(
        others,
        key=lambda i: (counts.get(i, 0), abs(elos.get(i, START_ELO) - anchor_elo), i),
    )
    return anchor, other
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_elo.py -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: ELO scoring + deterministic adaptive pairing

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

