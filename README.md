# ParkMatch

ParkMatch helps people pick which U.S. National Park System sites to visit. You choose what
matters to you (states, activities, facilities, a highest entrance fee, whether you need a
campground) and it lists the parks that fit, with a short reason for each one. You can also
look up one park, compare a few side by side, and see when each park is busy or quiet: the
average visits for every month, the busiest and quietest months, and a "sweet spot" month that
is still in season but has fewer people. A three-question finder matches parks to the scenery
you want, what you'd like to do, a season, and needs such as fewer crowds or free entry.

This is our group project for CSE 583, Software Development for Data Scientists (University of
Washington, Autumn 2026).

## Who it is for

People planning a trip who don't know the park system well, such as first-time visitors,
families, campers and people who need accessible facilities. They use websites and map apps,
not Python, so they use the web page at https://parkmatch.streamlit.app. People who know Python
can also use the package directly.

## Data

We join two public sources from the National Park Service on the park code:

- The [NPS API](https://www.nps.gov/subjects/developer/api-documentation.htm): park details,
  activities, facilities, campgrounds and fees, one row per park.
- The NPS Visitor Use Statistics ([doi:10.57830/2317666](https://doi.org/10.57830/2317666)):
  recreation visits per park and month, which we add up by year.

A copy of both, downloaded on 2026-11-05, ships with the package, so you don't need an API key.
[src/parkmatch/data/README.md](src/parkmatch/data/README.md) explains how to refresh it.

## Install

Python 3.11 or newer. With conda:

```
git clone https://github.com/EstelleJJJJJ/ParkMatch.git
cd ParkMatch
conda env create -f conda.yaml
conda activate parkmatch
pip install -e ".[dev]"
pytest
```

Without conda, skip the two `conda` lines.

## Example

```python
import parkmatch

table = parkmatch.build_park_table()
hits = parkmatch.find_parks(table, states=["WA"], activities=["Hiking", "Camping"], max_fee=35)
print(hits[["full_name", "match_score", "match_reasons"]].head(3).to_string(index=False))
```

```
                   full_name  match_score                             match_reasons
       Olympic National Park          1.0 Has Hiking and Camping; entrance fee $15.
 Mount Rainier National Park          1.0 Has Hiking and Camping; entrance fee $15.
North Cascades National Park          1.0    Has Hiking and Camping; free entrance.
```

Plan a trip by scenery, activities and season, and find the best time to go:

```python
monthly = parkmatch.load_monthly_visits()
trip = parkmatch.plan_trip(table, monthly, scenery="desert", activities=["hiking", "stars"],
                           season="spring", limit=3)
print(trip[["full_name", "match_score"]].to_string(index=False))
print(parkmatch.sweet_spot(parkmatch.crowd_calendar(monthly, "mora")))
```

```
                           full_name  match_score
                  Zion National Park          1.0
          Grand Canyon National Park          1.0
Glen Canyon National Recreation Area          1.0
{'month': 6, 'peak': 7, 'fewer_percent': 46}
```

Mount Rainier is busiest in July (month 7); in June it still is in season, with about 46% fewer
visits.

There's a longer example in [examples/find_parks_example.py](examples/find_parks_example.py).

## Web page

The web page puts our use cases together in three tabs:

- **Plan a trip:** answer three questions (scenery, what to do, when to go) and see the parks
  that fit as photo cards, with the checks each one passes and its crowds by month. Press
  Details on a card for the sweet spot, the busiest and quietest months, and more about the park.
- **Search all parks:** pick states, activities, facilities, a highest fee or a campground, then
  see the parks that fit in a list and on a map, and look at one park up close.
- **Compare:** line up two or three parks. Green marks the lowest fee, the most campgrounds and
  the fewest visits.

It's online at https://parkmatch.streamlit.app, so you can open it without installing anything. If
nobody has opened it for a while, it takes about a minute to wake up.

A second version of the page, made with plain HTML and JavaScript instead of Streamlit, is online
at https://zl1212-ship-it.github.io/parkmatch-app/ (source:
https://github.com/zl1212-ship-it/parkmatch-app). It uses this package's data and the same
matching rules.

To run the Streamlit page on your own computer:

```
streamlit run app.py
```

It needs Streamlit (1.68 or newer), streamlit-folium and Altair. They come with
`pip install -e ".[dev]"`, or use `pip install -e ".[app]"` if you only want the page. The colors
and fonts are in `.streamlit/config.toml`.

## What's in the repository

```
design/              user stories, use cases, the functional and component specifications, and
                     the slides from our technology review and final presentation
src/parkmatch/       the package: data.py loads and joins the data, matcher.py searches and compares,
                     park_map.py draws the map, seasons.py works out when to go, planner.py runs
                     the three-question finder
test/                tests, run with pytest
examples/            an example script
scripts/             build_data.py, only used to refresh the data
app.py               the web page, run with streamlit run app.py
.streamlit/          config.toml, the web page's colors and fonts
conda.yaml           the conda environment
requirements.txt     what Streamlit Community Cloud installs to put the web page online
```

GitHub Actions runs `ruff check .` and `pytest` on every push and pull request.

## Contributors

The project idea came from Peiyan and Zitong, and the four of us worked out the users, use cases
and design together in our team discussions.

| Name | GitHub | What they did | Looks after |
|---|---|---|---|
| Yucheng Jiang | @EstelleJJJJJ | repository setup and renaming, user story template, two more user stories, removed duplicate user stories, UC4 use case and map component issues, part of the technology review talk, homework 3 tests for the map | [UC4](https://github.com/EstelleJJJJJ/ParkMatch/issues/11): see parks on a map |
| Peiyan Xie | @peiyax | project idea (with Zitong), the first 30 user stories, removed the extra user_cases.md, UC2 use case issue, README update for the new name, technology review slides in `design/`, part of the technology review talk, homework 3 tests for looking up a park | [UC2](https://github.com/EstelleJJJJJ/ParkMatch/issues/15): look up one park |
| Zitong Ren | @ari11a | project idea (with Peiyan), src folder in the class git exercise, removed duplicate user stories, UC3 use case issue, UC3 parts of the component issues and the component spec, authors and dependencies in pyproject.toml, conda.yaml, part of the technology review talk, homework 3 tests for comparing parks, the check that a comparison needs at least two parks | [UC3](https://github.com/EstelleJJJJJ/ParkMatch/issues/12): compare parks side by side |
| Esa Liang | @zl1212-ship-it | use cases, specs and package (with tests and CI) written up from our team discussions, UC1 use case and first component issues, the map and the web page, when to go and the three-question finder (UC5, UC6) and the three-tab web page, part of the technology review talk, homework 3 tests for finding parks | [UC1](https://github.com/EstelleJJJJJ/ParkMatch/issues/14): find parks that match what I like; also UC5 and UC6 |

Each of us looks after at least one use case. We made the final presentation slides together, and each of us presents part of the talk.

## How generative AI was used in developing the project

We used AI assistants, Claude and ChatGPT, throughout the development of ParkMatch. They helped us revise our Python code, write and improve test cases, and refine our two project specifications. We also used them to understand error messages, identify potential bugs, and explore different ways to implement certain features. For example, we used AI to explore how to build an interactive web page using Streamlit. It suggested different ways to organize the layout, display search results, and integrate the interactive map. We reviewed these suggestions and adapted them to make the web page easier to use and navigate.

When working on some of the more complex functions, we used AI to help us think through the logic and explore different approaches. Our team carefully reviewed the suggested code and decided which suggestions to keep, modify, or discard. We also worked on making the code easier to read and maintain by simplifying complex logic, using clearer variable names, and revising comments and docstrings. We checked whether the suggested solutions were consistent with our project requirements and how the different components worked together.

We ran the code locally and tested the functions to verify that they behaved as expected. GitHub Actions also runs Ruff and pytest on every push and pull request to check code quality and functionality. Our team takes full responsibility for all the code, tests, and documentation in this repository.

## License

MIT, see [LICENSE](LICENSE).
