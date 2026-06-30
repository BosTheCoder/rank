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


def test_pairwise_bad_winner_400(tmp_path: Path):
    client, _ = _setup(tmp_path, mode="pairwise")
    r = client.post("/api/pair", json={"a": "a.png", "b": "b.png", "winner": "draw"})
    assert r.status_code == 400


def test_export_writes_report(tmp_path: Path):
    client, _ = _setup(tmp_path)
    client.post("/api/rate", json={"id": "a.png", "field": "score", "value": 4})
    r = client.post("/api/export")
    assert r.status_code == 200
    assert (tmp_path / "rank-report.md").exists()


def test_export_respects_working_set(tmp_path: Path):
    """Export must only include items from the item_ids working set, not the full store."""
    (tmp_path / "a.png").write_bytes(b"\x89PNG\r\n")
    (tmp_path / "b.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["a.png", "b.png"], {})
    # Build app with only a.png in the working set
    app = create_app(store, tmp_path, "score", ["a.png"])
    client = TestClient(app)
    client.post("/api/rate", json={"id": "a.png", "field": "score", "value": 5})
    r = client.post("/api/export")
    assert r.status_code == 200
    report = (tmp_path / "rank-report.md").read_text()
    assert "a.png" in report
    assert "b.png" not in report


def test_img_serves_nested_path(tmp_path: Path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["sub/deep.png"], {})
    app = create_app(store, tmp_path, "score", ["sub/deep.png"])
    client = TestClient(app)
    assert client.get("/img/sub/deep.png").status_code == 200


def test_img_nested_traversal_blocked(tmp_path: Path):
    (tmp_path / "secret.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"\x89PNG\r\n")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    store.sync_items(["sub/deep.png"], {})
    # Put a traversal string in the working set so the membership check can't be what saves us.
    app = create_app(store, tmp_path, "score", ["sub/deep.png", "sub/../secret.txt"])
    client = TestClient(app)
    assert client.get("/img/sub/../secret.txt").status_code in (404, 400)


def test_img_symlink_escape_blocked(tmp_path: Path):
    # A symlink whose target is OUTSIDE the served folder must be refused by the
    # resolve() guard, even though the id is in the working set and the URL has no
    # '..' for the client to normalise away. This reaches the guard's reject branch.
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("nope")
    served = tmp_path / "served"
    served.mkdir()
    (served / "ok.png").write_bytes(b"\x89PNG\r\n")
    (served / "escape").symlink_to(outside, target_is_directory=True)
    store = Store.open(served / "rank.json", folder=str(served), defaults=DEFAULTS, now=_clock)
    store.sync_items(["ok.png"], {})
    app = create_app(store, served, "score", ["ok.png", "escape/secret.txt"])
    client = TestClient(app)
    assert client.get("/img/escape/secret.txt").status_code in (404, 400)
