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
