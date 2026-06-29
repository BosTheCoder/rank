### Task 8: Markdown report

**Files:**
- Create: `src/rank/report.py`
- Test: `tests/test_report.py`

**Interfaces:**
- Consumes: `aggregate.rank_items`.
- Produces:
  - `report.build_report(items: dict[str, dict], mode: str, meta: dict) -> str` — returns markdown: an `# Rank report` heading, a line noting mode + count, then a numbered list, each entry: `N. ![](<id>) **<caption or id>**` followed by an indented line of set scores (`bucket`, `score`, `elo` rounded, `tier`, `rank`, `note`). Uses `rank_items` for ordering. Image link uses the bare filename (relative).
  - `report.write_report(path: Path, items, mode, meta) -> None` — writes the string to `path`.

- [ ] **Step 1: Write the failing test** — `tests/test_report.py`

```python
from pathlib import Path

from rank.report import build_report, write_report
from rank.store import DEFAULTS


def test_report_orders_and_links():
    items = {
        "a.png": {"score": 2, "caption": "Alpha"},
        "b.png": {"score": 5, "caption": "Beta"},
    }
    md = build_report(items, "score", dict(DEFAULTS))
    assert md.index("Beta") < md.index("Alpha")  # higher score first
    assert "![](b.png)" in md
    assert md.startswith("# Rank report")


def test_report_uses_id_when_no_caption():
    items = {"a.png": {"score": 3}}
    md = build_report(items, "score", dict(DEFAULTS))
    assert "a.png" in md


def test_write_report(tmp_path: Path):
    items = {"a.png": {"score": 3, "caption": "Alpha"}}
    out = tmp_path / "rank-report.md"
    write_report(out, items, "score", dict(DEFAULTS))
    assert out.read_text().startswith("# Rank report")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_report.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/report.py`**

```python
from __future__ import annotations

from pathlib import Path

from .aggregate import rank_items

_SCORE_FIELDS = ["bucket", "score", "elo", "tier", "rank", "note"]


def _detail_line(entry: dict) -> str:
    parts = []
    for f in _SCORE_FIELDS:
        if f in entry and entry[f] is not None:
            val = entry[f]
            if f == "elo":
                val = round(float(val))
            parts.append(f"{f}: {val}")
    return " · ".join(parts)


def build_report(items: dict[str, dict], mode: str, meta: dict) -> str:
    ordered = rank_items(items, mode, meta)
    lines = ["# Rank report", "", f"Mode: **{mode}** — {len(ordered)} items ranked.", ""]
    for n, (item_id, entry) in enumerate(ordered, start=1):
        label = entry.get("caption") or item_id
        lines.append(f"{n}. ![]({item_id}) **{label}**")
        detail = _detail_line(entry)
        if detail:
            lines.append(f"   {detail}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_report(path: Path, items: dict[str, dict], mode: str, meta: dict) -> None:
    Path(path).write_text(build_report(items, mode, meta), encoding="utf-8")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_report.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: markdown ranked report generation

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

