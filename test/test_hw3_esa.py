"""HW3 tests for find_parks(), the function behind use case 1 (find parks you like)."""

import pandas as pd

import parkmatch


def small_table():
    """Three made-up parks with only the columns these tests need."""
    return pd.DataFrame(
        {
            "full_name": ["Alpha Park", "Bravo Lake", "Charlie Trail"],
            "activities": ["Hiking|Camping", "Boating", "Hiking"],
            "amenities": ["Restroom", "Restroom", "Restroom"],
            "entrance_fee": [30.0, 0.0, float("nan")],  # nan means the fee is unknown
        }
    )


def test_find_parks_smoke():
    """
    author: zl1212-ship-it
    reviewer: peiyax
    category: smoke test
    """
    table = parkmatch.build_park_table()
    result = parkmatch.find_parks(table, states=["WA"], activities=["Hiking"])
    assert isinstance(result, pd.DataFrame)


def test_find_parks_one_shot():
    """
    author: zl1212-ship-it
    reviewer: peiyax
    category: one-shot test
    """
    result = parkmatch.find_parks(small_table(), activities=["Hiking"], max_fee=50)
    assert list(result["full_name"]) == ["Alpha Park"]
    assert list(result["match_reasons"]) == ["Has Hiking; entrance fee $30."]


def test_find_parks_edge_zero_fee():
    """
    author: zl1212-ship-it
    reviewer: peiyax
    category: edge test
    """
    # A fee limit of $0 keeps the free park and leaves out the park with an unknown fee.
    result = parkmatch.find_parks(small_table(), max_fee=0)
    assert list(result["full_name"]) == ["Bravo Lake"]


def test_find_parks_edge_no_match():
    """
    author: zl1212-ship-it
    reviewer: peiyax
    category: edge test
    """
    # An activity that no park has should give an empty table, not an error.
    result = parkmatch.find_parks(small_table(), activities=["Skiing"])
    assert result.empty


def test_find_parks_pattern_fee_limit():
    """
    author: zl1212-ship-it
    reviewer: peiyax
    category: pattern test
    """
    # Raising the fee limit can only add parks, so the counts should never go down.
    table = parkmatch.build_park_table()
    counts = []
    for fee in [0, 10, 20, 30, 40]:
        counts.append(len(parkmatch.find_parks(table, max_fee=fee)))
    assert counts == sorted(counts)
    assert counts[0] < counts[-1]  # and $40 finds more parks than $0
