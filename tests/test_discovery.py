from __future__ import annotations

from pathlib import Path

from rank.discovery import find_images, IMAGE_EXTS


def test_find_images_flat_returns_bare_names(tmp_path: Path):
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "a.JPG").write_bytes(b"x")
    (tmp_path / "c.webp").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    found = find_images(tmp_path)
    # sorted case-insensitive, non-recursive, no .txt, no sub/, IDs == bare names
    assert found == ["a.JPG", "b.png", "c.webp"]


def test_find_images_recursive_returns_relative_posix(tmp_path: Path):
    (tmp_path / "top.png").write_bytes(b"x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")
    (tmp_path / "sub" / "nested").mkdir()
    (tmp_path / "sub" / "nested" / "z.jpg").write_bytes(b"x")
    (tmp_path / "sub" / "notes.txt").write_text("nope")

    found = find_images(tmp_path, recursive=True)
    assert found == ["sub/deep.png", "sub/nested/z.jpg", "top.png"]


def test_find_images_recursive_groups_by_folder_case_insensitive(tmp_path: Path):
    (tmp_path / "B").mkdir()
    (tmp_path / "B" / "x.png").write_bytes(b"x")
    (tmp_path / "a" / "y").mkdir(parents=True)
    (tmp_path / "a" / "y" / "Z.PNG").write_bytes(b"x")

    found = find_images(tmp_path, recursive=True)
    assert found == ["a/y/Z.PNG", "B/x.png"]


def test_image_exts_includes_common():
    assert {".png", ".jpg", ".jpeg", ".webp", ".gif"} <= IMAGE_EXTS
