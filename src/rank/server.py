from __future__ import annotations

import socket
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from . import elo as elo_mod
from .report import write_report

WEB_DIR = Path(__file__).parent / "web"
RATE_FIELDS = {"bucket", "score", "tier", "rank", "note"}
# Local single-user tool whose web assets are tiny and may be edited between runs;
# never let the browser serve a stale UI.
_NO_CACHE = {"Cache-Control": "no-cache, no-store, must-revalidate"}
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
        return FileResponse(WEB_DIR / "index.html", headers=_NO_CACHE)

    @app.get("/static/{name}")
    def static(name: str):
        target = (WEB_DIR / name).resolve()
        if WEB_DIR.resolve() not in target.parents or not target.exists():
            raise HTTPException(status_code=404)
        return FileResponse(target, headers=_NO_CACHE)

    @app.get("/img/{item_id:path}")
    def img(item_id: str):
        if item_id not in id_set:
            raise HTTPException(status_code=404)
        target = (folder / item_id).resolve()
        if folder.resolve() not in target.parents or not target.is_file():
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
        if winner not in {"a", "b", "="}:
            raise HTTPException(status_code=400, detail="bad winner")
        elos, _ = _elo_state(store, [a, b])
        ra, rb = elo_mod.update(elos[a], elos[b], winner)
        store.set_field(a, "elo", ra)
        store.set_field(b, "elo", rb)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        store.record_comparison(a, b, {"a": a, "b": b, "=": "="}[winner], ts)
        return {"ok": True}

    @app.post("/api/export")
    def export():
        out = store.path.parent / "rank-report.md"
        subset = {i: store.data["items"][i] for i in item_ids if i in store.data["items"]}
        write_report(out, subset, mode, store.data["meta"])
        return {"path": str(out)}

    return app
