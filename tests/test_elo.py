from rank.elo import expected, update, next_pair, START_ELO


def test_expected_symmetric_is_half():
    assert abs(expected(1200, 1200) - 0.5) < 1e-9


def test_update_winner_gains():
    ra, rb = update(1200, 1200, "a")
    assert ra > 1200
    assert rb < 1200
    assert abs((ra - 1200) + (rb - 1200)) < 1e-9  # zero-sum


def test_update_draw_symmetric():
    ra, rb = update(1200, 1200, "=")
    assert abs(ra - 1200) < 1e-9 and abs(rb - 1200) < 1e-9


def test_next_pair_prefers_least_compared():
    ids = ["a", "b", "c"]
    elos = {"a": START_ELO, "b": START_ELO, "c": START_ELO}
    counts = {"a": 5, "b": 0, "c": 1}
    pair = next_pair(ids, elos, counts)
    assert "b" in pair  # least compared must be involved


def test_next_pair_none_when_too_few():
    assert next_pair(["a"], {"a": 1200}, {"a": 0}) is None
