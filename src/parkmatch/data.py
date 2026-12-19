"""Load the park data that ships with the package and join the two sources.

parks.csv comes from the NPS API (one row per park) and visits.csv comes from
the NPS Visitor Use Statistics (one row per park and year). build_park_table()
joins them on park_code. monthly_visits.csv, from the same statistics, holds the
average visits for each park and month, for "when to go". Lists such as
activities are saved as text joined with "|", and split_list() turns them back
into Python lists.
"""

from importlib.resources import files

import pandas as pd

DATA_DIR = files("parkmatch") / "data"


def _read_csv(name: str) -> pd.DataFrame:
    """Read a UTF-8 CSV file from the package's data folder.

    Args:
        name (str): File name relative to the data folder, such as "parks.csv".

    Returns:
        pd.DataFrame: The rows and columns read from the file.

    Raises:
        FileNotFoundError: If the requested file is missing.
    """
    with DATA_DIR.joinpath(name).open("r", encoding="utf-8") as file:
        return pd.read_csv(file)


def load_parks() -> pd.DataFrame:
    """Load the park table, one row per park.

    Returns:
        DataFrame with park_code, full_name, designation, states, latitude,
        longitude, url, description, image_url, activities, topics, amenities,
        campgrounds and entrance_fee. entrance_fee is 0 for fee-free parks and
        NaN when we don't know the fee.

    Raises:
        FileNotFoundError: If parks.csv is missing.
    """
    return _read_csv("parks.csv")


def load_visits() -> pd.DataFrame:
    """Load annual recreation visits from the bundled visits.csv file.

    Returns:
        pd.DataFrame: One row per reported park and year from 2016 through
            2025. Each row contains park_code, year and visits, the total
            number of recreation visits to that park in that year.

    Raises:
        FileNotFoundError: If visits.csv is missing.
    """
    return _read_csv("visits.csv")


def load_monthly_visits() -> pd.DataFrame:
    """Load average monthly recreation visits from monthly_visits.csv.

    Returns:
        pd.DataFrame: One row per reported park and calendar month. The columns
            are park_code, month (1 for January through 12 for December) and
            visits (the average for that month over 2022 through 2025).
            Parks without monthly visitor statistics are omitted.

    Raises:
        FileNotFoundError: If monthly_visits.csv is missing.
    """
    return _read_csv("monthly_visits.csv")


def build_park_table(year: int = 2025) -> pd.DataFrame:
    """Join the park table with one year of visits.

    Args:
        year(int): The year of visits to add.

    Returns:
        The park table with an extra visits column. Parks that the visitor
        statistics don't cover get NaN, not 0.

    Raises:
        FileNotFoundError: If parks.csv or visits.csv is missing.
    """
    parks = load_parks()
    visits = load_visits()
    one_year = visits.loc[visits["year"] == year, ["park_code", "visits"]]
    return parks.merge(one_year, on="park_code", how="left")


def split_list(value, sep: str = "|") -> list[str]:
    """Split a single table cell into a list of strings.

    Args:
        value (str | float | None): A cell such as "Hiking|Camping", a number,
            or a missing value such as NaN or None.
        sep (str): Delimiter between items. Defaults to "|" for activities
            and amenities. Use "," for state codes.

    Returns:
        list[str]: Items in their original order, or an empty list if the
            cell is missing or contains an empty string.

    Raises:
        ValueError: If sep is an empty string and the cell has a value to split.
    """
    if pd.isna(value) or value == "":
        return []
    return str(value).split(sep)


def all_values(table: pd.DataFrame, column: str, sep: str = "|") -> list[str]:
    """List every value used in a column, for example every activity, for the web page's lists.

    Args:
        table: The park table.
        column: A column that holds joined lists, such as "activities" or "states".
        sep: The separator used in that column, "|" for lists and "," for states.

    Returns:
        Each value once, in alphabetical order.

    Raises:
        KeyError: If the requested column is missing from the table.
        ValueError: If sep is an empty string and a cell has a value to split.
    """
    values = set()
    for cell in table[column]:
        values.update(split_list(cell, sep))
    return sorted(values)
