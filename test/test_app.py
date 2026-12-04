"""Tests for the web page. Streamlit's AppTest runs app.py without a browser."""

from streamlit.testing.v1 import AppTest


def start_page():
    """Run the page once, the way it looks when someone opens it."""
    return AppTest.from_file("../app.py", default_timeout=60).run()


def test_page_opens_with_all_parks():
    page = start_page()
    assert not page.exception
    assert page.header[0].value == "475 parks found"


def test_filters_narrow_the_list():
    page = start_page()
    page.multiselect(key="states").select("WA").run()
    page.multiselect(key="activities").select("Hiking").select("Camping").run()
    assert page.header[0].value == "11 parks found"
    assert page.dataframe[0].value["Park"][0] == "Olympic National Park"


def test_compare_two_parks():
    page = start_page()
    compare = page.multiselect(key="compare")
    compare.select("Olympic National Park")
    compare.select("Mount Rainier National Park").run()
    comparison = page.table[0].value
    parks = ["Olympic National Park", "Mount Rainier National Park"]
    assert list(comparison.columns) == parks
    assert comparison.loc["Entrance fee", "Olympic National Park"] == "$15"


def test_compare_says_unknown_for_missing_values():
    page = start_page()
    compare = page.multiselect(key="compare")
    compare.select("Olympic National Park")
    compare.select("African American Civil War Memorial").run()
    comparison = page.table[0].value
    assert comparison.loc["Type", "African American Civil War Memorial"] == "unknown"
