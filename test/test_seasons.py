"""Tests for "when to go": crowd calendars, busy and quiet months, and the sweet spot."""

import pytest

import parkmatch

# A made-up park that is busiest in July and August.
SUMMER_PARK = [10, 10, 10, 20, 40, 80, 100, 90, 50, 20, 10, 10]


@pytest.fixture(scope="module")
def monthly():
    return parkmatch.load_monthly_visits()


def test_crowd_calendar_smoke(monthly):
    calendar = parkmatch.crowd_calendar(monthly, "mora")
    assert len(calendar) == 12
    assert all(visits > 0 for visits in calendar)


def test_crowd_calendar_is_none_when_not_counted(monthly):
    # The African American Civil War Memorial has no visitor counts.
    assert parkmatch.crowd_calendar(monthly, "afam") is None


def test_busiest_and_quietest_months_one_shot():
    assert parkmatch.busiest_months(SUMMER_PARK) == [7, 8, 6]
    assert parkmatch.quietest_months(SUMMER_PARK, n=2) == [1, 2]


def test_sweet_spot_one_shot(monthly):
    # Made-up park: September still has half of July's visits, so it's the quietest month
    # in season. May has only 40%, so it's too early.
    assert parkmatch.sweet_spot(SUMMER_PARK) == {"month": 9, "peak": 7, "fewer_percent": 50}
    # Mount Rainier: June has about 46% fewer visits than July.
    mora = parkmatch.crowd_calendar(monthly, "mora")
    assert parkmatch.sweet_spot(mora) == {"month": 6, "peak": 7, "fewer_percent": 46}


def test_sweet_spot_falls_back_to_the_third_busiest_month():
    # Only the two busiest months reach half of the peak, so the third busiest is used.
    short_season = [0, 0, 0, 0, 0, 10, 100, 90, 0, 0, 0, 0]
    assert parkmatch.sweet_spot(short_season) == {"month": 6, "peak": 7, "fewer_percent": 90}


def test_in_season_one_shot():
    assert parkmatch.in_season(SUMMER_PARK, parkmatch.season_months("Summer"))
    assert not parkmatch.in_season(SUMMER_PARK, parkmatch.season_months("winter"))


def test_calendar_with_wrong_length_is_an_error():
    with pytest.raises(ValueError, match="months needs 12 values, one per month, but got 11"):
        parkmatch.sweet_spot(SUMMER_PARK[:11])


def test_calendar_with_no_visits_is_an_error():
    with pytest.raises(ValueError, match="months has no visits"):
        parkmatch.busiest_months([0] * 12)


def test_month_numbers_outside_1_to_12_are_an_error():
    with pytest.raises(ValueError, match=r"Month numbers go from 1 to 12, but got \[0, 13\]"):
        parkmatch.in_season(SUMMER_PARK, [0, 6, 13])
    with pytest.raises(ValueError, match="chosen needs at least one month"):
        parkmatch.in_season(SUMMER_PARK, [])


def test_unknown_season_is_an_error():
    wanted = "Unknown season: monsoon. Use spring, summer, fall or winter"
    with pytest.raises(ValueError, match=wanted):
        parkmatch.season_months("monsoon")


def test_sweet_spot_pattern_for_every_counted_park(monthly):
    # For every park the NPS counts, the sweet spot is never one of the two busiest
    # months, and it never has more visits than the peak.
    for code in monthly["park_code"].unique():
        calendar = parkmatch.crowd_calendar(monthly, code)
        spot = parkmatch.sweet_spot(calendar)
        assert spot["month"] not in parkmatch.busiest_months(calendar, 2)
        assert calendar[spot["month"] - 1] <= calendar[spot["peak"] - 1]
        assert 0 <= spot["fewer_percent"] <= 100
