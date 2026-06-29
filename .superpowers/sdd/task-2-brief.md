### Task 2: Item model + image discovery

**Files:**
- Create: `src/rank/models.py`
- Create: `src/rank/discovery.py`
- Test: `tests/test_discovery.py`

**Interfaces:**
- Produces:
  - `models.Item` — dataclass `Item(id: str, renderer: str, payload: dict, caption: str | None = None, meta: dict | None = None)`.
  - `discovery.IMAGE_EXTS: set[str]` — `{".png",".jpg",".jpeg",".webp",".gif"}`.
  - `discovery.find_images(folder: Path) -> list[Path]` — sorted (case-insensitive name) list of image files directly in `folder` (non-recursive), case-insensitive extension match.

- [ ] **Step 1: Write the failing test** — `tests/test_discovery.py`

```python
from pathlib import Path

from rank.discovery import find_images, IMAGE_EXTS


def test_find_images_sorted_and_filtered(tmp_path: Path):
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "a.JPG").write_bytes(b"x")
    (tmp_path / "c.webp").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    found = find_images(tmp_path)
    names = [p.name for p in found]
    assert names == ["a.JPG", "b.png", "c.webp"]  # sorted case-insensitive, non-recursive, no .txt


def test_image_exts_includes_common():
    assert {".png", ".jpg", ".jpeg", ".webp", ".gif"} <= IMAGE_EXTS
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_discovery.py -v`
Expected: FAIL (ModuleNotFoundError / ImportError).

- [ ] **Step 3: Write `src/rank/models.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Item:
    id: str
    renderer: str
    payload: dict
    caption: str | None = None
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "renderer": self.renderer,
            "payload": self.payload,
            "caption": self.caption,
            "meta": self.meta,
        }
```

- [ ] **Step 4: Write `src/rank/discovery.py`**

```python
from __future__ import annotations

from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def find_images(folder: Path) -> list[Path]:
    folder = Path(folder)
    files = [
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    ]
    return sorted(files, key=lambda p: p.name.lower())
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_discovery.py -v`
Expected: PASS (2 tests).

- [ ] **Step 6: Commit**

```bash
git add -A && git commit -m "feat: item model + image discovery

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

