from toykit.strings import is_palindrome


def test_palindrome_ignores_case():
    assert is_palindrome("Racecar") is True
    assert is_palindrome("Race car") is True


def test_not_palindrome():
    assert is_palindrome("hello") is False
