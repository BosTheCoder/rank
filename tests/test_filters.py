import pytest

from rank.filters import parse_filter, apply_filter


def test_parse_equals_string():
    assert parse_filter("bucket=yes") == ("bucket", "=", "yes")


def test_parse_gte_numeric():
    assert parse_filter("score>=4") == ("score", ">=", 4)


def test_parse_unknown_field_raises():
    with pytest.raises(ValueError):
        parse_filter("color=red")


def test_apply_none_returns_all_non_missing():
    items = {"a.png": {}, "b.png": {"missing": True}}
    assert apply_filter(items, None) == ["a.png"]


def test_apply_bucket_equals():
    items = {"a.png": {"bucket": "yes"}, "b.png": {"bucket": "no"}}
    assert apply_filter(items, "bucket=yes") == ["a.png"]


def test_apply_score_gte():
    items = {"a.png": {"score": 5}, "b.png": {"score": 2}, "c.png": {"score": 4}}
    assert apply_filter(items, "score>=4") == ["a.png", "c.png"]
