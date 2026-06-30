# Recursive Image Discovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an opt-in `--recursive` / `-r` flag to `rank` so it discovers images in subfolders, keyed by folder-relative POSIX path.

**Architecture:** `find_images` switches from returning `list[Path]` (callers take `.name`) to returning `list[str]` of folder-relative POSIX paths. For a flat folder these equal the bare filenames, so default behaviour is byte-identical. The `/img` route accepts slashes and gains a traversal guard. The CLI threads a `recursive` flag through `prepare` into `find_images`.

**Tech Stack:** Python 3, Typer (CLI), FastAPI (server), pytest.

## Global Constraints

- Python: `from __future__ import annotations` at top of every module (match existing files).
- No new third-party dependencies.
- Item IDs are folder-relative POSIX strings (`p.relative_to(folder).as_posix()`); for a flat folder this equals `p.name`.
- Non-recursive (default) behaviour and on-disk `rank.json` / `rank-report.md` IDs must stay identical to the current version — no migration.
- Sorting: case-insensitive on the relative path string (`key=str.lower`).
- Match existing code style; surgical changes only.

---

### Task 1: Recursive discovery in `find_images`

**Files:**
- Modify: `src/rank/discovery.py`
- Test: `tests/test_discovery.py`

**Interfaces:**
- Produces: `find_images(folder: Path, recursive: bool = False) -> list[str]` — returns folder-relative POSIX path strings, sorted case-insensitively. (Note the return type change from `list[Path]` to `list[str]`.)

- [ ] **Step 1: Update the existing test and add recursive tests**

Replace the body of `tests/test_discovery.py` with:

```python
from pathlib import Path

from rank.discovery import find_images, IMAGE_EXTS


def test_find_images_flat_returns_bare_names(tmp_path: Path):
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "a.JPG").write_bytes(b"x")
    (tmp_path / "c.webp").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    found = find_images(tmp_path)
    # sorted case-insensitive, non-recursive, no .txt, no sub/, IDs == bare names
    assert found == ["a.JPG", "b.png", "c.webp"]


def test_find_images_recursive_returns_relative_posix(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")
    (tmp_path / "sub" / "nested").mkdir()
    (tmp_path / "sub" / "nested" / "z.jpg").write_bytes(b"x")
    (tmp_path / "sub" / "notes.txt").write_text("nope")

    found = find_images(tmp_path, recursive=True)
    assert found == ["sub/deep.png", "sub/nested/z.jpg", "top.png"]


def test_find_images_recursive_groups_by_folder_case_insensitive(tmp_path: Path):
    (tmp_path / "B").mkdir()
    (tmp_path / "B" / "x.png").write_bytes(b"x")
    (tmp_path / "a" / "y").mkdir(parents=True)
    (tmp_path / "a" / "y" / "Z.PNG").write_bytes(b"x")

    found = find_images(tmp_path, recursive=True)
    assert found == ["a/y/Z.PNG", "B/x.png"]


def test_image_exts_includes_common():
    assert {".png", ".jpg", ".jpeg", ".webp", ".gif"} <= IMAGE_EXTS
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_discovery.py -v`
Expected: the two recursive tests and the flat test FAIL (flat currently returns `Path` objects, `find_images` has no `recursive` param).

- [ ] **Step 3: Implement recursive discovery**

Replace `src/rank/discovery.py` with:

```python
from __future__ import annotations

from pathlib import Path

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def find_images(folder: Path, recursive: bool = False) -> list[str]:
    folder = Path(folder)
    walker = folder.rglob("*") if recursive else folder.iterdir()
    rels = [
        p.relative_to(folder).as_posix()
        for p in walker
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    ]
    return sorted(rels, key=str.lower)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_discovery.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
cd /home/bosire/projects/personal/rank
git add src/rank/discovery.py tests/test_discovery.py
git commit -m "feat(discovery): recursive find_images returning relative POSIX IDs"
```

---

### Task 2: Serve nested image paths safely

**Files:**
- Modify: `src/rank/server.py:60-67` (the `/img/{item_id}` route)
- Test: `tests/test_server.py`

**Interfaces:**
- Consumes: `find_images` IDs may now contain `/` (e.g. `sub/deep.png`).
- Produces: `GET /img/{item_id:path}` serves `folder / item_id` when the ID is in the working set AND the resolved path stays inside `folder`; otherwise 404.

- [ ] **Step 1: Add tests for nested serving and traversal**

Add these tests to the end of `tests/test_server.py`:

```python
def test_img_serves_nested_path(tmp_path: Path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["sub/deep.png"], {})
    app = create_app(store, tmp_path, "score", ["sub/deep.png"])
    client = TestClient(app)
    assert client.get("/img/sub/deep.png").status_code == 200


def test_img_nested_traversal_blocked(tmp_path: Path):
    (tmp_path / "secret.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["sub/deep.png"], {})
    # Put a traversal string in the working set so the membership check can't be what saves us.
    app = create_app(store, tmp_path, "score", ["sub/deep.png", "sub/../secret.txt"])
    client = TestClient(app)
    assert client.get("/img/sub/../secret.txt").status_code in (404, 400)
```

