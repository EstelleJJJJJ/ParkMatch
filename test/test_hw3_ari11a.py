"""HW3 tests for compare_parks(), the function of use case 3, using the mock data"""

import pandas as pd
import pytest
from parkmatch.matcher import compare_parks

table = pd.DataFrame(
    {
        "park_code": ["a", "b", "c"],
        "full_name": ["Park A", "Park B", "Park C"],
        "designation": ["Park", "Reserve", "Park"],
        "states": ["WA", "OR", "WA,OR"],
        "entrance_fee": [0.0, 15.0, float("nan")],
        "campgrounds": [0, 2, 1],
        "visits": [300, 100, 200],
    }
)


def test_compare_parks_smoke():
    """Check the comparison table is not empty.
    author: ari11a
    reviewer: EstelleJJJJJ
    category: smoke test
    """
    result = compare_parks(table, ["a", "b"])
    assert not result.empty
    assert result.columns.tolist() == ["a", "b"]


def test_compare_parks_one_shot():
    """Check fees, campgrounds and visits for two known parks.
    author: ari11a
    reviewer: EstelleJJJJJ
    category: one-shot test
    """
    result = compare_parks(table, ["b", "a"])
    assert result.loc["entrance_fee", "b"] == 15
    assert result.loc["entrance_fee", "a"] == 0
    assert result.loc["campgrounds", "b"] == 2
    assert result.loc["visits", "a"] == 300


def test_compare_parks_edge():
    """Check that an unknown park code raises the expected error.
    author: ari11a
    reviewer: EstelleJJJJJ
    category: edge test
    """
    with pytest.raises(ValueError, match="Unknown park code: invalid"):
        compare_parks(table, ["a", "invalid"])


def test_compare_parks_multiple_invalid_codes_edge():
    """Check that the error message includes all unknown park codes.
    author: ari11a
    reviewer: EstelleJJJJJ
    category: edge test
    """
    with pytest.raises(ValueError, match="Unknown park code: invalid1, invalid2"):
        compare_parks(table, ["invalid1", "a", "invalid2"])


def test_compare_parks_pattern():
    """Check whether the output columns follow the input park order.
    author: ari11a
    reviewer: EstelleJJJJJ
    category: pattern test
    """
    selections = [
        ["a", "b"],
        ["b", "a"],
        ["c", "a"],
        ["a", "b", "c"],
        ["c", "b", "a"],
    ]

    for codes in selections:
        result = compare_parks(table, codes)
        assert result.columns.tolist() == codes
