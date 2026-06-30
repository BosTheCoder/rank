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
