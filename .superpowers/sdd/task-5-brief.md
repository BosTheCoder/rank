### Task 5: Filter expressions

**Files:**
- Create: `src/rank/filters.py`
- Test: `tests/test_filters.py`

**Interfaces:**
- Produces:
  - `filters.parse_filter(expr: str) -> tuple[str, str, object]` — returns `(field, op, value)`. Ops: `>= <= = > <` (check 2-char ops first). Value parsed as int/float when numeric, else str. Raises `ValueError` on unknown field or malformed expr. Allowed fields: `bucket score elo tier rank`.
  - `filters.apply_filter(items: dict[str, dict], expr: str | None) -> list[str]` — returns item ids (keys) matching the filter, preserving input order; `None` → all non-missing items. Items missing the field, or flagged `missing`, are excluded. Numeric ops require numeric field values.

- [ ] **Step 1: Write the failing test** — `tests/test_filters.py`

```python
import pytest

from rank.filters import parse_filter, apply_filter


def test_parse_equals_string():
    assert parse_filter("bucket=yes") == ("bucket", "=", "yes")


def test_parse_gte_numeric():
    assert parse_filter("score>=4") == ("score", ">=", 4)


def test_parse_unknown_field_raises():
    with pytest.raises(ValueError):
        parse_filter("color=red")


def test_apply_none_returns_all_non_missing():
    items = {"a.png": {}, "b.png": {"missing": True}}
    assert apply_filter(items, None) == ["a.png"]


def test_apply_bucket_equals():
    items = {"a.png": {"bucket": "yes"}, "b.png": {"bucket": "no"}}
    assert apply_filter(items, "bucket=yes") == ["a.png"]


def test_apply_score_gte():
    items = {"a.png": {"score": 5}, "b.png": {"score": 2}, "c.png": {"score": 4}}
    assert apply_filter(items, "score>=4") == ["a.png", "c.png"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_filters.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/filters.py`**

```python
from __future__ import annotations

ALLOWED_FIELDS = {"bucket", "score", "elo", "tier", "rank"}
_OPS = [">=", "<=", "=", ">", "<"]


def _coerce(raw: str):
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError:
            return raw


def parse_filter(expr: str) -> tuple[str, str, object]:
    for op in _OPS:
        if op in expr:
            field, raw = expr.split(op, 1)
            field = field.strip()
            if field not in ALLOWED_FIELDS:
                raise ValueError(f"Unknown filter field: {field!r}")
            return field, op, _coerce(raw.strip())
    raise ValueError(f"Malformed filter expression: {expr!r}")


def _match(value, op: str, target) -> bool:
    if value is None:
        return False
    if op == "=":
        return str(value) == str(target)
    # numeric comparisons
    try:
        v = float(value)
        t = float(target)
    except (TypeError, ValueError):
        return False
    return {
        ">=": v >= t,
        "<=": v <= t,
        ">": v > t,
        "<": v < t,
    }[op]


def apply_filter(items: dict[str, dict], expr: str | None) -> list[str]:
    if expr is None:
        return [k for k, v in items.items() if not v.get("missing")]
    field, op, target = parse_filter(expr)
    out = []
    for k, v in items.items():
        if v.get("missing"):
            continue
        if _match(v.get(field), op, target):
            out.append(k)
    return out
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_filters.py -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: --filter expression parsing and application

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

