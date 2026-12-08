"""HW3 tests for UC2: search for and look up one park."""

import pandas as pd

import parkmatch


def small_table():
    """Three made-up parks for name-search tests."""
    return pd.DataFrame(
        {
            "park_code": ["aaaa", "bbbb", "cccc"],
            "full_name": ["Alpha Park", "Bravo Lake", "Charlie Park"],
        }
    )


def test_uc2_smoke():
    """
    author: peiyax
    reviewer: zl1212-ship-it
    category: smoke test
    """
    table = parkmatch.build_park_table()
    hits = parkmatch.search_parks(table, "rainier")
    assert not hits.empty

    summary = parkmatch.park_summary(table, hits["park_code"].iloc[0])
    assert isinstance(summary, dict)
    assert "name" in summary and "url" in summary


def test_uc2_one_shot():
    """
    author: peiyax
    reviewer: zl1212-ship-it
    category: one-shot test
    """
    result = parkmatch.search_parks(small_table(), "Bravo")
    assert list(result["park_code"]) == ["bbbb"]
    assert list(result["full_name"]) == ["Bravo Lake"]


def test_uc2_edge_no_match():
    """
    author: peiyax
    reviewer: zl1212-ship-it
    category: edge test
    """
    result = parkmatch.search_parks(small_table(), "Nonexistent")
    assert result.empty


def test_uc2_pattern_case():
    """
    author: peiyax
    reviewer: zl1212-ship-it
    category: pattern test
    """
    # Changing capitalization should not change the matching parks.
    table = small_table()
    for text in ["park", "PARK", "Park", "pArK"]:
        result = parkmatch.search_parks(table, text)
        assert list(result["park_code"]) == ["aaaa", "cccc"]
        
