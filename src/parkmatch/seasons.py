"""When to go: turn a park's monthly visits into answers a traveler can use.

A park's crowd calendar is twelve numbers, the average recreation visits for
January to December (from load_monthly_visits()). These functions answer:
which months are busiest, which are quietest, whether a season is "in season"
for the park, and which month is the sweet spot, still in the busy season but
with fewer people. Months are numbered 1 (January) to 12 (December).
"""

import pandas as pd

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

SEASONS = {
    "spring": [3, 4, 5],
    "summer": [6, 7, 8],
    "fall": [9, 10, 11],
    "winter": [12, 1, 2],
}


def crowd_calendar(monthly: pd.DataFrame, code: str) -> list[int] | None:
    """Get one park's average visits for January to December.

    Args:
        monthly: The table from load_monthly_visits().
        code: A park code, for example "mora".

    Returns:
        Twelve numbers, January first, or None when the NPS doesn't count
        visits for that park.
    """
    rows = monthly[monthly["park_code"] == code].sort_values("month")
    if rows.empty:
        return None
    return [int(visits) for visits in rows["visits"]]


def _check_calendar(months: list[int]) -> None:
    """Make sure a crowd calendar has twelve months and some visits."""
    if len(months) != 12:
        raise ValueError(f"months needs 12 values, one per month, but got {len(months)}.")
    if sum(months) == 0:
        raise ValueError("months has no visits, so there's no busy season to compare with.")


def busiest_months(months: list[int], n: int = 3) -> list[int]:
    """List the n months with the most visits, busiest first.

    Args:
        months: A crowd calendar (12 numbers, January first).
        n: How many months to list.

    Returns:
        Month numbers, for example [7, 8, 9] for July, August and September.

    Raises:
        ValueError: If months doesn't have 12 values or has no visits.
    """
    _check_calendar(months)
    order = sorted(range(12), key=lambda i: months[i], reverse=True)
    return [i + 1 for i in order[:n]]


def quietest_months(months: list[int], n: int = 3) -> list[int]:
    """List the n months with the fewest visits, quietest first.

    Args:
        months: A crowd calendar (12 numbers, January first).
        n: How many months to list.

    Returns:
        Month numbers, for example [2, 12, 1].

    Raises:
        ValueError: If months doesn't have 12 values or has no visits.
    """
    _check_calendar(months)
    order = sorted(range(12), key=lambda i: months[i])
    return [i + 1 for i in order[:n]]


def sweet_spot(months: list[int]) -> dict:
    """Find the month with the fewest people that is still in the busy season.

    "In the busy season" means at least half of the busiest month's visits. The
    two busiest months are left out, since the point is to avoid the peak. If no
    other month is that busy, the third busiest month is the answer.

    Args:
        months: A crowd calendar (12 numbers, January first).

    Returns:
        A dictionary with month (the sweet spot), peak (the busiest month) and
        fewer_percent (how many percent fewer visits than the peak).

    Raises:
        ValueError: If months doesn't have 12 values or has no visits.
    """
    order = busiest_months(months, 12)
    peak = order[0]
    peak_visits = months[peak - 1]
    candidates = []
    for month in order[2:]:
        if months[month - 1] >= 0.5 * peak_visits:
            candidates.append(month)
    month = candidates[-1] if candidates else order[2]  # the least busy candidate
    fewer = round((1 - months[month - 1] / peak_visits) * 100)
    return {"month": month, "peak": peak, "fewer_percent": fewer}


def season_months(name: str) -> list[int]:
    """Look up the months of a season.

    Args:
        name: "spring", "summer", "fall" or "winter".

    Returns:
        The month numbers, for example [6, 7, 8] for summer.

    Raises:
        ValueError: If the season name is unknown.
    """
    key = name.lower()
    if key not in SEASONS:
        raise ValueError(f"Unknown season: {name}. Use spring, summer, fall or winter.")
    return SEASONS[key]


def in_season(months: list[int], chosen: list[int]) -> bool:
    """Say whether the chosen months are a popular time to visit the park.

    They are when their average visits are at least 90% of the park's average
    month. Busy months usually mean the roads are open and the weather is good.

    Args:
        months: A crowd calendar (12 numbers, January first).
        chosen: Month numbers, for example season_months("summer").

    Returns:
        True if the chosen months are in season.

    Raises:
        ValueError: If months is not a valid calendar, chosen is empty, or a
            month number is outside 1 to 12.
    """
    _check_calendar(months)
    if not chosen:
        raise ValueError("chosen needs at least one month.")
    bad = [month for month in chosen if month not in range(1, 13)]
    if bad:
        raise ValueError(f"Month numbers go from 1 to 12, but got {bad}.")
    chosen_average = sum(months[month - 1] for month in chosen) / len(chosen)
    return chosen_average >= 0.9 * (sum(months) / 12)
