from toykit.clamp import clamp


def test_clamp_within_range():
    assert clamp(5, 0, 10) == 5


def test_clamp_bounds():
    assert clamp(15, 0, 10) == 10
    assert clamp(-5, 0, 10) == 0
