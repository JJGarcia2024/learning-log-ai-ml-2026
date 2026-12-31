import pytest


def f():
    # some code that raises SystemExit
    # raise SystemExit(1) - delete for test
    # return 1
    raise SystemExit(1)


def test_mytest():
    # tests if the function raises SystemExit regardless of number and the system turns off properly
    with pytest.raises(SystemExit):
        f()
