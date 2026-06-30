from __future__ import annotations

import webbrowser
from pathlib import Path
from typing import List, Optional

import typer

from . import report as report_mod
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
    caps, cap_warnings = load_captions(folder, captions_file)

    out_dir = Path(out) if out else folder
    out_dir.mkdir(parents=True, exist_ok=True)

    defaults = dict(DEFAULTS)
    if buckets is not None:
        defaults["buckets"] = buckets
    if tiers is not None:
        defaults["tiers"] = tiers
    if scale is not None:
        defaults["scale_max"] = scale

    store = Store.open(out_dir / "rank.json", folder=str(folder), defaults=defaults)

    # Apply overrides onto existing stores too (Store.open ignores defaults when loading)
    any_override = buckets is not None or tiers is not None or scale is not None
    if any_override:
        if buckets is not None:
            store.data["meta"]["buckets"] = buckets
        if tiers is not None:
            store.data["meta"]["tiers"] = tiers
        if scale is not None:
            store.data["meta"]["scale_max"] = scale
        store.save()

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


def finalize_report(store: Store, mode: str, item_ids: list) -> Path:
    subset = {i: store.data["items"][i] for i in item_ids if i in store.data["items"]}
    path = store.path.parent / "rank-report.md"
    report_mod.write_report(path, subset, mode, store.data["meta"])
    return path


@app.command()
def run(
    path: Optional[Path] = typer.Argument(
        None, help="Folder of images (default: current directory).", show_default=False
    ),
    mode: str = typer.Option("swipe", help=f"One of: {', '.join(MODES)}"),
    captions: Optional[Path] = typer.Option(None, help="Captions sidecar file."),
    filter: Optional[str] = typer.Option(None, help="Subset filter, e.g. bucket=yes."),
    out: Optional[Path] = typer.Option(None, help="Output dir for rank.json + report."),
    port: Optional[int] = typer.Option(None, help="Port (default: first free from 8770)."),
    host: str = typer.Option("127.0.0.1", help="Bind host. 0.0.0.0 to expose."),
    no_open: bool = typer.Option(False, "--no-open", help="Don't open the browser."),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Recurse into subfolders."),
    buckets: Optional[str] = typer.Option(None, help="Comma-separated bucket labels, e.g. no,maybe,yes."),
    tiers: Optional[str] = typer.Option(None, help="Comma-separated tier labels, e.g. S,A,B,C,F."),
    scale: Optional[int] = typer.Option(None, help="Max score for score mode."),
):
    if mode not in MODES:
        typer.echo(f"Unknown mode {mode!r}; choose from {MODES}.")
        raise typer.Exit(code=1)

    path = path or Path.cwd()

    import socket
    import uvicorn

    from .server import create_app, find_free_port

    parsed_buckets = [s.strip() for s in buckets.split(",") if s.strip()] if buckets is not None else None
    parsed_tiers = [s.strip() for s in tiers.split(",") if s.strip()] if tiers is not None else None

    store, folder, item_ids, warnings = prepare(
        path, mode, captions, filter, out,
        recursive=recursive,
        buckets=parsed_buckets, tiers=parsed_tiers, scale=scale,
    )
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
    report_path = finalize_report(store, mode, item_ids)
    typer.echo(f"Wrote report: {report_path}")


def main():
    app()


if __name__ == "__main__":
    main()
