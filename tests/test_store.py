import json
from pathlib import Path

from rank.store import Store, DEFAULTS


def _clock():
    return "2026-06-29T00:00:00Z"


def test_open_creates_skeleton(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert s.data["meta"]["folder"] == str(tmp_path)
    assert s.data["items"] == {}
    assert s.data["comparisons"] == []
    assert s.data["meta"]["scale_max"] == 5


def test_sync_items_adds_and_preserves(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png", "b.png"], {"a.png": "Alpha"})
    s.set_field("a.png", "score", 4)
    # re-sync should preserve the score and update caption set
    s.sync_items(["a.png", "b.png"], {"a.png": "Alpha2"})
    assert s.data["items"]["a.png"]["score"] == 4
    assert s.data["items"]["a.png"]["caption"] == "Alpha2"


def test_sync_items_marks_missing(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png", "b.png"], {})
    s.sync_items(["a.png"], {})  # b.png removed from folder
    assert s.data["items"]["b.png"].get("missing") is True
    assert s.data["items"]["a.png"].get("missing") in (False, None)


def test_persists_and_reloads(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items(["a.png"], {})
    s.set_field("a.png", "bucket", "yes")
    s2 = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert s2.data["items"]["a.png"]["bucket"] == "yes"


def test_corrupt_file_backed_up(tmp_path: Path):
    p = tmp_path / "rank.json"
    p.write_text("{ corrupt")
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    assert (tmp_path / "rank.json.bak").exists()
    assert s.data["items"] == {}
    assert any("corrupt" in w.lower() or "back" in w.lower() for w in s.warnings)


def test_record_comparison_and_mode_run(tmp_path: Path):
    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.add_mode_run("pairwise")
    s.add_mode_run("pairwise")
    s.record_comparison("a.png", "b.png", "a.png", _clock())
    assert s.data["meta"]["modes_run"] == ["pairwise"]
    assert len(s.data["comparisons"]) == 1
