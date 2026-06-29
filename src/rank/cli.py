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
    store.add_mode_run(mode)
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

    import socket
    import uvicorn

    from .server import create_app, find_free_port

    store, folder, item_ids, warnings = prepare(path, mode, captions, filter, out)
    for w in warnings:
        typer.echo(f"warning: {w}")

    if port is not None:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((host, port))
        except OSError:
            typer.echo(f"Port {port} is already in use.")
            raise typer.Exit(code=1)
        chosen = port
    else:
        chosen = find_free_port(host)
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
