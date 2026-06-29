from pathlib import Path

from rank.discovery import find_images, IMAGE_EXTS


def test_find_images_sorted_and_filtered(tmp_path: Path):
    (tmp_path / "b.png").write_bytes(b"x")
    (tmp_path / "a.JPG").write_bytes(b"x")
    (tmp_path / "c.webp").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("nope")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "deep.png").write_bytes(b"x")

    found = find_images(tmp_path)
    names = [p.name for p in found]
    assert names == ["a.JPG", "b.png", "c.webp"]  # sorted case-insensitive, non-recursive, no .txt


def test_image_exts_includes_common():
    assert {".png", ".jpg", ".jpeg", ".webp", ".gif"} <= IMAGE_EXTS
