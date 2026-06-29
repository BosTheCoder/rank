"""Download a handful of free-licence sample photos for trying out `rank`.

Pulls images from Lorem Picsum (https://picsum.photos), which serves photos
under the Unsplash licence (free to use, no attribution required). They land in
`examples/sample-images/` — a folder git ignores — so you can run, e.g.:

    uv run python examples/download_samples.py
    uv run rank examples/sample-images --mode swipe

Nothing here is committed to the repo; it just gives you a realistic image set
to label.
"""
from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

DEFAULT_COUNT = 9
DEFAULT_DIR = Path(__file__).parent / "sample-images"


def download(count: int, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        # a stable seed per index → reproducible set, 600x800 portrait
        url = f"https://picsum.photos/seed/rank-{i}/600/800"
        dest = out_dir / f"sample-{i:02d}.jpg"
        print(f"↓ {url} → {dest.name}")
        urllib.request.urlretrieve(url, dest)
    print(f"Done. {count} images in {out_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-n", "--count", type=int, default=DEFAULT_COUNT)
    ap.add_argument("-o", "--out", type=Path, default=DEFAULT_DIR)
    args = ap.parse_args()
    download(args.count, args.out)


if __name__ == "__main__":
    main()
