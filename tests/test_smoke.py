import rank


def test_version_present():
    assert isinstance(rank.__version__, str)
    assert rank.__version__
