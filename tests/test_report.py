from pathlib import Path

from rank.report import build_report, write_report
from rank.store import DEFAULTS


def test_report_orders_and_links():
    items = {
        "a.png": {"score": 2, "caption": "Alpha"},
        "b.png": {"score": 5, "caption": "Beta"},
    }
    md = build_report(items, "score", dict(DEFAULTS))
    assert md.index("Beta") < md.index("Alpha")  # higher score first
    assert "![](b.png)" in md
    assert md.startswith("# Rank report")


def test_report_uses_id_when_no_caption():
    items = {"a.png": {"score": 3}}
    md = build_report(items, "score", dict(DEFAULTS))
    assert "a.png" in md


def test_write_report(tmp_path: Path):
    items = {"a.png": {"score": 3, "caption": "Alpha"}}
    out = tmp_path / "rank-report.md"
    write_report(out, items, "score", dict(DEFAULTS))
    assert out.read_text().startswith("# Rank report")
