### Task 4: Persistence store (`rank.json`)

**Files:**
- Create: `src/rank/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: nothing (operates on dicts).
- Produces:
  - `store.DEFAULTS` — `{"scale_max":5,"buckets":["no","maybe","yes"],"tiers":["S","A","B","C","F"]}`.
  - `store.Store` class:
    - `Store(path: Path)` — path to `rank.json`.
    - `.data: dict` — in-memory state `{"meta":{...},"items":{...},"comparisons":[...]}`.
    - classmethod-style `Store.open(path, folder: str, defaults: dict) -> Store` — loads existing file (corrupt → back up to `.bak` + start fresh + record warning in `.warnings`), else creates fresh skeleton.
    - `.warnings: list[str]`.
    - `.sync_items(filenames: list[str], captions: dict[str,str]) -> None` — adds new item entries (preserving existing ratings), marks entries whose filename is no longer present with `"missing": True`, clears `missing` for ones that reappear, updates captions.
    - `.set_field(item_id: str, field: str, value) -> None` — sets one rating field on an item and saves.
    - `.record_comparison(a: str, b: str, winner: str, ts: str) -> None` — appends to `comparisons` and saves.
    - `.add_mode_run(mode: str) -> None` — adds to `meta.modes_run` (deduped) and saves.
    - `.save() -> None` — atomic write (temp file + replace), updates `meta.updated` from injected clock.
    - The constructor takes `now: Callable[[], str]` (defaults to a UTC ISO function) so tests can inject a fixed clock.

- [ ] **Step 1: Write the failing test** — `tests/test_store.py`

```python
import json
from pathlib import Path

from rank.store import Store, DEFAULTS


def _clock():
    return "2026-06-29T00:00:00Z"


def test_open_creates_skeleton(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert s.data["meta"]["folder"] == str(tmp_path)
    assert s.data["items"] == {}
    assert s.data["comparisons"] == []
    assert s.data["meta"]["scale_max"] == 5


def test_sync_items_adds_and_preserves(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png", "b.png"], {"a.png": "Alpha"})
    s.set_field("a.png", "score", 4)
    # re-sync should preserve the score and update caption set
    s.sync_items(["a.png", "b.png"], {"a.png": "Alpha2"})
    assert s.data["items"]["a.png"]["score"] == 4
    assert s.data["items"]["a.png"]["caption"] == "Alpha2"


def test_sync_items_marks_missing(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png", "b.png"], {})
    s.sync_items(["a.png"], {})  # b.png removed from folder
    assert s.data["items"]["b.png"].get("missing") is True
    assert s.data["items"]["a.png"].get("missing") in (False, None)


def test_persists_and_reloads(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png"], {})
    s.set_field("a.png", "bucket", "yes")
    s2 = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert s2.data["items"]["a.png"]["bucket"] == "yes"


def test_corrupt_file_backed_up(tmp_path: Path):
    p = tmp_path / "rank.json"
    p.write_text("{ corrupt")
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert (tmp_path / "rank.json.bak").exists()
    assert s.data["items"] == {}
    assert any("corrupt" in w.lower() or "back" in w.lower() for w in s.warnings)


def test_record_comparison_and_mode_run(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.add_mode_run("pairwise")
    s.add_mode_run("pairwise")
    s.record_comparison("a.png", "b.png", "a.png", _clock())
    assert s.data["meta"]["modes_run"] == ["pairwise"]
    assert len(s.data["comparisons"]) == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/store.py`**

```python
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DEFAULTS = {
    "scale_max": 5,
    "buckets": ["no", "maybe", "yes"],
    "tiers": ["S", "A", "B", "C", "F"],
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Store:
    def __init__(self, path: Path, data: dict, now: Callable[[], str] = _utc_now):
        self.path = Path(path)
        self.data = data
        self.now = now
        self.warnings: list[str] = []

    @classmethod
    def open(
        cls,
        path: Path,
        folder: str,
        defaults: dict,
        now: Callable[[], str] = _utc_now,
    ) -> "Store":
        path = Path(path)
        warnings: list[str] = []
        data: dict | None = None
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(loaded, dict) or "items" not in loaded:
                    raise ValueError("schema mismatch")
                data = loaded
            except Exception as exc:
                bak = path.with_suffix(path.suffix + ".bak")
                path.replace(bak)
                warnings.append(
                    f"Existing {path.name} was corrupt ({exc}); backed up to {bak.name} and started fresh."
                )
                data = None
        if data is None:
            ts = now()
            data = {
                "meta": {
                    "folder": folder,
                    "created": ts,
                    "updated": ts,
                    "modes_run": [],
                    **defaults,
                },
                "items": {},
                "comparisons": [],
            }
        store = cls(path, data, now=now)
        store.warnings = warnings
        return store

    def save(self) -> None:
        self.data["meta"]["updated"] = self.now()
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    def sync_items(self, filenames: list[str], captions: dict[str, str]) -> None:
        present = set(filenames)
        items = self.data["items"]
        for name in filenames:
            entry = items.setdefault(name, {})
            entry["missing"] = False
            if name in captions:
                entry["caption"] = captions[name]
            elif "caption" not in entry:
                entry["caption"] = None
        for name, entry in items.items():
            if name not in present:
                entry["missing"] = True
        self.save()

    def set_field(self, item_id: str, field: str, value) -> None:
        self.data["items"].setdefault(item_id, {})[field] = value
        self.save()

    def record_comparison(self, a: str, b: str, winner: str, ts: str) -> None:
        self.data["comparisons"].append({"a": a, "b": b, "winner": winner, "ts": ts})
        self.save()

    def add_mode_run(self, mode: str) -> None:
        runs = self.data["meta"].setdefault("modes_run", [])
        if mode not in runs:
            runs.append(mode)
        self.save()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_store.py -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: rank.json persistence store (resume, merge, corruption recovery)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

