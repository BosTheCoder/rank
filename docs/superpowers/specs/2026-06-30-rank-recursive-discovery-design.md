# Recursive image discovery for `rank`

**Date:** 2026-06-30
**Status:** Approved (design)

## Goal

Let `rank` optionally discover images in subfolders, not just the top level. Done = `rank --recursive PATH` finds every image under `PATH` (any depth), each rateable and viewable in the web UI, with no change to default (non-recursive) behaviour.

## Background

Today `discovery.find_images(folder)` lists `folder.iterdir()` (one level only) and every item is keyed by its **bare filename** (`p.name`) throughout the stack:

- `store.json` item keys
- caption lookup keys
- the `/img/{item_id}` route, which serves `folder / item_id`

Bare-filename keying is the blocker for recursion: two files named `photo.png` in different subfolders would collide on the same key.

## Design

### 1. Opt-in flag

Add `--recursive` / `-r` to the `run` command, default `False`. Current behaviour is the default; recursion is purely additive.

### 2. Item IDs become relative POSIX paths

`find_images` returns each file as a path **relative to the folder**, as a POSIX string (`sub/deep.png`), instead of a bare name.

Key property: for a flat folder the relative path **equals** the bare name (`a.png`). So:

- Non-recursive runs produce byte-identical IDs to today → existing `rank.json` files keep working, no migration.
- Recursive runs produce `sub/`-prefixed IDs, which are unique across subfolders.

Signature:

```python
def find_images(folder: Path, recursive: bool = False) -> list[str]:
    ...
```

- Recursive: iterate `folder.rglob("*")`.
- Non-recursive: iterate `folder.iterdir()`.
- Filter: `p.is_file()` and `p.suffix.lower() in IMAGE_EXTS`.
- Return: relative POSIX strings (`p.relative_to(folder).as_posix()`), sorted case-insensitively. Sorting the relative path naturally groups items by subfolder.

Callers in `cli.prepare` currently do `filenames = [p.name for p in images]`. After this change `find_images` returns strings directly, so `prepare` uses them as-is. `prepare` gains a `recursive` parameter threaded from the CLI option.

### 3. Server serves nested paths safely

- Change the route from `/img/{item_id}` to `/img/{item_id:path}` so IDs containing `/` route correctly.
- Keep the existing `id_set` membership check (only known IDs serve).
- Add a `resolve()`-based traversal guard: resolve `folder / item_id` and confirm it is inside `folder.resolve()`; otherwise 404. This defends against `..` segments that membership alone wouldn't catch once slashes are allowed in the path.

### 4. Captions

No code change. Caption keys are matched against item IDs, which are now relative paths for recursive runs. README documents that for recursive runs, caption keys must be relative paths (`sub/deep.png`). Flat-folder caption behaviour is unchanged.

### 5. Output and UI

- `rank.json` and `rank-report.md` still land in the top folder (or `--out`), now containing relative-path IDs for recursive runs.
- Web UI displays IDs verbatim — nested items show as `sub/deep.png` (full relative path). No frontend change.

## Out of scope (YAGNI)

- Following symlinks.
- Per-subfolder reports or grouping in the report.
- Deduplicating visually-identical images.
- Truncating/prettifying long nested IDs in the UI.

## Testing

- `discovery`: recursive run finds nested images; non-recursive excludes them (existing test already asserts `sub/deep.png` is skipped — keep it); flat-folder IDs equal bare names; nested IDs are relative POSIX paths; sort order is case-insensitive and groups by folder.
- `server`: `/img/sub/deep.png` serves a nested file; traversal (`/img/../rank.json`, encoded `..`) is blocked; bare-name serving still works.
- `cli`: `--recursive` flag threads through and a nested image appears in the working set; default run is unchanged.

## Backward compatibility

Non-recursive is the default and produces identical IDs/store/report to the current version. No data migration required.
