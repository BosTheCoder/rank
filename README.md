# rank

Reusable local CLI + web app to rate/rank a folder of images.

Modes: swipe · score · pairwise · listwise. Output: `rank.json` (resumable) + `rank-report.md`.

## Usage

    cd folder-of-images/
    uv run rank                 # zero-config: autodetect images + captions
    uv run rank --mode pairwise
    uv run rank --filter bucket=yes --mode listwise

See `just --list` for commands.
