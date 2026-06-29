### Task 3: Captions sidecar parsing

**Files:**
- Create: `src/rank/captions.py`
- Test: `tests/test_captions.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `captions.load_captions(folder: Path, explicit: Path | None = None) -> tuple[dict[str, str], list[str]]` — returns `(mapping filename->caption, warnings)`. Autodetects `captions.json|yaml|csv` in `folder` (in that priority order) unless `explicit` is given. Malformed file → empty mapping + a warning string; never raises. CSV format: header optional, rows `filename,caption`.

- [ ] **Step 1: Write the failing test** — `tests/test_captions.py`

```python
import json
from pathlib import Path

from rank.captions import load_captions


def test_load_json_captions(tmp_path: Path):
    (tmp_path / "captions.json").write_text(json.dumps({"a.png": "Alpha", "b.png": "Beta"}))
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {"a.png": "Alpha", "b.png": "Beta"}
    assert warnings == []


def test_priority_json_over_csv(tmp_path: Path):
    (tmp_path / "captions.json").write_text(json.dumps({"a.png": "from-json"}))
    (tmp_path / "captions.csv").write_text("a.png,from-csv\n")
    mapping, _ = load_captions(tmp_path)
    assert mapping["a.png"] == "from-json"


def test_csv_captions(tmp_path: Path):
    (tmp_path / "captions.csv").write_text("filename,caption\na.png,Alpha\nb.png,Beta\n")
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {"a.png": "Alpha", "b.png": "Beta"}
    assert warnings == []


def test_malformed_json_warns_not_raises(tmp_path: Path):
    (tmp_path / "captions.json").write_text("{ not valid json ")
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {}
    assert len(warnings) == 1


def test_no_sidecar_returns_empty(tmp_path: Path):
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {}
    assert warnings == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_captions.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/captions.py`**

```python
from __future__ import annotations

import csv
import json
from pathlib import Path

import yaml

_CANDIDATES = ["captions.json", "captions.yaml", "captions.csv"]


def _parse(path: Path) -> dict[str, str]:
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix == ".json":
        data = json.loads(text)
    elif suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
    elif suffix == ".csv":
        data = {}
        reader = csv.reader(text.splitlines())
        for row in reader:
            if not row or len(row) < 2:
                continue
            key, val = row[0].strip(), row[1].strip()
            if key.lower() == "filename" and val.lower() == "caption":
                continue  # header row
            data[key] = val
        return data
    else:
        return {}
    if not isinstance(data, dict):
        raise ValueError("captions must be a mapping of filename -> caption")
    return {str(k): str(v) for k, v in data.items()}


def load_captions(
    folder: Path, explicit: Path | None = None
) -> tuple[dict[str, str], list[str]]:
    folder = Path(folder)
    warnings: list[str] = []

    paths: list[Path]
    if explicit is not None:
        paths = [Path(explicit)]
    else:
        paths = [folder / name for name in _CANDIDATES]

    for path in paths:
        if not path.exists():
            continue
        try:
            return _parse(path), warnings
        except Exception as exc:  # malformed -> warn, fall through
            warnings.append(f"Could not parse captions file {path.name}: {exc}")
            return {}, warnings
    return {}, warnings
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_captions.py -v`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: captions sidecar parsing (json/yaml/csv + fallback)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