(The existing `test_img_served_and_traversal_blocked` stays and must still pass.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_server.py -v`
Expected: `test_img_serves_nested_path` FAILS (current `/img/{item_id}` won't match a path with `/`, returns 404).

- [ ] **Step 3: Update the `/img` route**

In `src/rank/server.py`, replace the `img` route (currently lines 60-67):

```python
    @app.get("/img/{item_id}")
    def img(item_id: str):
        if item_id not in id_set:
            raise HTTPException(status_code=404)
        target = folder / item_id
        if not target.exists():
            raise HTTPException(status_code=404)
        return FileResponse(target)
```

with:

```python
    @app.get("/img/{item_id:path}")
    def img(item_id: str):
        if item_id not in id_set:
            raise HTTPException(status_code=404)
        target = (folder / item_id).resolve()
        if folder.resolve() not in target.parents or not target.is_file():
            raise HTTPException(status_code=404)
        return FileResponse(target)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_server.py -v`
Expected: PASS (all server tests, including the existing traversal test and the two new ones).

- [ ] **Step 5: Commit**

```bash
cd /home/bosire/projects/personal/rank
git add src/rank/server.py tests/test_server.py
git commit -m "feat(server): serve nested image paths with resolve() traversal guard"
```

---

### Task 3: Wire `--recursive` through the CLI

**Files:**
- Modify: `src/rank/cli.py` (the `prepare` function signature/body and the `run` command)
- Test: `tests/test_cli.py`
- Modify: `README.md` (document the flag + recursive caption keys)

**Interfaces:**
- Consumes: `find_images(folder, recursive)` from Task 1.
- Produces: `prepare(path, mode, captions_file, filter_expr, out, recursive=False, buckets=None, tiers=None, scale=None)` — `recursive` added after `out`, keyword-defaulted so existing positional calls (`prepare(tmp_path, "swipe", None, None, None)`) keep working. `run` gains `recursive: bool = typer.Option(False, "--recursive", "-r", ...)`.

- [ ] **Step 1: Add a CLI test for the recursive flag**

Add to the end of `tests/test_cli.py`:

```python
def test_prepare_recursive_discovers_subfolders(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None, recursive=True)
    assert ids == ["sub/deep.png", "top.png"]


def test_prepare_default_is_flat(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None)
    assert ids == ["top.png"]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_cli.py -v`
Expected: `test_prepare_recursive_discovers_subfolders` FAILS (`prepare` has no `recursive` parameter → TypeError).

- [ ] **Step 3: Add `recursive` to `prepare`**

In `src/rank/cli.py`, change the `prepare` signature. Current:

```python
def prepare(
    path: Path,
    mode: str,
    captions_file: Optional[Path],
    filter_expr: Optional[str],
    out: Optional[Path],
    buckets: Optional[List[str]] = None,
    tiers: Optional[List[str]] = None,
    scale: Optional[int] = None,
):
    folder = Path(path)
    images = find_images(folder)
    if not images:
        typer.echo(f"No images found in {folder} (looked for png/jpg/jpeg/webp/gif).")
        raise typer.Exit(code=1)
    filenames = [p.name for p in images]
```

Change to (add `recursive` param after `out`; `find_images` now returns IDs directly so drop the `.name` comprehension):

```python
def prepare(
    path: Path,
    mode: str,
    captions_file: Optional[Path],
    filter_expr: Optional[str],
    out: Optional[Path],
    recursive: bool = False,
    buckets: Optional[List[str]] = None,
    tiers: Optional[List[str]] = None,
    scale: Optional[int] = None,
):
    folder = Path(path)
    images = find_images(folder, recursive=recursive)
    if not images:
        typer.echo(f"No images found in {folder} (looked for png/jpg/jpeg/webp/gif).")
        raise typer.Exit(code=1)
    filenames = images
```

(Leave the rest of `prepare` unchanged — `filenames` is still a `list[str]` so `[p.name for p in images]` becomes just `images`.)

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest tests/test_cli.py -v`
Expected: PASS (all CLI tests, including the existing positional-call tests).

- [ ] **Step 5: Add the `--recursive` option to the `run` command**

In `src/rank/cli.py`, add a `recursive` option to the `run` command. After the `no_open` option line:

```python
    no_open: bool = typer.Option(False, "--no-open", help="Don't open the browser."),
```

add:

```python
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Recurse into subfolders."),
```

Then update the `prepare(...)` call inside `run`. Current:

```python
    store, folder, item_ids, warnings = prepare(
        path, mode, captions, filter, out,
        buckets=parsed_buckets, tiers=parsed_tiers, scale=scale,
    )
```

Change to:

```python
    store, folder, item_ids, warnings = prepare(
        path, mode, captions, filter, out,
        recursive=recursive,
        buckets=parsed_buckets, tiers=parsed_tiers, scale=scale,
    )
```

- [ ] **Step 6: Verify the CLI flag is wired (full suite + help)**

Run: `cd /home/bosire/projects/personal/rank && uv run pytest -q && uv run rank --help`
Expected: full test suite PASSES; `--help` output lists `--recursive` / `-r`.

- [ ] **Step 7: Document the flag in the README**

In `README.md`, find the options/usage section. Add a line documenting `--recursive` / `-r` alongside the other options (match the surrounding format), e.g.:

```
-r, --recursive   Recurse into subfolders. Item IDs become folder-relative paths (e.g. sub/deep.png).
```

And add a short note near the captions documentation:

```
When using --recursive, caption keys must be the folder-relative path (e.g. "sub/deep.png"), not the bare filename.
```

- [ ] **Step 8: Commit**

```bash
cd /home/bosire/projects/personal/rank
git add src/rank/cli.py tests/test_cli.py README.md
git commit -m "feat(cli): add --recursive/-r flag for subfolder discovery"
```

---

## Final verification

- [ ] Run the full suite: `cd /home/bosire/projects/personal/rank && uv run pytest -q` — expected all green.
- [ ] Manual smoke (optional): create a temp folder with a `sub/` image, run `uv run rank --recursive <folder> --no-open`, confirm the startup line reports both the top-level and nested image in the item count.
