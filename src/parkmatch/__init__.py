"""ParkMatch: find U.S. National Park System sites that fit what you like.

Example::

    import parkmatch

    table = parkmatch.build_park_table()
    parkmatch.find_parks(table, states=["WA"], activities=["Hiking", "Camping"], max_fee=35)

    monthly = parkmatch.load_monthly_visits()
    parkmatch.plan_trip(table, monthly, scenery="desert", activities=["stars"], season="spring")
    parkmatch.sweet_spot(parkmatch.crowd_calendar(monthly, "mora"))
"""

from parkmatch.data import (
    all_values,
    build_park_table,
    load_monthly_visits,
    load_parks,
    load_visits,
    split_list,
)
from parkmatch.matcher import (
    compare_parks,
    explain_match,
    find_parks,
    park_summary,
    search_parks,
)
from parkmatch.park_map import make_park_map, map_table
from parkmatch.planner import plan_trip
from parkmatch.seasons import (
    busiest_months,
    crowd_calendar,
    in_season,
    quietest_months,
    season_months,
    sweet_spot,
)

__version__ = "0.1.0"

__all__ = [
    "all_values",
    "build_park_table",
    "busiest_months",
    "compare_parks",
    "crowd_calendar",
    "explain_match",
    "find_parks",
    "in_season",
    "load_monthly_visits",
    "load_parks",
    "load_visits",
    "make_park_map",
    "map_table",
    "park_summary",
    "plan_trip",
    "quietest_months",
    "search_parks",
    "season_months",
    "split_list",
    "sweet_spot",
]
