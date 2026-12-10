import folium
import pandas as pd
from parkmatch import park_map

def test_map_smoke():
    """
    Check that a normal park can create a map.
    author: EstelleJJJJJ
    reviewer: ari11a
    category: smoke test
    """
    # basic info of the parks
    table = pd.DataFrame(
        {   "full_name": ["Olympic National Park"],
            "states": ["WA"],
            "url": ["https://example.org/olympic"],
            "latitude": [47.8],
            "longitude": [-123.6],
        })
    # use the function to read the info in the table and create a map
    result = park_map.make_park_map(table)
    # check whether the map is a folium map or not
    assert isinstance(result, folium.Map)


def test_map_one_shot():
    """
    Check that one specific park appears on the map.
    author: EstelleJJJJJ
    reviewer: ari11a
    category: one-shot test
    """
    table = pd.DataFrame(
        {   "full_name": ["Olympic National Park"],
            "states": ["WA"],
            "url": ["https://example.org/olympic"],
            "latitude": [47.8],
            "longitude": [-123.6],
        })
    # create the map based on the table
    map_result = park_map.make_park_map(table)
    # text info of the map
    map_text = map_result.get_root().render()
    # check that the park name is included in the map
    assert "Olympic National Park" in map_text



def test_map_edge():
    """
    Check that a park without coordinates is not shown on the map;
    added a park with valid coordinates to the edge test for reference.
    author: EstelleJJJJJ
    reviewer: ari11a
    category: edge test
    """
    table = pd.DataFrame(
    {       "full_name": [
            "Unknown Location Park",
            "Olympic National Park",
        ],
        "states": ["WA", "WA"],
        "url": [
            "https://example.org/unknown",
            "https://example.org/olympic",
        ],
        "latitude": [float("nan"), 47.8],
        "longitude": [float("nan"), -123.6],
    })
    # create the map based on the table
    map_result = park_map.make_park_map(table)
    # text info of the map
    map_text = map_result.get_root().render()
    # create the table shown to the user
    table_result = park_map.map_table(table)
    # the park without coordinates should not be on the map
    assert "Unknown Location Park" not in map_text
    # the park with valid coordinates should be on the map
    assert "Olympic National Park" in map_text
    # both should still be in the table
    assert set(table_result["Park"]) == {
        "Unknown Location Park",
        "Olympic National Park",
    }

def test_map_pattern():
    """
    Check that the table contains the same parks as the input.
    author: EstelleJJJJJ
    reviewer: ari11a
    category: pattern test
    """
    # choose multiple parks to test the general rule
    # we expect the table and the map contains the same parks
    parks = pd.DataFrame(
        {   "full_name": ["Alpha Park", "Bravo Park"],
            "states": ["WA", "OR"],
            "url": [
                "https://example.org/alpha",
                "https://example.org/bravo",
            ],
            "latitude": [47.0, 45.0],
            "longitude": [-120.0, -122.0],
        })
    # convert parks to table
    shown_parks = park_map.map_table(parks)
    # expecte table contains the park names
    expected_names = {"Alpha Park", "Bravo Park"}
    # actual names in the table without any order
    actual_names = set(shown_parks["Park"])
    # Check that the table contains the same parks as the input.
    assert actual_names == expected_names
    # check that the output has the same number of rows as the input
    assert len(shown_parks) == len(parks)
