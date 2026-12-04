"""ParkMatch web page, made with Streamlit.

Run it from the repository folder with:

    streamlit run app.py
"""

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import parkmatch

ROW_NAMES = {
    "designation": "Type",
    "states": "States",
    "entrance_fee": "Entrance fee",
    "campgrounds": "Campgrounds",
    "visits": "Visits in 2025",
    "url": "NPS page",
}


@st.cache_data
def load_table():
    """Load the park table once, so it isn't read again after every click."""
    return parkmatch.build_park_table()


def code_for(hits, name):
    """Find a park's code from its name."""
    return hits.loc[hits["full_name"] == name, "park_code"].iloc[0]


def fee_words(fee):
    """Write a fee as "$15", "free" or "unknown"."""
    if pd.isna(fee):
        return "unknown"
    if fee == 0:
        return "free"
    return f"${fee:g}"


def visits_words(visits):
    """Write a visit count as "3,584,187" or "unknown"."""
    if pd.isna(visits):
        return "unknown"
    return f"{int(visits):,}"


def readable(comparison):
    """Make the comparison easier to read: park names on top, fees and visits in words."""
    # Turn every cell into text, so numbers and words can sit in the same column.
    shown = comparison.fillna("unknown").astype(str)
    shown.columns = list(comparison.loc["full_name"])
    shown.loc["entrance_fee"] = [fee_words(fee) for fee in comparison.loc["entrance_fee"]]
    shown.loc["visits"] = [visits_words(visits) for visits in comparison.loc["visits"]]
    shown = shown.drop(index="full_name")
    return shown.rename(index=ROW_NAMES)


table = load_table()
st.title("ParkMatch")
st.write("Find U.S. National Park System sites that fit what you like.")

# Use case 1: pick what you want in the sidebar and see the parks that fit.
with st.sidebar:
    st.header("What are you looking for?")
    state_list = parkmatch.all_values(table, "states", sep=",")
    activity_list = parkmatch.all_values(table, "activities")
    facility_list = parkmatch.all_values(table, "amenities")
    states = st.multiselect("States", state_list, key="states")
    activities = st.multiselect("Activities", activity_list, key="activities")
    amenities = st.multiselect(
        "Facilities, including accessibility", facility_list, key="facilities"
    )
    max_fee = None
    if st.checkbox("Set a highest entrance fee"):
        max_fee = st.slider("Highest entrance fee ($)", 0, 30, 15)
    needs_campground = st.checkbox("I need a campground")

hits = parkmatch.find_parks(
    table,
    states=states,
    activities=activities,
    amenities=amenities,
    max_fee=max_fee,
    needs_campground=needs_campground,
)

st.header(f"{len(hits)} parks found")
if hits.empty:
    st.write("No parks found. Try removing a filter or raising the fee limit.")
    st.stop()

results = hits[["full_name", "states", "match_reasons"]]
results = results.rename(
    columns={"full_name": "Park", "states": "States", "match_reasons": "Why it matches"}
)
st.dataframe(results, hide_index=True)

# Use case 4: the same parks on a map. Clicking a dot also picks that park below.
st.header("Map")
clicked = st_folium(
    parkmatch.make_park_map(hits),
    height=450,
    use_container_width=True,
    returned_objects=["last_object_clicked_tooltip"],
)
with st.expander("The same parks as a table, for anyone who can't use the map"):
    links = {"NPS page": st.column_config.LinkColumn()}
    st.dataframe(parkmatch.map_table(hits), hide_index=True, column_config=links)

# Use case 2: look up one park.
st.header("Look up one park")
names = list(hits["full_name"])
clicked_name = None
if clicked:
    clicked_name = clicked.get("last_object_clicked_tooltip")
start = 0
if clicked_name in names:
    start = names.index(clicked_name)
name = st.selectbox("Park", names, index=start)
summary = parkmatch.park_summary(table, code_for(hits, name))

st.subheader(summary["name"])
facts = [
    f"- States: {summary['states']}",
    f"- {summary['fee'].capitalize()}",
    f"- Campgrounds: {summary['campgrounds']}",
]
if summary["visits"] is not None:
    facts.append(f"- Visits in 2025: {summary['visits']:,}")
st.markdown("\n".join(facts))
if summary["description"]:
    st.write(summary["description"])
if summary["activities"]:
    st.write("Activities: " + ", ".join(summary["activities"]))
st.markdown(f"[Official NPS page]({summary['url']})")

# Use case 3: compare a few parks side by side.
st.header("Compare parks")
picked = st.multiselect("Pick two or three parks", names, max_selections=3, key="compare")
if len(picked) >= 2:
    codes = [code_for(hits, park) for park in picked]
    st.table(readable(parkmatch.compare_parks(table, codes)))
