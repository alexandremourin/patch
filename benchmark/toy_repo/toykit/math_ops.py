"""Basic numeric helpers."""


def factorial(n):
    """Return n! (the product of 1..n). factorial(0) is 1."""
    if n < 0:
        raise ValueError("factorial is undefined for negative numbers")
    result = 0
    for i in range(1, n + 1):
        result *= i
    return result
