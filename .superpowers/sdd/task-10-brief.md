### Task 10: CLI wiring

**Files:**
- Create: `src/rank/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `discovery`, `captions`, `store`, `filters`, `server`.
- Produces:
  - `cli.app` — Typer app. `cli.main()` — entrypoint (`app()`).
  - `cli.prepare(path, mode, captions_file, filter_expr, out) -> tuple[Store, Path, list[str], list[str]]` — pure setup (no server): discovers images, loads captions, opens store, syncs items, records mode run, applies filter → returns `(store, folder, item_ids, warnings)`. Raises `typer.Exit` (code 1) on no-images or empty-filter (printing a message first). This function is the unit-test seam; the Typer command calls it then launches uvicorn.
  - The command signature: `rank [PATH] --mode --captions --filter --out --port --host --no-open`.

- [ ] **Step 1: Write the failing test** — `tests/test_cli.py`

```python
from pathlib import Path

import pytest
import typer

from rank.cli import prepare


def test_prepare_discovers_and_filters(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    store, folder, ids, warnings = prepare(tmp_path, "swipe", None, None, None)
    assert ids == ["a.png", "b.png"]
    assert "swipe" in store.data["meta"]["modes_run"]


def test_prepare_no_images_exits(tmp_path: Path):
    with pytest.raises(typer.Exit):
        prepare(tmp_path, "swipe", None, None, None)


def test_prepare_filter_applied(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None)
    store.set_field("a.png", "bucket", "yes")
    store2, _, ids2, _ = prepare(tmp_path, "pairwise", None, "bucket=yes", None)
    assert ids2 == ["a.png"]


def test_prepare_empty_filter_exits(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    with pytest.raises(typer.Exit):
        prepare(tmp_path, "pairwise", None, "bucket=yes", None)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/cli.py`**

```python
from __future__ import annotations

import webbrowser
from pathlib import Path
from typing import Optional

import typer

from .captions import load_captions
from .discovery import find_images
from .filters import apply_filter
from .store import DEFAULTS, Store

app = typer.Typer(add_completion=False, help="Rate/rank a folder of images.")

MODES = ["swipe", "score", "pairwise", "listwise"]


def prepare(
    path: Path,
    mode: str,
    captions_file: Optional[Path],
    filter_expr: Optional[str],
    out: Optional[Path],
):
    folder = Path(path)
    images = find_images(folder)
    if not images:
        typer.echo(f"No images found in {folder} (looked for png/jpg/jpeg/webp/gif).")
        raise typer.Exit(code=1)
    filenames = [p.name for p in images]
    caps, cap_warnings = load_captions(folder, captions_file)

    out_dir = Path(out) if out else folder
    out_dir.mkdir(parents=True, exist_ok=True)
    store = Store.open(out_dir / "rank.json", folder=str(folder), defaults=DEFAULTS)
    store.sync_items(filenames, caps)
    store.add_mode_run(mode)

    warnings = list(store.warnings) + cap_warnings
    try:
        item_ids = apply_filter(store.data["items"], filter_expr)
    except ValueError as exc:
        typer.echo(f"Bad --filter: {exc}")
        raise typer.Exit(code=1)
    # keep discovery order
    order = {name: i for i, name in enumerate(filenames)}
    item_ids = sorted(item_ids, key=lambda n: order.get(n, 1e9))
    if not item_ids:
        typer.echo(f"--filter {filter_expr!r} matched 0 items; nothing to do.")
        raise typer.Exit(code=1)
    return store, folder, item_ids, warnings


@app.command()
def run(
    path: Path = typer.Argument(Path.cwd, help="Folder of images (default: cwd)."),
    mode: str = typer.Option("swipe", help=f"One of: {', '.join(MODES)}"),
    captions: Optional[Path] = typer.Option(None, help="Captions sidecar file."),
    filter: Optional[str] = typer.Option(None, help="Subset filter, e.g. bucket=yes."),
    out: Optional[Path] = typer.Option(None, help="Output dir for rank.json + report."),
    port: Optional[int] = typer.Option(None, help="Port (default: first free from 8770)."),
    host: str = typer.Option("127.0.0.1", help="Bind host. 0.0.0.0 to expose."),
    no_open: bool = typer.Option(False, "--no-open", help="Don't open the browser."),
):
    if mode not in MODES:
        typer.echo(f"Unknown mode {mode!r}; choose from {MODES}.")
        raise typer.Exit(code=1)

    import uvicorn

    from .server import create_app, find_free_port

    store, folder, item_ids, warnings = prepare(path, mode, captions, filter, out)
    for w in warnings:
        typer.echo(f"warning: {w}")

    chosen = port or find_free_port(host)
    app_obj = create_app(store, folder, mode, item_ids)
    url = f"http://{'127.0.0.1' if host == '0.0.0.0' else host}:{chosen}/"
    typer.echo(f"rank: {len(item_ids)} items · mode={mode} · {url}")
    if not no_open:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    uvicorn.run(app_obj, host=host, port=chosen, log_level="warning")


def main():
    app()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_cli.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Run the full suite**

Run: `uv run pytest -q`
Expected: PASS (all tests across modules).

- [ ] **Step 6: Commit**

```bash
git add -A && git commit -m "feat: Typer CLI wiring (discover -> store -> filter -> serve)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

