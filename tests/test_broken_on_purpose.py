"""Never merged: proves that a failing check deploys nothing."""


def test_broken_on_purpose() -> None:
    assert False, "broken on purpose"  # noqa: B011
