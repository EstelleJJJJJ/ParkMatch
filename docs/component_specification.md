# Component specification

We kept the design small: six components (the data manager, the matcher, the map, the web
page, the seasons component and the trip planner) and one helper script for refreshing the data.

## Software components

### 1. Data manager (`src/parkmatch/data.py`)

- **What it does:** Loads the CSV files that ship with the package and joins parks and yearly
  visits into one table with one row per park. `load_monthly_visits()` loads the average
  visits for each park and month.
- **Inputs:** `build_park_table(year)` takes the year of visits to add (`int`, default 2025).
  `load_parks()`, `load_visits()` and `load_monthly_visits()` take nothing.
- **Outputs:** pandas DataFrames. `build_park_table()` returns 475 rows: the park columns
  plus `visits` (a float, NaN when a park has no visitor statistics). `load_monthly_visits()`
  returns 4,716 rows: `park_code`, `month` (1 to 12) and `visits`, for 393 parks.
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

- **What it does:** A Streamlit page with three tabs. "Plan a trip" asks three questions and
  shows the matches as photo cards with their checks and a small chart of crowds by month;
  Details opens a park up close with its sweet spot. "Search all parks" has the filters, the
  parks that fit with a reason for each, the same parks on the map and in a table, and one
  park up close; clicking a row or a dot on the map picks that park. "Compare" lines up two or
  three parks and marks the best value in a row green.
- **Inputs:** the user's choices from the page.
- **Outputs:** photo cards, tables, charts, a map and park summaries on the page.
- **Uses:** the data manager once when it starts, the trip planner and seasons component for
  the first tab, and the matcher and map for every search.
- **Side effects:** none. Nothing is saved.

### 5. Seasons (`src/parkmatch/seasons.py`)

- **What it does:** turns a park's twelve monthly visit numbers into answers for "when to go":
  `crowd_calendar` gets them for one park, `busiest_months` and `quietest_months` list months
  in order, `sweet_spot` names the least busy month that is still in the busy season, and
  `in_season` says whether chosen months are a popular time to visit (at least 90% of the
  park's average month). `season_months` turns "summer" into `[6, 7, 8]`.
- **Inputs:** the monthly table from `load_monthly_visits()` and a park code, or a list of 12
  numbers; month numbers 1 to 12.
- **Outputs:** lists of month numbers, a dict for the sweet spot, or True/False. Each function
  raises `ValueError` with a clear message for a calendar without 12 months or visits, an
  unknown season, or a month outside 1 to 12.
- **Uses:** the data manager's monthly table.
- **Side effects:** none.

### 6. Trip planner (`src/parkmatch/planner.py`)

- **What it does:** `plan_trip` matches parks to scenery, activities, a season and needs. Each
  choice is a check a park passes or fails; the score is the share passed. `has_scenery` does
  the scenery check from the NPS topics, and also from whole words in the park's name and
  description, because some parks have few or no topics (Great Smoky Mountains has none).
  Dunes and desert words only count in the dry Southwest, so coastal dunes are not deserts.
- **Inputs:** the park table, the monthly table, `scenery` (str), `activities`, `needs` and
  `states` (lists of str), `season` (str) and `limit` (int).
- **Outputs:** a DataFrame of parks with `match_score`, `checks` (a list of (label, passed)
  pairs) and `yearly_visits`, best first. Unknown choices raise `ValueError`.
- **Uses:** the data manager and the seasons component.
- **Side effects:** none.

### Helper: data build script (`scripts/build_data.py`)

Only used when we refresh the data. It reads the raw downloads in `data/raw/`, puts the API
files together into `parks.csv`, adds up the monthly visits into `visits.csv`, averages each
month over 2022 to 2025 into `monthly_visits.csv`, and writes all three into
`src/parkmatch/data/`. The download steps are in `src/parkmatch/data/README.md`.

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

UC6, finding parks in three questions:

1. The web page loads the park table and `load_monthly_visits()` once.
2. The user's answers go to `plan_trip(table, monthly, scenery=..., activities=..., season=..., needs=...)`.
3. The planner gets each park's crowd calendar, uses `season_months` and `in_season` from the seasons component for the season check, and compares the season's visits with the median for "fewer crowds".
4. The planner scores and sorts the parks and returns them with the checks each one passed.
5. The web page shows the matches; when the user opens a park it shows `sweet_spot` and the busiest and quietest months (UC5).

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
| 8 | Clean up the docs and the README | done |
| 9 | Final presentation | done (December 16) |
| 10 | When to go: monthly visits, crowd calendar and sweet spot, with tests | done |
| 11 | Three-question finder (scenery, season, needs), with tests | done |
| 12 | Web page in three tabs: trip finder, search and map, compare | done (December 17) |
