"""ParkMatch: find U.S. National Park System sites that fit what you like.

Example::

    import parkmatch

    table = parkmatch.build_park_table()
    parkmatch.find_parks(table, states=["WA"], activities=["Hiking", "Camping"], max_fee=35)
"""

from parkmatch.data import all_values, build_park_table, load_parks, load_visits, split_list
from parkmatch.matcher import (
    compare_parks,
    explain_match,
    find_parks,
    park_summary,
    search_parks,
)
from parkmatch.park_map import make_park_map, map_table

__version__ = "0.1.0"

__all__ = [
    "all_values",
    "build_park_table",
    "compare_parks",
    "explain_match",
    "find_parks",
    "load_parks",
    "load_visits",
    "make_park_map",
    "map_table",
    "park_summary",
    "search_parks",
    "split_list",
]
