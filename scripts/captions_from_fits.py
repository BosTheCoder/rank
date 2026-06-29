"""Map a markdown numbered fit list onto a sorted image folder -> captions.json.

Usage: python scripts/captions_from_fits.py <fits.md> <image-folder> [--out captions.json]
The Nth top-level numbered item maps to the Nth image (filename-sorted).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from rank.discovery import find_images  # type: ignore

NUM_RE = re.compile(r"^\s*(\d+)\.\s+(.*)$")


def parse_fits(md: Path) -> list[str]:
    items: list[str] = []
    for line in md.read_text(encoding="utf-8").splitlines():
        m = NUM_RE.match(line)
        if m:
            # strip leading bold "**Name**" markers but keep text
            text = re.sub(r"\*\*", "", m.group(2)).strip()
            items.append(text)
    return items


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("fits")
    ap.add_argument("folder")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    fits = parse_fits(Path(args.fits))
    images = find_images(Path(args.folder))
    mapping = {img.name: fits[i] for i, img in enumerate(images) if i < len(fits)}
    out = Path(args.out) if args.out else Path(args.folder) / "captions.json"
    out.write_text(json.dumps(mapping, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out} ({len(mapping)} captions)")


if __name__ == "__main__":
    main()
