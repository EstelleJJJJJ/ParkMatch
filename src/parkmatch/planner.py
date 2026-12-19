"""Plan a trip: match parks to the scenery, activities, season and needs someone picks.

This is what the web page's three-question finder uses. Every choice becomes a
check that a park passes or fails, such as "Mountains" or "Fewer crowds", and
the match score is the share of checks it passes. Scenery uses the NPS topics
for each park, plus words in its name and description for parks whose topics
miss it. Activities use groups of NPS activity names, and the season checks use
the monthly visits from load_monthly_visits().
"""

import re
from statistics import median

import pandas as pd

from parkmatch.data import split_list
from parkmatch.seasons import in_season, season_months

# NPS topics behind each scenery choice: (label, topics)
SCENERY = {
    "mountains": ("Mountains", ["Mountains", "Volcanoes", "Glaciers", "Tundra"]),
    "coast": ("Coast and islands", ["Oceans", "Coasts, Islands and Atolls"]),
    "desert": ("Deserts and canyons", ["Canyons and Canyonlands", "Arches", "Petrified Wood"]),
    "forest": ("Forests and lakes", ["Forests and Woodlands", "Coniferous Forests",
                                     "Deciduous Forests", "Lakes", "Waterfalls",
                                     "River and Riparian"]),
}
# Some parks have few or no NPS topics (Great Smoky Mountains has none), so whole words
# in the name count too, such as "Mountains" or "Canyon".
NAME_WORDS = {
    "mountains": ["Mountain", "Volcano", "Glacier"],
    "coast": ["Seashore", "Island", "Isle", "Coast", "Beach"],
    "desert": ["Canyon", "Desert", "Cactus"],
    "forest": ["Forest", "Woods", "Lake"],
}
# Words in the description that count too.
DESCRIPTION_WORDS = {
    "mountains": ["volcano", "volcanic"],
    "coast": [],
    "desert": ["desert", "canyon", "cactus", "cacti"],
    "forest": ["forest"],
}
# The dry Southwest, from the Sierra Nevada east to the 100th meridian. Dunes and desert
# words count as desert only here: Indiana Dunes and the dunes on the Pacific coast are
# not deserts, and neither is the Desert Storm memorial in Washington, DC.
DRY_SOUTHWEST = {"latitude": (25, 42), "longitude": (-119, -100)}

# NPS activity names behind each activity choice: (label, names)
ACTIVITY_GROUPS = {
    "hiking": ("Hiking", ["Hiking", "Front-Country Hiking", "Backcountry Hiking"]),
    "camping": ("Camping", ["Camping", "Backcountry Camping", "Car or Front Country Camping",
                            "Group Camping", "RV Camping"]),
    "wildlife": ("Wildlife", ["Wildlife Watching", "Birdwatching"]),
    "stars": ("Stargazing", ["Stargazing", "Astronomy"]),
    "water": ("On the water", ["Paddling", "Kayaking", "Canoeing", "Boating", "Swimming", "Fishing",
                               "Boat Tour", "Snorkeling", "Whitewater Rafting", "Sailing",
                               "Stand Up Paddleboarding"]),
    "history": ("History", ["Living History", "Museum Exhibits", "Cultural Demonstrations",
                            "Historic Weapons Demonstration"]),
}

NEEDS = {"quiet": "Fewer crowds", "free": "Free entry", "accessible": "Accessible",
         "kids": "Junior Ranger program"}

# Designations of nature sites, which go first when someone picks scenery.
NATURE_WORDS = ["Park", "Monument", "Preserve", "Recreation Area", "Seashore", "Lakeshore",
                "River", "Parkway", "Scenic Trail", "Reserve"]
HISTORY_WORDS = ["Histor", "Memorial", "Battlefield", "Military"]


def _check_choice(value, options: dict, what: str) -> None:
    """Validate a choice before evaluating any parks.

    Args:
        value (str): Key selected by the traveler.
        options (dict): Available choices keyed by their internal names.
        what (str): Category used in the error message, such as "activity".

    Returns:
        None: A valid choice needs no further action.

    Raises:
        ValueError: If the key is missing from the available choices.
    """
    if value not in options:
        names = ", ".join(options)
        raise ValueError(f"Unknown {what}: {value}. Use one of: {names}.")


def is_nature_site(designation) -> bool:
    """Identify nature sites to break score ties when a traveler selects scenery.

    Args:
        designation (str | float | None): NPS site type, such as "National Park",
            or a missing value such as NaN or None.

    Returns:
        bool: True if the designation contains a nature keyword and no history keyword.
    """
    if not isinstance(designation, str):
        return False
    if any(word in designation for word in HISTORY_WORDS):
        return False
    return any(word in designation for word in NATURE_WORDS)


def _in_dry_southwest(park) -> bool:
    """Check the location used for desert keyword matches.

    Args:
        park (pd.Series): One park row with latitude and longitude in degrees.

    Returns:
        bool: True inside the DRY_SOUTHWEST bounds, including their edges.
    """
    south, north = DRY_SOUTHWEST["latitude"]
    west, east = DRY_SOUTHWEST["longitude"]
    return south <= park["latitude"] <= north and west <= park["longitude"] <= east


