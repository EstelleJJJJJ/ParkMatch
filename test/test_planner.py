"""Tests for plan_trip, the three-question finder, using small made-up tables."""

import pandas as pd
import pytest

import parkmatch
from parkmatch.planner import has_scenery, is_nature_site


@pytest.fixture
def table():
    return pd.DataFrame(
        {
            "park_code": ["peak", "dune", "fort", "lake"],
            "full_name": ["Peak National Park", "Dune National Monument",
                          "Old Fort National Historic Site", "Big Lake National Lakeshore"],
            "designation": ["National Park", "National Monument", "National Historic Site",
                            "National Lakeshore"],
            "states": ["WA", "NM", "IN", "IN,MI"],
            "latitude": [46.85, 32.78, 41.63, 41.65],
            "longitude": [-121.75, -106.33, -87.05, -87.05],
            "description": ["", "", "", ""],
            "topics": ["Mountains|Glaciers", "Dunes", "Forests and Woodlands|Dunes", "Lakes|Dunes"],
            "activities": ["Hiking|Stargazing", "Hiking|Junior Ranger Program", "Museum Exhibits",
                           "Swimming|Hiking"],
            "amenities": ["Restroom - Accessible", "", "Wheelchair Accessible", ""],
            "campgrounds": [3, 0, 0, 1],
            "entrance_fee": [30.0, 0.0, float("nan"), 0.0],
        }
    )


@pytest.fixture
def monthly():
    # peak is busy in summer, dune in spring, fort is the same all year, lake isn't counted
    calendars = {
        "peak": [100, 100, 100, 200, 400, 800, 1000, 900, 500, 200, 100, 100],
        "dune": [300, 400, 900, 1000, 800, 300, 200, 200, 300, 400, 300, 200],
        "fort": [10] * 12,
    }
    rows = []
    for code, calendar in calendars.items():
        for month, visits in enumerate(calendar, start=1):
            rows.append({"park_code": code, "month": month, "visits": visits})
    return pd.DataFrame(rows)


def codes(result):
    return list(result["park_code"])


def test_plan_trip_smoke_on_real_data():
    table = parkmatch.build_park_table()
    monthly = parkmatch.load_monthly_visits()
    result = parkmatch.plan_trip(table, monthly, scenery="mountains", activities=["hiking"],
                                 season="summer", limit=5)
    assert len(result) == 5
    assert {"match_score", "checks", "yearly_visits"} <= set(result.columns)


def test_desert_counts_southwest_dunes_only(table, monthly):
    # New Mexico dunes are desert; dunes in Indiana and Michigan are not.
    result = parkmatch.plan_trip(table, monthly, scenery="desert")
    assert codes(result) == ["dune"]
    assert result.loc[0, "checks"] == [("Deserts and canyons", True)]


def test_desert_leaves_out_dunes_on_the_pacific_coast(table, monthly):
    # The same dunes near San Francisco are not a desert, so nothing matches.
    moved = ["CA", 37.8, -122.5]
    table.loc[table["park_code"] == "dune", ["states", "latitude", "longitude"]] = moved
    assert parkmatch.plan_trip(table, monthly, scenery="desert").empty


def made_up_park(name, topics, description, latitude, longitude):
    return pd.Series({"full_name": name, "topics": topics, "description": description,
                      "latitude": latitude, "longitude": longitude})


def test_has_scenery_reads_names_and_descriptions():
    # No NPS topics at all, like Great Smoky Mountains National Park.
    smoky = made_up_park("Smoky Mountains National Park", "", "Old forests on misty ridges.",
                         35.6, -83.5)
    assert has_scenery(smoky, "mountains")  # from the name
    assert has_scenery(smoky, "forest")  # from the description
    assert not has_scenery(smoky, "coast")
    assert not has_scenery(smoky, "desert")


def test_desert_words_count_only_in_the_dry_southwest():
    cactus = made_up_park("Cactus Flats National Monument", "", "A desert full of cacti.",
                          32.2, -110.8)
    assert has_scenery(cactus, "desert")
    # The same name and words in Washington, DC don't make a desert.
    cactus["latitude"], cactus["longitude"] = 38.9, -77.0
    assert not has_scenery(cactus, "desert")


def test_petrified_forest_is_a_desert_not_a_forest():
    petrified = made_up_park("Petrified Forest National Park", "Petrified Wood",
                             "A forest of trees turned to stone.", 35.0, -109.8)
    assert has_scenery(petrified, "desert")
    assert not has_scenery(petrified, "forest")


