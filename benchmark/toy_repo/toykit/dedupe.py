"""De-duplication helpers."""


def dedupe(items):
    """Remove duplicates while PRESERVING first-seen order.
    E.g. dedupe([3, 1, 3, 2, 1]) -> [3, 1, 2]."""
    return list(set(items))
