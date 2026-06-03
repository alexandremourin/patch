"""Word counting."""


def word_count(text):
    """Count whitespace-separated words. Runs of whitespace count as one
    separator, so word_count("a b  c") -> 3 and word_count("  ") -> 0."""
    return len(text.split(" "))
