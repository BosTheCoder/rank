from pathlib import Path

from fastapi.testclient import TestClient

from rank.store import Store, DEFAULTS
from rank.server import create_app


def _clock():
    return "2026-06-29T00:00:00Z"


def test_index_and_assets_served(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png"], {})
    client = TestClient(create_app(store, tmp_path, "swipe", ["a.png"]))

    assert client.get("/").status_code == 200
    assert "rank" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_end_to_end_rate_persists(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png"], {})
    client = TestClient(create_app(store, tmp_path, "swipe", ["a.png"]))
    client.post("/api/rate", json={"id": "a.png", "field": "bucket", "value": "yes"})
    reloaded = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert reloaded.data["items"]["a.png"]["bucket"] == "yes"