def test_unknown_scenery_is_an_error():
    park = made_up_park("Peak National Park", "Mountains", "", 46.85, -121.75)
    with pytest.raises(ValueError, match="Unknown scenery: jungle. Use one of: mountains"):
        has_scenery(park, "jungle")


def test_scenery_finds_famous_parks_on_real_data():
    table = parkmatch.build_park_table().set_index("park_code", drop=False)
    assert has_scenery(table.loc["grsm"], "mountains")  # it has no NPS topics at all
    assert has_scenery(table.loc["grsm"], "forest")
    for code in ["grca", "jotr", "sagu", "deva", "whsa"]:
        assert has_scenery(table.loc[code], "desert")
    for code in ["goga", "pore", "indu"]:  # dunes by the ocean or by Lake Michigan
        assert not has_scenery(table.loc[code], "desert")


def test_activities_and_free_entry_one_shot(table, monthly):
    # lake passes all three; dune and peak pass two of three; fort passes none and is left out.
    result = parkmatch.plan_trip(table, monthly, activities=["hiking", "camping"], needs=["free"])
    assert codes(result) == ["lake", "dune", "peak"]
    assert list(result["match_score"]) == [1.0, 2 / 3, 2 / 3]


def test_season_and_fewer_crowds_one_shot(table, monthly):
    # Summer: peak is in season but busy, dune is quiet but off season, fort passes both.
    # lake has no visit counts, so nothing about the season can be checked and it's left out.
    result = parkmatch.plan_trip(table, monthly, season="summer", needs=["quiet"])
    assert codes(result) == ["fort", "dune", "peak"]
    assert result.loc[0, "checks"] == [("In season in summer", True), ("Fewer crowds", True)]


def test_kids_accessible_and_states(table, monthly):
    result = parkmatch.plan_trip(table, monthly, needs=["kids", "accessible"])
    assert set(codes(result)) == {"peak", "dune", "fort"}
    in_indiana = parkmatch.plan_trip(table, monthly, states=["in"])
    assert codes(in_indiana) == ["fort", "lake"]  # lake has no visit counts, so it goes last
    assert parkmatch.plan_trip(table, monthly, states=["ZZ"]).empty
    assert len(parkmatch.plan_trip(table, monthly, limit=1)) == 1


def test_states_ignore_spaces_and_case(table, monthly):
    # Same rule as find_parks: " MI " finds a park listed as "IN, mi".
    table.loc[table["park_code"] == "lake", "states"] = "IN, mi"
    assert codes(parkmatch.plan_trip(table, monthly, states=[" MI "])) == ["lake"]


def test_scenery_puts_nature_sites_first(table, monthly):
    # Both match "forest", but the lakeshore is a nature site and the fort is a historic one.
    result = parkmatch.plan_trip(table, monthly, scenery="forest")
    assert codes(result) == ["lake", "fort"]
    assert is_nature_site("National Park") and not is_nature_site("National Historical Park")
    assert not is_nature_site(float("nan"))


def test_unknown_choices_are_errors(table, monthly):
    wanted = "Unknown scenery: beach. Use one of: mountains, coast, desert, forest"
    with pytest.raises(ValueError, match=wanted):
        parkmatch.plan_trip(table, monthly, scenery="beach")
    with pytest.raises(ValueError, match="Unknown activity: surfing"):
        parkmatch.plan_trip(table, monthly, activities=["surfing"])
    with pytest.raises(ValueError, match="Unknown need: pets"):
        parkmatch.plan_trip(table, monthly, needs=["pets"])
    with pytest.raises(ValueError, match="Unknown season: monsoon"):
        parkmatch.plan_trip(table, monthly, season="monsoon")


def test_results_pattern_on_real_data():
    # For any choices, results are sorted best first and every park passes at least one check.
    table = parkmatch.build_park_table()
    monthly = parkmatch.load_monthly_visits()
    choices = [
        {"scenery": "coast", "activities": ["water"], "season": "summer"},
        {"scenery": "desert", "activities": ["hiking", "stars"], "season": "spring",
         "needs": ["quiet"]},
        {"activities": ["history"], "needs": ["kids", "free"]},
    ]
    for choice in choices:
        result = parkmatch.plan_trip(table, monthly, **choice)
        scores = list(result["match_score"])
        assert scores == sorted(scores, reverse=True)
        assert all(any(passed for _, passed in checks) for checks in result["checks"])
