"""Tests for the matcher functions, using a small made-up table."""

import pandas as pd
import pytest

from parkmatch import matcher


@pytest.fixture
def table():
    return pd.DataFrame(
        {
            "park_code": ["aaaa", "bbbb", "cccc", "dddd"],
            "full_name": ["Alpha National Park", "Bravo Lake", "Charlie Trail", "Delta Park"],
            "designation": ["National Park", "National Recreation Area", float("nan"), "Park"],
            "states": ["WA", "WA,OR", "TN,NC", "CA"],
            "description": ["a", "b", "c", "d"],
            "url": ["u1", "u2", "u3", "u4"],
            "image_url": ["i1", "i2", "i3", "i4"],
            "activities": ["Hiking|Camping", "Hiking|Boating", "Hiking", float("nan")],
            "amenities": ["Restroom", "Restroom|Picnic Table", float("nan"), "Restroom"],
            "campgrounds": [3, 1, 0, 2],
            "entrance_fee": [30.0, 0.0, float("nan"), 10.0],
            "visits": [1000.0, 5000.0, float("nan"), 200.0],
        }
    )


def test_states_filter_includes_multi_state_parks(table):
    """Check that multi-state parks match any of their states."""
    assert set(matcher.find_parks(table, states=["or"])["park_code"]) == {"bbbb"}
    assert set(matcher.find_parks(table, states=["WA"])["park_code"]) == {"aaaa", "bbbb"}


def test_states_filter_ignores_spaces_and_case(table):
    """Check that state matching ignores spaces and letter case."""
    table.loc[table["park_code"] == "bbbb", "states"] = "WA, or"

    hits = matcher.find_parks(table, states=[" OR "])

    assert set(hits["park_code"]) == {"bbbb"}


def test_max_fee_leaves_out_unknown_fees(table):
    """Check that parks with unknown or excessive fees are excluded."""
    assert set(matcher.find_parks(table, max_fee=20)["park_code"]) == {"bbbb", "dddd"}


def test_negative_fee_is_an_error(table):
    """Check that a negative fee limit raises the expected ValueError."""
    with pytest.raises(ValueError, match="max_fee can't be negative, but it was -5"):
        matcher.find_parks(table, max_fee=-5)


def test_needs_campground(table):
    """Check that parks without campgrounds are excluded when required."""
    hits = matcher.find_parks(table, needs_campground=True)
    assert set(hits["park_code"]) == {"aaaa", "bbbb", "dddd"}


def test_score_and_order(table):
    """Check that match scores and park rankings are correct."""
    hits = matcher.find_parks(table, activities=["Hiking", "Camping"])
    assert list(hits["park_code"]) == ["aaaa", "bbbb", "cccc"]
    assert list(hits["match_score"]) == [1.0, 0.5, 0.5]  # ties sorted by visits


def test_no_scored_criteria_gives_score_one(table):
    """Check that parks receive a full score when no features are selected."""
    hits = matcher.find_parks(table, states=["WA"])
    assert list(hits["match_score"]) == [1.0, 1.0]
    assert list(hits["park_code"]) == ["bbbb", "aaaa"]


def test_match_reasons(table):
    """Check that match reasons correctly describe park features and fees."""
    hits = matcher.find_parks(
        table, activities=["Hiking"], amenities=["Picnic Table"], max_fee=50, needs_campground=True
    )
    reasons = dict(zip(hits["park_code"], hits["match_reasons"]))
    assert reasons["bbbb"] == "Has Hiking and Picnic Table; free entrance; 1 campground."
    assert reasons["aaaa"] == "Has Hiking; missing Picnic Table; entrance fee $30; 3 campgrounds."


def test_no_match_gives_empty_table(table):
    """Check that no matching parks returns an empty DataFrame."""
    assert matcher.find_parks(table, states=["NY"]).empty


def test_compare_parks(table):
    """Check that parks are compared correctly in the requested order."""
    comparison = matcher.compare_parks(table, ["aaaa", "bbbb"])
    assert list(comparison.columns) == ["aaaa", "bbbb"]
    assert comparison.loc["campgrounds", "aaaa"] == 3
    with pytest.raises(ValueError, match="Unknown park code: zzzz"):
        matcher.compare_parks(table, ["aaaa", "zzzz"])


def test_compare_parks_needs_two_parks(table):
    """Check that selecting only one park raises the expected ValueError."""
    with pytest.raises(ValueError, match="Please select at least two parks"):
        matcher.compare_parks(table, ["aaaa"])


def test_search_parks(table):
    """Check that park name searches ignore letter case and handle no matches."""
    assert list(matcher.search_parks(table, "LAKE")["park_code"]) == ["bbbb"]
    assert matcher.search_parks(table, "nothing like this").empty


def test_park_summary(table):
    """Check that park details and missing values are handled correctly."""
    summary = matcher.park_summary(table, "cccc")
    assert summary["activities"] == ["Hiking"]
    assert summary["fee"] == "entrance fee unknown"
    assert summary["designation"] is None and summary["visits"] is None
    with pytest.raises(ValueError, match="Unknown park code: zzzz"):
        matcher.park_summary(table, "zzzz")


def test_fee_text():
    """Check that free, paid, and unknown entrance fees are formatted correctly."""
    assert matcher.fee_text(0) == "free entrance"
    assert matcher.fee_text(12.5) == "entrance fee $12.5"
    assert matcher.fee_text(float("nan")) == "entrance fee unknown"
