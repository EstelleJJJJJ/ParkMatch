# Component specification

We kept the design small. Two components are built (the data manager and the matcher), two
are planned (the map and the web page), and there's one helper script for refreshing the
data.

## Software components

### 1. Data manager (`src/parkmatch/data.py`)

- **What it does:** Loads the two CSV files that ship with the package and joins them into
  one table with one row per park.
- **Inputs:** `build_park_table(year)` takes the year of visits to add (`int`, default 2025).
  `load_parks()` and `load_visits()` take nothing.
- **Outputs:** pandas DataFrames. `build_park_table()` returns 475 rows: the park columns
  plus `visits` (a float, NaN when a park has no visitor statistics).
- **Uses:** no other component.
- **Side effects:** none. It only reads files.

### 2. Matcher (`src/parkmatch/matcher.py`)

- **What it does:** Filters, scores, compares and looks up parks in the table from the data
  manager.
- **Inputs and outputs:**

| Function | Inputs | Output |
|---|---|---|
| `find_parks` | the table; `states`, `activities`, `amenities` (lists of strings); `max_fee` (float); `needs_campground` (bool) | DataFrame of matching parks with `match_score` (0 to 1) and `match_reasons` (str), best first |
| `explain_match` | one row of the table and the same choices | one sentence (str) |
| `compare_parks` | the table and a list of park codes | DataFrame with one column per park |
| `search_parks` | the table and some text | DataFrame of parks whose name contains the text |
| `park_summary` | the table and one park code | dict with name, designation, states, description, url, image_url, activities, fee, campgrounds, visits |

- **How the score works:** states, fee and campground are filters, so a park passes or not.
  A park with an unknown fee doesn't pass a fee filter. Activities and facilities are
  scored: `match_score` is the share of the requested ones the park has, so a park with 2 of
  3 gets 0.67. Parks with a score of 0 are left out, and ties are sorted by visits.
- **Uses:** the data manager's table, which is passed in as an argument.
- **Side effects:** none.

### 3. Map (`src/parkmatch/park_map.py`)

- **What it does:** `make_park_map` shows a set of parks as dots on an interactive map, with
  a popup for each, and `map_table` returns the same parks as a plain table for people who
  can't use the map. Parks without a location are left off the map but stay in the table.
- **Inputs:** a DataFrame from `find_parks` or the data manager, with `full_name`, `states`,
  `url`, `latitude` and `longitude`.
- **Outputs:** a folium map and a DataFrame. We compared folium, Plotly and pydeck for our
  technology review and picked folium, because a click on a park shows its name and link.
- **Uses:** the matcher's results.
- **Side effects:** none.

### 4. Web page (`app.py`)

- **What it does:** A Streamlit page where people pick filters from lists in the sidebar and
  see the parks that fit with a reason for each, the same parks on the map and in a table, a
  summary of one park, and a comparison of two or three parks. Clicking a dot on the map
  picks that park for the summary.
- **Inputs:** the user's choices from the page.
- **Outputs:** tables, a map and park summaries on the page.
- **Uses:** the data manager once when it starts, and the matcher and map for every search.
- **Side effects:** none. Nothing is saved.

### Helper: data build script (`scripts/build_data.py`)

Only used when we refresh the data. It reads the raw downloads in `data/raw/`, puts the API
files together into `parks.csv`, adds up the monthly visits into `visits.csv`, and writes
both into `src/parkmatch/data/`. The download steps are in `src/parkmatch/data/README.md`.

## Interactions to accomplish a use case

UC1, finding parks that match what someone likes:

1. The web page (`app.py`) calls `build_park_table()`.
2. The data manager reads `parks.csv` and `visits.csv`, joins them on `park_code`, and returns the table.
3. The user's choices go to `find_parks(table, states=..., activities=..., amenities=..., max_fee=..., needs_campground=...)`.
4. The matcher filters the table, scores each park, calls `explain_match` for each one, and sorts the result.
5. The web page shows the result. When the user picks a park, it calls `park_summary` (UC2). When they pick a few, it calls `compare_parks` (UC3). The map shows the same result (UC4).

UC3, comparing parks side by side:

1. The web page calls `build_park_table()`.
2. The data manager reads `parks.csv` and `visits.csv`, joins them on `park_code`, and returns the table.
3. The user selects two or three parks, and their park codes go to `compare_parks(table, park_codes)`.
4. The matcher looks up the selected parks and returns a comparison DataFrame showing park type, states, entrance fee, campgrounds, visits, and official link, with one column per park.
5. The web page displays the comparison with the same fields in the same order for every park. If a park code does not exist, the matcher should identify it, and the web page should let the user correct the selection.

## Preliminary plan

| Priority | Task | When |
|---|---|---|
| 1 | Use cases from the user stories | done |
| 2 | Functional and component specifications | done |
| 3 | Data files, data manager and matcher, with tests | done |
| 4 | Continuous integration (ruff and pytest on GitHub Actions) | done |
| 5 | Technology review: compare map libraries | done (December 1) |
| 6 | Map component and its tests | done |
| 7 | Web page | done |
| 8 | Clean up the docs and the README | by December 8 |
| 9 | Final presentation | December 16 |
