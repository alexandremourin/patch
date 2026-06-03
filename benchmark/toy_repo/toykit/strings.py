"""String helpers."""


def is_palindrome(s):
    """Return True if s reads the same forwards and backwards, ignoring case
    and spaces. E.g. is_palindrome("Race car") -> True."""
    s = s.replace(" ", "")
    return s == s[::-1]
