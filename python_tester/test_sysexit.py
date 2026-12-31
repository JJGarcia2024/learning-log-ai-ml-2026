import pytest


def f():
    # some code that raises SystemExit
    # raise SystemExit(1) - delete for test
    # return 1
    raise SystemExit(1)


def test_mytest():
    with pytest.raises(SystemExit):
        f()
