# Final Fix Report

## Fix 1 — Important: export ignores active working set (--filter)

**File:** `src/rank/server.py`, `export()` endpoint

**Change:** The endpoint was calling `write_report` with the full `store.data["items"]` dict,
ignoring the `item_ids` working set closed over by `create_app`. Fixed by building a subset dict
from `item_ids` (preserving order) and passing that instead:

```python
subset = {i: store.data["items"][i] for i in item_ids if i in store.data["items"]}
write_report(out, subset, mode, store.data["meta"])
```

**New test:** `tests/test_server.py::test_export_respects_working_set`
- Creates store with a.png + b.png
- Builds app with `item_ids=["a.png"]` only
- Scores a.png, POSTs /api/export
- Asserts report contains "a.png" and does NOT contain "b.png"

---

## Fix 2 — Minor: forced --port that is already taken should fail cleanly

**File:** `src/rank/cli.py`, `run()` command

**Change:** When `--port` is explicitly provided, the code now does an inline bind-probe before
launching uvicorn. If the port is already in use it prints a clean message and exits with code 1.
The auto-select path (`find_free_port`) is unchanged when `--port` is omitted.

```python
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
```

No new test added (would require binding a real port in a fixture); covered by existing CLI tests
confirming no regressions.

---

## Fix 3 — Minor: prepare() records mode run even when filter matches zero items

**File:** `src/rank/cli.py`, `prepare()`

**Change:** `store.add_mode_run(mode)` was called before the filter was applied, so an
empty-filter exit still persisted the mode into `meta.modes_run`. Moved the call to after the
filter is applied and confirmed non-empty (just before the successful `return`).

Existing test `test_prepare_discovers_and_filters` still asserts `"swipe" in modes_run` on
success — it continues to pass.

---

## Test Run

```
uv run pytest tests/test_server.py tests/test_cli.py -v
```

```
tests/test_server.py::test_state_lists_items PASSED
tests/test_server.py::test_rate_persists PASSED
tests/test_server.py::test_rate_rejects_bad_field PASSED
tests/test_server.py::test_img_served_and_traversal_blocked PASSED
tests/test_server.py::test_pairwise_flow PASSED
tests/test_server.py::test_pairwise_bad_winner_400 PASSED
tests/test_server.py::test_export_writes_report PASSED
tests/test_server.py::test_export_respects_working_set PASSED
tests/test_cli.py::test_prepare_discovers_and_filters PASSED
tests/test_cli.py::test_prepare_no_images_exits PASSED
tests/test_cli.py::test_prepare_filter_applied PASSED
tests/test_cli.py::test_prepare_empty_filter_exits PASSED
======================== 12 passed, 1 warning in 0.37s =========================
```

Full suite: `uv run pytest -q` → **47 passed, 1 warning**
