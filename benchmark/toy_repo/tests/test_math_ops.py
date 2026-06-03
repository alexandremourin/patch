from toykit.math_ops import factorial


def test_factorial_base_case():
    assert factorial(0) == 1


def test_factorial_small():
    assert factorial(5) == 120
    assert factorial(1) == 1
