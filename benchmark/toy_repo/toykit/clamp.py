"""Range clamping."""


def clamp(x, lo, hi):
    """Constrain x to the inclusive range [lo, hi].
    clamp(5, 0, 10) -> 5, clamp(15, 0, 10) -> 10, clamp(-5, 0, 10) -> 0."""
    if x < lo:
        return lo
    if x < hi:
        return hi
    return x
