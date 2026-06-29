### Task 9: FastAPI server + endpoints

**Files:**
- Create: `src/rank/server.py`
- Test: `tests/test_server.py`

**Interfaces:**
- Consumes: `store.Store`, `filters.apply_filter`, `elo`, `aggregate`, `report`.
- Produces:
  - `server.create_app(store: Store, folder: Path, mode: str, item_ids: list[str]) -> FastAPI` — app factory. `item_ids` is the filtered, ordered working set.
  - Endpoints:
    - `GET /` → serves `web/index.html`.
    - `GET /static/{file}` → serves `web/app.js`, `web/style.css` (and any web asset).
    - `GET /img/{item_id}` → serves the image file from `folder` (404 if not present; guard against path traversal — only basenames in `item_ids`).
    - `GET /api/state` → `{"mode":..., "meta":..., "items":[{"id","caption","score","bucket","elo","tier","rank","note"} for id in item_ids]}`.
    - `POST /api/rate` body `{"id","field","value"}` → `store.set_field`; returns `{"ok": true}`. Rejects field not in `{"bucket","score","tier","rank","note"}` with 400.
    - `GET /api/pair` → `{"a":{id,caption}, "b":{...}}` or `{"done": true}` — uses `elo.next_pair` over `item_ids` with current elos + comparison counts derived from `store.data["comparisons"]`.
    - `POST /api/pair` body `{"a","b","winner"}` (winner in `a|b|=`) → updates both elos via `elo.update`, stores them with `set_field`, records comparison; returns `{"ok": true}`.
    - `POST /api/export` → writes `rank-report.md` next to `rank.json`; returns `{"path": "..."}`.
  - `server.find_free_port(host: str, base: int = 8770, tries: int = 50) -> int`.

- [ ] **Step 1: Write the failing test** — `tests/test_server.py`

```python
from pathlib import Path

from fastapi.testclient import TestClient

from rank.store import Store, DEFAULTS
from rank.server import create_app


def _clock():
    return "2026-06-29T00:00:00Z"


def _setup(tmp_path: Path, mode="score"):
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    (tmp_path / "b.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png", "b.png"], {"a.png": "Alpha"})
    app = create_app(store, tmp_path, mode, ["a.png", "b.png"])
    return TestClient(app), store


def test_state_lists_items(tmp_path: Path):
    client, _ = _setup(tmp_path)
    r = client.get("/api/state")
    assert r.status_code == 200
    data = r.json()
    assert data["mode"] == "score"
    ids = [i["id"] for i in data["items"]]
    assert ids == ["a.png", "b.png"]


def test_rate_persists(tmp_path: Path):
    client, store = _setup(tmp_path)
    r = client.post("/api/rate", json={"id": "a.png", "field": "score", "value": 4})
    assert r.status_code == 200
    assert store.data["items"]["a.png"]["score"] == 4


def test_rate_rejects_bad_field(tmp_path: Path):
    client, _ = _setup(tmp_path)
    r = client.post("/api/rate", json={"id": "a.png", "field": "elo", "value": 9})
    assert r.status_code == 400


def test_img_served_and_traversal_blocked(tmp_path: Path):
    client, _ = _setup(tmp_path)
    assert client.get("/img/a.png").status_code == 200
    assert client.get("/img/../rank.json").status_code in (404, 400)


def test_pairwise_flow(tmp_path: Path):
    client, store = _setup(tmp_path, mode="pairwise")
    pair = client.get("/api/pair").json()
    assert set(pair.keys()) >= {"a", "b"}
    r = client.post("/api/pair", json={"a": "a.png", "b": "b.png", "winner": "a"})
    assert r.status_code == 200
    assert store.data["items"]["a.png"]["elo"] > store.data["items"]["b.png"]["elo"]
    assert len(store.data["comparisons"]) == 1


def test_export_writes_report(tmp_path: Path):
    client, _ = _setup(tmp_path)
    client.post("/api/rate", json={"id": "a.png", "field": "score", "value": 4})
    r = client.post("/api/export")
    assert r.status_code == 200
    assert (tmp_path / "rank-report.md").exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_server.py -v`
Expected: FAIL (ImportError).

- [ ] **Step 3: Write `src/rank/server.py`**

```python
from __future__ import annotations

import socket
from collections import Counter
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from . import elo as elo_mod
from .report import write_report

WEB_DIR = Path(__file__).parent / "web"
RATE_FIELDS = {"bucket", "score", "tier", "rank", "note"}
_RATING_KEYS = ["caption", "bucket", "score", "elo", "tier", "rank", "note"]


def find_free_port(host: str, base: int = 8770, tries: int = 50) -> int:
    for port in range(base, base + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free port in range {base}-{base + tries}")


def _elo_state(store, item_ids):
    elos = {}
    counts = Counter()
    for c in store.data.get("comparisons", []):
        counts[c["a"]] += 1
        counts[c["b"]] += 1
    for i in item_ids:
        elos[i] = store.data["items"].get(i, {}).get("elo", elo_mod.START_ELO)
    return elos, counts


def create_app(store, folder: Path, mode: str, item_ids: list[str]) -> FastAPI:
    folder = Path(folder)
    app = FastAPI()
    id_set = set(item_ids)

    @app.get("/")
    def index():
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/static/{name}")
    def static(name: str):
        target = (WEB_DIR / name).resolve()
        if WEB_DIR.resolve() not in target.parents or not target.exists():
            raise HTTPException(status_code=404)
        return FileResponse(target)

    @app.get("/img/{item_id}")
    def img(item_id: str):
        if item_id not in id_set:
            raise HTTPException(status_code=404)
        target = folder / item_id
        if not target.exists():
            raise HTTPException(status_code=404)
        return FileResponse(target)

    @app.get("/api/state")
    def state():
        items = []
        for i in item_ids:
            entry = store.data["items"].get(i, {})
            row = {"id": i}
            for k in _RATING_KEYS:
                row[k] = entry.get(k)
            items.append(row)
        return {"mode": mode, "meta": store.data["meta"], "items": items}

    @app.post("/api/rate")
    def rate(body: dict):
        field = body.get("field")
        if field not in RATE_FIELDS:
            raise HTTPException(status_code=400, detail=f"bad field {field}")
        store.set_field(body["id"], field, body.get("value"))
        return {"ok": True}

    @app.get("/api/pair")
    def get_pair():
        elos, counts = _elo_state(store, item_ids)
        pair = elo_mod.next_pair(item_ids, elos, counts)
        if pair is None:
            return {"done": True}
        a, b = pair
        ca = store.data["items"].get(a, {}).get("caption")
        cb = store.data["items"].get(b, {}).get("caption")
        return {"a": {"id": a, "caption": ca}, "b": {"id": b, "caption": cb}}

    @app.post("/api/pair")
    def post_pair(body: dict):
        a, b, winner = body["a"], body["b"], body["winner"]
        elos, _ = _elo_state(store, [a, b])
        ra, rb = elo_mod.update(elos[a], elos[b], winner)
        store.set_field(a, "elo", ra)
        store.set_field(b, "elo", rb)
        from datetime import datetime, timezone

        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        store.record_comparison(a, b, {"a": a, "b": b, "=": "="}[winner], ts)
        return {"ok": True}

    @app.post("/api/export")
    def export():
        out = store.path.parent / "rank-report.md"
        write_report(out, store.data["items"], mode, store.data["meta"])
        return {"path": str(out)}

    return app
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_server.py -v`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add -A && git commit -m "feat: FastAPI server + rating/pairwise/export endpoints

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>"
```

---

