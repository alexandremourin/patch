from toykit.wordcount import word_count


def test_word_count_collapses_whitespace():
    assert word_count("a b  c") == 3


def test_word_count_edges():
    assert word_count("hello") == 1
    assert word_count("   ") == 0
