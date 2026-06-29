import json
from pathlib import Path

from rank.captions import load_captions


def test_load_json_captions(tmp_path: Path):
    (tmp_path / "captions.json").write_text(json.dumps({"a.png": "Alpha", "b.png": "Beta"}))
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {"a.png": "Alpha", "b.png": "Beta"}
    assert warnings == []


def test_priority_json_over_csv(tmp_path: Path):
    (tmp_path / "captions.json").write_text(json.dumps({"a.png": "from-json"}))
    (tmp_path / "captions.csv").write_text("a.png,from-csv\n")
    mapping, _ = load_captions(tmp_path)
    assert mapping["a.png"] == "from-json"


def test_csv_captions(tmp_path: Path):
    (tmp_path / "captions.csv").write_text("filename,caption\na.png,Alpha\nb.png,Beta\n")
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {"a.png": "Alpha", "b.png": "Beta"}
    assert warnings == []


def test_malformed_json_warns_not_raises(tmp_path: Path):
    (tmp_path / "captions.json").write_text("{ not valid json ")
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {}
    assert len(warnings) == 1


def test_no_sidecar_returns_empty(tmp_path: Path):
    mapping, warnings = load_captions(tmp_path)
    assert mapping == {}
    assert warnings == []
