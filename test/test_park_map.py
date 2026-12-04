"""Tests for the map and its table."""

import pandas as pd

import parkmatch
from parkmatch import park_map


def small_table():
    """Three made-up parks. Charlie Trail has no location."""
    return pd.DataFrame(
        {
            "full_name": ["Alpha Park", "Bravo Lake", "Charlie Trail"],
            "states": ["WA", "WA,OR", "CA"],
            "url": [
                "https://example.org/a",
                "https://example.org/b",
                "https://example.org/c",
            ],
            "latitude": [47.8, 46.2, float("nan")],
            "longitude": [-123.6, -121.5, float("nan")],
        }
    )


def map_html(table):
    """The map as HTML, which is what the browser shows."""
    return park_map.make_park_map(table).get_root().render()


def count_dots(html):
    """Count the dots on the map.

    Each dot is one L.circleMarker( call in the map's JavaScript.
    """
    return html.count("L.circleMarker(")


def test_one_dot_for_each_park_with_a_location():
    html = map_html(small_table())
    assert count_dots(html) == 2  # Charlie Trail has no location


def test_popup_has_the_name_and_link():
    html = map_html(small_table())
    assert "Alpha Park" in html
    assert "https://example.org/a" in html
    assert "https://example.org/c" not in html  # not on the map


def test_names_with_ampersand_show_correctly():
    table = small_table()
    table.loc[0, "full_name"] = "Rock & River Park"
    assert "Rock &amp; River Park" in map_html(table)


def test_map_table_keeps_every_park():
    rows = park_map.map_table(small_table())
    assert list(rows.columns) == ["Park", "States", "NPS page"]
    assert list(rows["Park"]) == ["Alpha Park", "Bravo Lake", "Charlie Trail"]


def test_all_real_parks_are_on_the_map():
    table = parkmatch.build_park_table()
    assert count_dots(map_html(table)) == len(table)