def has_scenery(park, scenery: str) -> bool:
    """Say whether a park has a kind of scenery, such as "mountains".

    The NPS topics decide first. When they miss it, words in the park's name or
    description count, as in NAME_WORDS and DESCRIPTION_WORDS. For deserts, those
    words and dunes only count in the dry Southwest.

    Args:
        park: One row of the park table.
        scenery: "mountains", "coast", "desert" or "forest".

    Returns:
        True if the park has that scenery.

    Raises:
        ValueError: If the scenery is unknown.
    """
    _check_choice(scenery, SCENERY, "scenery")
    topics = split_list(park["topics"])
    if any(topic in topics for topic in SCENERY[scenery][1]):
        return True
    name = str(park["full_name"])
    if scenery == "forest" and "Petrified" in name:
        return False  # Petrified Forest is a desert
    # whole words only, with or without a plural ending: "Lakes" counts, "Woodson" doesn't
    found = any(re.search(rf"\b{word}(s|es)?\b", name) for word in NAME_WORDS[scenery])
    description = str(park["description"]).lower()
    found = found or any(word in description for word in DESCRIPTION_WORDS[scenery])
    if scenery == "desert":
        return _in_dry_southwest(park) and (found or "Dunes" in topics)
    return found


def _calendars(monthly: pd.DataFrame) -> dict[str, list[int]]:
    """Group monthly visit counts by park in calendar order.

    Args:
        monthly (pd.DataFrame): Rows from load_monthly_visits() with park_code,
            month (1 to 12) and visits.

    Returns:
        dict[str, list[int]]: Average visits from January to December for each
            park code with data.
    """
    calendars = {}
    for code, rows in monthly.groupby("park_code"):
        calendars[code] = [int(visits) for visits in rows.sort_values("month")["visits"]]
    return calendars


def plan_trip(table, monthly, scenery=None, activities=None, season=None, needs=None,
              states=None, limit=None) -> pd.DataFrame:
    """Match parks to what someone wants from a trip, best matches first.

    Args:
        table: The park table from build_park_table().
        monthly: The table from load_monthly_visits().
        scenery: "mountains", "coast", "desert" or "forest".
        activities: Activity choices, for example ["hiking", "stars"].
        season: "spring", "summer", "fall" or "winter".
        needs: Any of "quiet" (fewer crowds than most parks in that season), "free",
            "accessible" and "kids".
        states: Two-letter state codes to stay in, for example ["UT"].
        limit: Keep only this many parks.

    Returns:
        The matching parks with three extra columns: match_score (the share of
        checks passed), checks (a list of (label, passed) pairs) and
        yearly_visits. Parks that pass none of the checks are left out. Ties go
        to nature sites when scenery was picked, then to the most visited parks.

    Raises:
        ValueError: If a scenery, activity, season or need is unknown.
    """
    activities = activities or []
    needs = needs or []
    if scenery is not None:
        _check_choice(scenery, SCENERY, "scenery")
    for activity in activities:
        _check_choice(activity, ACTIVITY_GROUPS, "activity")
    for need in needs:
        _check_choice(need, NEEDS, "need")
    months = season_months(season) if season else None

    calendars = _calendars(monthly)
    season_visits = {}
    if months:
        for code, calendar in calendars.items():
            season_visits[code] = sum(calendar[month - 1] for month in months) / len(months)
    crowd_line = median(season_visits.values()) if season_visits else None

    # Like find_parks, state codes ignore spaces and letter case: " ut " finds "UT".
    wanted_states = {state.strip().upper() for state in states or []}
    rows = []
    for _, park in table.iterrows():
        park_states = {state.strip().upper() for state in split_list(park["states"], ",")}
        if wanted_states and not park_states & wanted_states:
            continue
        park_activities = split_list(park["activities"])
        calendar = calendars.get(park["park_code"])
        checks = []

        if scenery:
            checks.append((SCENERY[scenery][0], has_scenery(park, scenery)))
        for activity in activities:
            label, names = ACTIVITY_GROUPS[activity]
            passed = any(name in park_activities for name in names)
            if activity == "camping" and park["campgrounds"] > 0:
                passed = True
            checks.append((label, passed))
        if months and calendar:
            checks.append((f"In season in {season.lower()}", in_season(calendar, months)))
        for need in needs:
            # "quiet" needs a season and visit counts; without them it can't be checked
            if need == "quiet" and months and calendar:
                checks.append((NEEDS[need], season_visits[park["park_code"]] <= crowd_line))
            elif need == "free":
                checks.append((NEEDS[need], park["entrance_fee"] == 0))
            elif need == "accessible":
                amenities = split_list(park["amenities"])
                checks.append((NEEDS[need], any("ccessib" in amenity for amenity in amenities)))
            elif need == "kids":
                checks.append((NEEDS[need], "Junior Ranger Program" in park_activities))

        passed_count = sum(passed for _, passed in checks)
        if checks and passed_count == 0:
            continue
        if not checks and (scenery or activities or season or needs):
            continue  # nothing we could check, for example a season but no visit counts
        row = park.to_dict()
        row["match_score"] = passed_count / len(checks) if checks else 1.0
        row["checks"] = checks
        row["yearly_visits"] = sum(calendar) if calendar else float("nan")
        row["nature_first"] = bool(scenery) and is_nature_site(park["designation"])
        rows.append(row)

    result = pd.DataFrame(rows)
    if result.empty:
        return result
    result = result.sort_values(["match_score", "nature_first", "yearly_visits"],
                                ascending=False, na_position="last")
    result = result.drop(columns="nature_first").reset_index(drop=True)
    return result.head(limit) if limit else result
