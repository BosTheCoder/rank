from pathlib import Path

import pytest
import typer

from rank.cli import prepare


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
