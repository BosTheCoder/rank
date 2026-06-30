# rank

**A fast, local web app for labelling, rating, and ranking a folder of images.** Point it at a directory, judge the images in your browser — swipe, score, head-to-head, or tier list — and get back a ranked report. No accounts, no cloud, no upload.

Built for **ML dataset work** — curating training sets, triaging model outputs, building preference/ranking data, scoring generations — but it works on any pile of images (photos, design mockups, screenshots).

![rank in action](assets/demo.gif)

<p align="center">
  <em>Swipe through a folder, keyboard-only, results saved as you go.</em>
</p>

---

## Why

Labelling images usually means a heavyweight annotation platform or a spreadsheet of filenames. `rank` is the small, local middle ground: one command, a clean browser UI, four ways to judge, and a plain-JSON result you can pipe into the rest of your pipeline.

- **Everything has a keyboard shortcut** — rate hundreds of images without touching the mouse.
- **Resumable** — quit anytime; state is saved after every action and re-loaded on the next run.
- **Composable** — chain passes with `--filter` (cull with swipe, then rank only the keepers).
- **Local & private** — binds to `127.0.0.1`; your images never leave the machine.

## Modes

| Mode | What you do | Good for |
|------|-------------|----------|
| **swipe** | One image at a time into buckets (`no` / `maybe` / `yes`) | Fast culling / triage of a big set |
| **score** | Rate `1–N` with an optional note | Quality scoring, graded labels |
| **pairwise** | Pick the better of two; an **ELO** ranking emerges | A true ranked order; preference data |
| **listwise** | Drag (or keyboard) images into **S / A / B / C / F** tiers | Bucketed ranking, tier lists |

<table>
  <tr>
    <td align="center"><img src="assets/swipe.png" width="420"><br><sub><b>swipe</b> — bucket triage</sub></td>
    <td align="center"><img src="assets/score.png" width="420"><br><sub><b>score</b> — 1–5 + note</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="assets/pairwise.png" width="420"><br><sub><b>pairwise</b> — ELO head-to-head</sub></td>
    <td align="center"><img src="assets/listwise.png" width="420"><br><sub><b>listwise</b> — tier list</sub></td>
  </tr>
</table>

## Install

`rank` needs [uv](https://docs.astral.sh/uv/). Run it straight from GitHub — no clone, no install:

```sh
uvx --from git+https://github.com/BosTheCoder/rank rank --help
```

Or install it as a persistent tool:

```sh
uv tool install git+https://github.com/BosTheCoder/rank
rank --help
```

## Quickstart

```sh
cd path/to/images/
rank                       # zero-config: autodetect images, opens your browser, mode=swipe
rank --mode score
rank --mode pairwise
rank --mode listwise
```

Want something to try it on?

```sh
git clone https://github.com/BosTheCoder/rank && cd rank
uv run python examples/download_samples.py     # grab 9 free-licence sample photos
uv run rank examples/sample-images --mode swipe
```

## Chaining passes (`--filter`)

Modes compose by re-running with a `--filter` over a previous pass. The classic flow — cull, then rank the survivors:

```sh
rank --mode swipe                         # triage everything into no / maybe / yes
rank --mode pairwise --filter bucket=yes  # ELO-rank only the keepers
rank --mode listwise  --filter score>=4   # tier just the high scorers
```

Filter grammar (single expression): `field op value`, where `field` ∈ `bucket score elo tier rank` and `op` ∈ `= >= <= > <`.

## Keyboard shortcuts

Press <kbd>?</kbd> in the app for a full list. Every action is reachable from the keyboard.

| Mode | Keys |
|------|------|
| swipe | `1`…`N` (or `←` `↓` `→` / `j` `k` `l`) → buckets |
| score | `1`…`N` → score · `n` focus note field (`Esc` to leave) |
| pairwise | `←` left wins · `→` right wins · `=` / `space` draw |
| listwise | `←` `→` (`j` `k`) move focus · `1`…`N` assign tier · `0` / `` ` `` unranked · drag with the mouse too |
| anywhere | `e` export report · `?` toggle help |

## Output

Two files land in the image folder (or `--out DIR`):

- **`rank.json`** — canonical state, written after every action. Re-running resumes from it. Per-item: `bucket`, `score`, `note`, `elo`, `tier`, `rank`.
- **`rank-report.md`** — a ranked, human-readable report (winners first, inline thumbnails), written when you finish a pass or hit **Export**.

`rank.json` is easy to consume downstream:

```python
import json
data = json.load(open("images/rank.json"))
keepers = [k for k, v in data["items"].items() if v.get("bucket") == "yes"]
top = sorted(data["items"], key=lambda k: data["items"][k].get("elo", 1200), reverse=True)
```

## Captions

Drop a `captions.{json,yaml,csv}` next to your images (keyed by filename) and each shows beside its image — handy for reviewing model predictions or existing labels:

```json
{ "img_0001.jpg": "pred: cat (0.82)", "img_0002.jpg": "pred: dog (0.91)" }
```

When using `--recursive`, caption keys must be the folder-relative path (e.g. `"sub/deep.png"` not `"deep.png"`).

The helper `scripts/captions_from_fits.py` builds one from a markdown numbered list.

## Options

```
rank [PATH]
  --mode {swipe,score,pairwise,listwise}   # default: swipe
  --captions FILE        # captions sidecar (else autodetected)
  --filter EXPR          # operate on a subset, e.g. bucket=yes
  -r, --recursive        # recurse into subfolders; item IDs become paths (e.g. sub/deep.png)
  --buckets a,b,c        # override swipe buckets (default: no,maybe,yes)
  --tiers S,A,B,C,F      # override listwise tiers
  --scale N              # override score scale max (default: 5)
  --out DIR              # where rank.json + report go (default: PATH)
  --port N --host HOST   # default 127.0.0.1; 0.0.0.0 to expose on your network
  --no-open              # don't auto-open the browser
```

## Development

```sh
uv sync
just test        # run the test suite (pytest)
just run PATH    # run against a folder
just --list      # all commands
```

Stack: Python ≥3.11, [uv](https://docs.astral.sh/uv/) + [just](https://github.com/casey/just), Typer, FastAPI, vanilla HTML/JS/CSS (no build step), pytest. State is a single JSON file — no database.

## License

[MIT](LICENSE) © Bosire Nyakundi
