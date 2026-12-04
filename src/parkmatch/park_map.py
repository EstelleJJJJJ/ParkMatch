"""Show parks on an interactive map, and the same parks as a plain table.

The map is made with folium, the library we picked in our technology review. Each park is
a dot, and clicking a dot shows the park's name and a link to its NPS page. People who
can't use the map can read the same parks in the table from map_table().
"""

from html import escape

import folium
import pandas as pd

US_CENTER = [39.8, -98.6]  # roughly the middle of the lower 48 states


def make_park_map(table: pd.DataFrame) -> folium.Map:
    """Put one dot on the map for each park that has a location.

    Args:
        table: Parks from build_park_table() or find_parks(). It needs the columns
            full_name, url, latitude and longitude.

    Returns:
        A folium map. Parks without a latitude or longitude are left off the map, but
        map_table() still lists them.
    """
    park_map = folium.Map(location=US_CENTER, zoom_start=4)
    for _, park in table.iterrows():
        if pd.isna(park["latitude"]) or pd.isna(park["longitude"]):
            continue
        # escape() keeps names like "Rock & River Park" from breaking the popup's HTML.
        name = escape(park["full_name"])
        link = escape(park["url"])
        popup = f'<b>{name}</b><br><a href="{link}" target="_blank">NPS page</a>'
        folium.CircleMarker(
            location=[park["latitude"], park["longitude"]],
            radius=5,
            color="green",
            fill=True,
            popup=folium.Popup(popup, max_width=250),
            tooltip=park["full_name"],
        ).add_to(park_map)
    return park_map


def map_table(table: pd.DataFrame) -> pd.DataFrame:
    """List the same parks as the map in a plain table.

    Args:
        table: Parks from build_park_table() or find_parks().

    Returns:
        A table with the columns Park, States and NPS page, with one row for every park,
        including parks that are not on the map.
    """
    rows = table[["full_name", "states", "url"]]
    rows = rows.rename(
        columns={"full_name": "Park", "states": "States", "url": "NPS page"}
    )
    return rows.reset_index(drop=True)
