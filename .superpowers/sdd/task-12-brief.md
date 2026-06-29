### Task 12: Manual launch verification + docs polish + first-use captions helper

**Files:**
- Modify: `README.md`
- Create: `scripts/captions_from_fits.py` (helper to turn the housewarming fit list into `captions.json`)

**Interfaces:**
- Produces: `scripts/captions_from_fits.py` — reads a markdown numbered list + a folder, maps the Nth list item to the Nth image (sorted) → writes `captions.json`. Standalone script (argparse), not part of the package API.

- [ ] **Step 1: Verify the server actually boots (manual smoke)**

Run:
```bash
cd ~/projects/personal/rank
mkdir -p /tmp/rank-demo && printf '\x89PNG\r\n' > /tmp/rank-demo/a.png && printf '\x89PNG\r\n' > /tmp/rank-demo/b.png
timeout 4 uv run rank /tmp/rank-demo --mode swipe --no-open --port 8799 &
sleep 2
curl -fsS http://127.0.0.1:8799/api/state | head -c 300
echo
```
Expected: prints a JSON object containing `"mode": "swipe"` and the two items. (The `timeout` ends the server.)

- [ ] **Step 2: Write `scripts/captions_from_fits.py`**

```python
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
```

- [ ] **Step 3: Expand `README.md`** with the full mode/flag/output documentation

```markdown
# rank

Reusable local CLI + web app to rate/rank a folder of images. Point it at a folder, judge the
images in your browser, get a ranked report.

## Install

    uv sync

## Usage

    cd folder-of-images/
    uv run rank                      # zero-config: autodetect images + captions, mode=swipe
    uv run rank --mode score
    uv run rank --mode pairwise
    uv run rank --mode listwise

Chain passes with `--filter` (single expression over bucket|score|elo|tier|rank):

    uv run rank --mode swipe                      # triage into no/maybe/yes
    uv run rank --mode pairwise --filter bucket=yes   # rank the keepers
    uv run rank --mode listwise --filter score>=4

## Modes

- **swipe** — one image at a time into buckets (no/maybe/yes). Keys ←/↓/→ or j/k/l.
- **score** — 1–5 + optional note. Keys 1–5.
- **pairwise** — pick the better of two; ELO ranking. Keys ←/→, = for draw.
- **listwise** — drag thumbnails into S/A/B/C/F tiers.

## Output

- `rank.json` — canonical state (auto-saved every action; re-run to resume).
- `rank-report.md` — ranked markdown report (Export button, or written on finish).

## Flags

`--mode --captions FILE --filter EXPR --out DIR --port N --host HOST --no-open`

Captions: drop a `captions.{json,yaml,csv}` (keyed by filename) in the folder; shown beside each image.

## Helper

`scripts/captions_from_fits.py <fits.md> <folder>` maps a markdown numbered list to sorted images.
```

- [ ] **Step 4: Run the full test suite one final time**

Run: `cd ~/projects/personal/rank && uv run pytest -q`
Expected: PASS (all tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "docs: full README + captions_from_fits helper; verify server boot

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

## Self-Review

**Spec coverage:**
- §3 Architecture/CLI → Tasks 1, 10. §3.2 captions → Task 3. §4 item model → Task 2. §5 modes → Tasks 6 (pairwise/elo), 7 (aggregation), 11 (frontend views), plus swipe/score/listwise stored generically via Task 4/9. §5.1 filter chaining → Task 5 + Task 10 `prepare`. §6 persistence → Task 4. §7 report → Task 8. §8 error handling → Tasks 3 (captions), 4 (corruption), 9 (traversal/404), 10 (no-images/empty-filter), 9 `find_free_port` (port busy). §9 testing → every task is TDD; API via TestClient (Task 9), frontend smoke (Task 11). §10 first use → Task 12 helper.
- Mode `swipe/score/listwise` need no backend mode-logic beyond field storage (`/api/rate`) + aggregation — covered.

**Placeholder scan:** No TBD/TODO; every code step has full code; tests have real assertions.

**Type consistency:** `Store.open(path, folder, defaults, now=)` used identically across Tasks 4/9/10/11. `find_images`→list[Path]; `.name` used for ids consistently. `apply_filter(items, expr)` signature consistent (Task 5/10). `create_app(store, folder, mode, item_ids)` consistent (Task 9/10/11). `rank_items(items, mode, meta)` consistent (Task 7/8). `next_pair(ids, elos, counts)`/`update(ra,rb,winner)` consistent (Task 6/9). Rating fields: backend `/api/rate` accepts `bucket|score|tier|rank|note`; `elo` set server-side only via pairwise — matches frontend usage.

**Note for executor:** `from datetime import ...` is imported inside `post_pair` in Task 9 to keep the module top clean; fine to hoist to module top if preferred — behaviour identical.
