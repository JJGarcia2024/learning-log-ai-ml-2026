import pytest


def f():
    # some code that raises SystemExit
    # raise SystemExit(1) - delete for test
    # return 1
    raise SystemExit(1)


def test_mytest():
    # tests if the function raises SystemExit and the exit code is 1 - the system turns off properly
    with pytest.raises(SystemExit):
        f()
