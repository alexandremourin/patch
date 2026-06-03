from toykit.dedupe import dedupe


def test_dedupe_preserves_order():
    assert dedupe([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_dedupe_no_duplicates():
    assert dedupe(["a", "b", "c"]) == ["a", "b", "c"]
