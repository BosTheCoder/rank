from pathlib import Path

import pytest
import typer

from rank.cli import prepare, finalize_report
from rank.store import Store, DEFAULTS


def test_prepare_discovers_and_filters(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    store, folder, ids, warnings = prepare(tmp_path, "swipe", None, None, None)
    assert ids == ["a.png", "b.png"]
    assert "swipe" in store.data["meta"]["modes_run"]


def test_prepare_no_images_exits(tmp_path: Path):
    with pytest.raises(typer.Exit):
        prepare(tmp_path, "swipe", None, None, None)


def test_prepare_filter_applied(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None)
    store.set_field("a.png", "bucket", "yes")
    store2, _, ids2, _ = prepare(tmp_path, "pairwise", None, "bucket=yes", None)
    assert ids2 == ["a.png"]


def test_prepare_empty_filter_exits(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    with pytest.raises(typer.Exit):
        prepare(tmp_path, "pairwise", None, "bucket=yes", None)


def test_prepare_overrides_meta_fresh(tmp_path: Path):
    (tmp_path / "img.png").write_bytes(b"x")
    store, _, _, _ = prepare(
        tmp_path, "swipe", None, None, None,
        buckets=["bad", "ok", "love"], tiers=["1", "2"], scale=10,
    )
    assert store.data["meta"]["buckets"] == ["bad", "ok", "love"]
    assert store.data["meta"]["tiers"] == ["1", "2"]
    assert store.data["meta"]["scale_max"] == 10


def test_prepare_overrides_existing_store(tmp_path: Path):
    (tmp_path / "img.png").write_bytes(b"x")
    # First call creates the store with defaults
    prepare(tmp_path, "swipe", None, None, None)
    # Second call with override buckets updates the existing store
    store, _, _, _ = prepare(tmp_path, "swipe", None, None, None, buckets=["x", "y"])
    assert store.data["meta"]["buckets"] == ["x", "y"]


def test_finalize_report_writes_working_set(tmp_path: Path):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "b.png").write_bytes(b"x")
    store = Store.open(tmp_path / "rank.json", folder=str(tmp_path), defaults=DEFAULTS)
    store.sync_items(["a.png", "b.png"], {})
    store.set_field("a.png", "score", 4)

    path = finalize_report(store, "score", ["a.png"])
    assert path.exists()
    content = path.read_text(encoding="utf-8")
    assert "a.png" in content
    assert "b.png" not in content


def test_prepare_recursive_discovers_subfolders(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None, recursive=True)
    assert ids == ["sub/deep.png", "top.png"]


def test_prepare_default_is_flat(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    store, folder, ids, _ = prepare(tmp_path, "swipe", None, None, None)
    assert ids == ["top.png"]
