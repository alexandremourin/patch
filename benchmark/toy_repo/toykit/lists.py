"""List helpers."""


def chunk(items, size):
    """Split items into consecutive chunks of length `size`. The final chunk may
    be shorter. E.g. chunk([1,2,3,4,5], 2) -> [[1,2],[3,4],[5]]."""
    if size <= 0:
        raise ValueError("size must be positive")
    out = []
    for i in range(0, len(items) - size + 1, size):
        out.append(items[i : i + size])
    return out
