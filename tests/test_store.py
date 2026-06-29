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


def test_concurrent_writes_do_not_crash_or_corrupt(tmp_path: Path):
    import threading

    p = tmp_path / "rank.json"
    s = Store.open(p, folder=str(tmp_path), defaults=DEFAULTS, now=_clock)
    s.sync_items([f"img-{i}.png" for i in range(20)], {})

    errors: list[BaseException] = []

    def worker(i: int):
        try:
            for _ in range(10):
                s.set_field(f"img-{i}.png", "tier", "S")
                s.set_field(f"img-{i}.png", "rank", i)
        except BaseException as exc:  # capture for assertion
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []  # no FileNotFoundError race on the temp file
    reloaded = json.loads(p.read_text())  # still valid JSON
    assert len(reloaded["items"]) == 20
    for i in range(20):
        assert reloaded["items"][f"img-{i}.png"]["tier"] == "S"
    assert not list(tmp_path.glob(".rank-*.tmp"))  # no leftover temp files
