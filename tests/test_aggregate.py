from rank.aggregate import rank_items
from rank.store import DEFAULTS


def _meta():
    return dict(DEFAULTS)


def test_rank_pairwise_by_elo():
    items = {"a": {"elo": 1300}, "b": {"elo": 1100}, "c": {"elo": 1200}}
    order = [i for i, _ in rank_items(items, "pairwise", _meta())]
    assert order == ["a", "c", "b"]


def test_rank_score_desc():
    items = {"a": {"score": 2}, "b": {"score": 5}, "c": {}}
    order = [i for i, _ in rank_items(items, "score", _meta())]
    assert order[:2] == ["b", "a"]
    assert order[-1] == "c"  # unscored last


def test_rank_swipe_yes_first():
    items = {"a": {"bucket": "no"}, "b": {"bucket": "yes"}, "c": {"bucket": "maybe"}}
    order = [i for i, _ in rank_items(items, "swipe", _meta())]
    assert order == ["b", "c", "a"]


def test_rank_listwise_tier_then_rank():
    items = {
        "a": {"tier": "A", "rank": 2},
        "b": {"tier": "S", "rank": 1},
        "c": {"tier": "A", "rank": 1},
    }
    order = [i for i, _ in rank_items(items, "listwise", _meta())]
    assert order == ["b", "c", "a"]


def test_rank_excludes_missing():
    items = {"a": {"elo": 1300}, "b": {"elo": 1400, "missing": True}}
    order = [i for i, _ in rank_items(items, "pairwise", _meta())]
    assert order == ["a"]
