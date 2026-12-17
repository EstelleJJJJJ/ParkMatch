"""Tests for the web page. Streamlit's AppTest runs app.py without a browser."""

from streamlit.testing.v1 import AppTest


def start_page():
    """Run the page once, the way it looks when someone opens it."""
    return AppTest.from_file("../app.py", default_timeout=90).run()


def headings(page):
    return [heading.value for heading in page.subheader]


def search_results(page):
    # The list on the Search tab is the table with a "Why it matches" column.
    tables = [frame.value for frame in page.dataframe]
    return next(table for table in tables if "Why it matches" in table.columns)


def test_page_opens_with_all_parks():
    page = start_page()
    assert not page.exception
    assert len(page.tabs) == 3
    assert "475 parks found" in headings(page)
    # Before any answers, the first tab shows the most visited national parks.
    assert "Most visited national parks" in headings(page)
    assert "Up close: Great Smoky Mountains National Park" in headings(page)


def test_filters_narrow_the_list():
    page = start_page()
    page.multiselect(key="states").select("WA").run()
    page.multiselect(key="activities").select("Hiking").select("Camping").run()
    assert "11 parks found" in headings(page)
    assert search_results(page)["Park"][0] == "Olympic National Park"


def test_three_questions_find_desert_parks():
    page = start_page()
    page.pills(key="scenery").set_value("desert")
    page.pills(key="plan_activities").set_value(["hiking"])
    page.pills(key="season").set_value("spring").run()
    assert not page.exception
    cards = [button.key for button in page.button if button.key.startswith("card_open_")]
    assert cards[:3] == ["card_open_lake", "card_open_zion", "card_open_grca"]
    assert "Up close: Lake Mead National Recreation Area" in headings(page)


def test_details_button_opens_another_park():
    page = start_page()
    page.button(key="card_open_zion").click().run()
    assert "Up close: Zion National Park" in headings(page)


def test_compare_button_fills_the_compare_tab():
    page = start_page()
    page.button(key="card_add_grsm").click().run()
    page.button(key="card_add_zion").click().run()
    chosen = ["Great Smoky Mountains National Park", "Zion National Park"]
    assert page.multiselect(key="compare").value == chosen
    assert page.button(key="card_add_zion").label == "Added"
    assert list(page.table[0].value.columns) == chosen


def test_look_up_shows_the_sweet_spot():
    page = start_page()
    page.selectbox(key="park").select("Mount Rainier National Park").run()
    sweet_spots = [metric.value for metric in page.metric if metric.label == "Sweet spot"]
    assert sweet_spots[-1] == "June"


def test_compare_two_parks():
    page = start_page()
    compare = page.multiselect(key="compare")
    compare.select("Olympic National Park")
    compare.select("Mount Rainier National Park").run()
    comparison = page.table[0].value
    parks = ["Olympic National Park", "Mount Rainier National Park"]
    assert list(comparison.columns) == parks
    assert comparison.loc["Entrance fee", "Olympic National Park"] == "$15"
    sweet_spot = comparison.loc["Sweet spot", "Mount Rainier National Park"]
    assert sweet_spot == "June, 46% fewer people than July"


def test_compare_says_unknown_for_missing_values():
    page = start_page()
    compare = page.multiselect(key="compare")
    compare.select("Olympic National Park")
    compare.select("African American Civil War Memorial").run()
    comparison = page.table[0].value
    assert comparison.loc["Type", "African American Civil War Memorial"] == "unknown"
    assert comparison.loc["Busiest months", "African American Civil War Memorial"] == "not counted"
