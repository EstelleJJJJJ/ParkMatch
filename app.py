"""ParkMatch web page, made with Streamlit.

Run it from the repository folder with:

    streamlit run app.py

The page has three tabs. "Plan a trip" asks three questions and shows the parks
that fit, with the best month to go (UC5 and UC6). "Search all parks" has the
filters, the map and a closer look at one park (UC1, UC2 and UC4). "Compare"
lines up two or three parks (UC3).
"""

from html import escape

import altair as alt
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import parkmatch
from parkmatch.planner import ACTIVITY_GROUPS, NEEDS, SCENERY
from parkmatch.seasons import MONTH_NAMES, SEASONS

# Green marks busy months and the best values, orange marks the sweet spot.
GREEN = "#46b265"
ORANGE = "#f07f35"
GRAY = "#dfe6ec"
BEST_STYLE = "background-color: #e4f5e2; color: #1f6b3d; font-weight: 600"

ROW_NAMES = {
    "designation": "Type",
    "states": "States",
    "entrance_fee": "Entrance fee",
    "campgrounds": "Campgrounds",
    "visits": "Visits in 2025",
    "busiest": "Busiest months",
    "sweet_spot": "Sweet spot",
    "url": "NPS page",
}
# Rows where one park can do best: the lowest fee, the most campgrounds, the fewest visits.
BEST = {"entrance_fee": min, "campgrounds": max, "visits": min}

# Material icons on the answer buttons.
ICONS = {
    "mountains": "landscape", "coast": "waves", "desert": "wb_sunny", "forest": "forest",
    "hiking": "hiking", "camping": "camping", "wildlife": "pets", "stars": "dark_mode",
    "water": "kayaking", "history": "museum", "quiet": "group_off", "free": "money_off",
    "accessible": "accessible", "kids": "child_care", "spring": "local_florist",
    "summer": "sunny", "fall": "eco", "winter": "ac_unit",
}

# The photo header and the park photos are plain HTML, styled here.
STYLE = """
<style>
[data-testid="stMainBlockContainer"] { max-width: 1180px; }
.pm-hero { position: relative; overflow: hidden; border-radius: 28px; min-height: 400px;
  display: flex; align-items: flex-end; color: #fff; background: #17402d; }
.pm-hero .bg { position: absolute; inset: 0; background-size: cover;
  background-position: center 38%; animation: pm-zoom 24s ease-in-out infinite alternate; }
.pm-hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg,
  rgba(8, 18, 14, .3) 0%, rgba(8, 18, 14, .05) 40%, rgba(8, 18, 14, .8) 100%); }
.pm-hero .in { position: relative; z-index: 1; padding: 40px 44px; max-width: 780px; }
.pm-kicker { font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase;
  opacity: .85; }
.pm-title { font-family: "Fraunces", serif; font-weight: 700; line-height: 1.02;
  font-size: clamp(34px, 5vw, 60px); margin: 12px 0 14px; }
.pm-title em { font-style: normal; color: #b8efa9; }
.pm-hero p { font-size: 17px; line-height: 1.5; opacity: .92; margin: 0 0 20px; max-width: 560px; }
.pm-stats { display: flex; flex-wrap: wrap; gap: 8px; }
.pm-stats span { padding: 7px 14px; border-radius: 999px; font-size: 14px;
  background: rgba(255, 255, 255, .16); border: 1px solid rgba(255, 255, 255, .28);
  backdrop-filter: blur(6px); }
.pm-photo { position: relative; overflow: hidden; border-radius: 14px; color: #fff;
  background: linear-gradient(135deg, #2c6a4a, #17402d); animation: pm-rise .5s ease both; }
.pm-photo .img { position: absolute; inset: 0; background-size: cover;
  background-position: center; transition: transform .6s ease; }
.pm-photo:hover .img { transform: scale(1.06); }
.pm-photo::after { content: ""; position: absolute; inset: 0;
  background: linear-gradient(180deg, rgba(0, 0, 0, 0) 35%, rgba(0, 0, 0, .75)); }
.pm-photo .txt { position: absolute; z-index: 1; left: 16px; right: 16px; bottom: 14px; }
.pm-photo .name { font-family: "Fraunces", serif; font-weight: 700; font-size: 22px;
  line-height: 1.12; }
.pm-photo .sub { font-size: 13.5px; opacity: .88; margin-top: 4px; }
.pm-chip { position: absolute; z-index: 1; top: 12px; left: 12px; padding: 5px 11px;
  border-radius: 999px; font-size: 12.5px; font-weight: 700; background: rgba(255, 255, 255, .94);
  color: #1f6b3d; }
.pm-chip.part { color: #b4541d; }
@keyframes pm-zoom { from { transform: scale(1.02); } to { transform: scale(1.12); } }
@keyframes pm-rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .pm-hero .bg, .pm-photo { animation: none; } }
@media (max-width: 640px) {
  .pm-hero { min-height: 340px; border-radius: 20px; }
  .pm-hero .in { padding: 26px 22px; }
}
</style>
"""


@st.cache_data
def load_table():
    """Load and cache the park table.

    Returns:
        pd.DataFrame: One row per park. Missing visit counts for 2025 are NaN.
    """
    return parkmatch.build_park_table()


@st.cache_data
def load_monthly():
    """Load and cache the monthly visit data.

    Returns:
        pd.DataFrame: Average visits by park and month from 2022 to 2025.
    """
    return parkmatch.load_monthly_visits()


@st.cache_data
def find_matches(scenery, activities, season, needs, states):
    """Find parks that match the trip choices and cache the results.

    Args:
        scenery (str | None): A scenery choice, such as "forest".
        activities (tuple[str, ...]): Activity choices, such as ("hiking",).
        season (str | None): The season to visit, such as "summer".
        needs (tuple[str, ...]): Extra choices, such as ("free",).
        states (tuple[str, ...]): State codes, or an empty tuple for all states.

    Returns:
        pd.DataFrame: Matching parks, highest score first, or an empty table.

    Raises:
        ValueError: If the scenery, activity, season or need is unknown.
    """
    return parkmatch.plan_trip(
        load_table(), load_monthly(), scenery=scenery, activities=list(activities),
        season=season, needs=list(needs), states=list(states),
    )


def code_for(parks, name):
    """Look up a park code by its full name.

    Args:
        parks (pd.DataFrame): Parks with full_name and park_code columns.
        name (str): Exact park name.

    Returns:
        str: The first matching park code.

    Raises:
        IndexError: If no park has this name.
    """
    return parks.loc[parks["full_name"] == name, "park_code"].iloc[0]


def fee_words(fee):
    """Format an entrance fee for the page.

    Args:
        fee (int | float | None): Fee in dollars. Zero is free. NaN or None means unknown.

    Returns:
        str: A price such as "$15", "free" or "unknown".
    """
    if pd.isna(fee):
        return "unknown"
    if fee == 0:
        return "free"
    return f"${fee:g}"


def visits_words(visits):
    """Format a visit count for the page.

    Args:
        visits (int | float | None): Visit count. NaN or None means unknown.

    Returns:
        str: A count such as "3,584,187" or "unknown".
    """
    if pd.isna(visits):
        return "unknown"
    return f"{int(visits):,}"


def short_number(number):
    """Shorten a number to fit on a park card.

    Args:
        number (int | float): Number to display.

    Returns:
        str: A rounded number such as "850", "46K" or "4.8M".
    """
    if number >= 1_000_000:
        return f"{number / 1_000_000:.1f}M"
    if number >= 1_000:
        return f"{number / 1_000:.0f}K"
    return f"{number:,.0f}"


def plural(count, one, many):
    """Choose the singular or plural wording for a count.

    Args:
        count (int): Number to display.
        one (str): Text for a count of one.
        many (str): Text for all other counts.

    Returns:
        str: The count and text, such as "1 park found" or "2 parks found".
    """
    return f"{count} {one if count == 1 else many}"


def with_icon(key, label):
    """Add an icon before a choice label.

    Args:
        key (str): Icon key in ICONS, such as "hiking".
        label (str): Text to display next to the icon.

    Returns:
        str: Streamlit text with the icon and label.

    Raises:
        KeyError: If the key is missing from ICONS.
    """
    return f":material/{ICONS[key]}: {label}"


def month_list(months):
    """Turn month numbers into short month names.

    Args:
        months (list[int]): Month numbers from 1 to 12, with January as 1.

    Returns:
        str: Month names in the given order, such as "Jul, Aug, Sep".
    """
    return ", ".join(MONTH_NAMES[month - 1][:3] for month in months)


def calendar_for(code):
    """Get one park's monthly visit counts.

    Args:
        code (str): Park code, such as "mora".

    Returns:
        list[int] | None: Twelve monthly averages starting in January,
            or None if the park has no monthly data.
    """
    return parkmatch.crowd_calendar(load_monthly(), code)


def sweet_spot_words(calendar):
    """Describe the suggested month and how it compares with the busiest month.

    Args:
        calendar (list[int]): Average visits from January to December.

    Returns:
        str: A suggestion such as "June, 46% fewer people than July".

    Raises:
        ValueError: If the calendar does not cover 12 months or has no visits.
    """
    spot = parkmatch.sweet_spot(calendar)
    return (f"{MONTH_NAMES[spot['month'] - 1]}, {spot['fewer_percent']}% fewer people than "
            f"{MONTH_NAMES[spot['peak'] - 1]}")


def readable(comparison):
    """Format the comparison table for the Compare tab.

    Args:
        comparison (pd.DataFrame): Table from compare_parks() with park codes as columns.

    Returns:
        pd.DataFrame: A new table with park names, formatted values, busiest months
            and suggested months to visit.
    """
    # Turn every cell into text, so numbers and words can sit in the same column.
    shown = comparison.fillna("unknown").astype(str)
    shown.columns = list(comparison.loc["full_name"])
    shown.loc["entrance_fee"] = [fee_words(fee) for fee in comparison.loc["entrance_fee"]]
    shown.loc["visits"] = [visits_words(visits) for visits in comparison.loc["visits"]]
    calendars = [calendar_for(code) for code in comparison.columns]
    shown.loc["busiest"] = [
        month_list(parkmatch.busiest_months(c)) if c else "not counted" for c in calendars
    ]
    shown.loc["sweet_spot"] = [sweet_spot_words(c) if c else "not counted" for c in calendars]
    shown = shown.reindex(list(ROW_NAMES))
    return shown.rename(index=ROW_NAMES)


def mark_best(shown, comparison):
    """Highlight the best values in green when parks differ.

    Args:
        shown (pd.DataFrame): Formatted table from readable().
        comparison (pd.DataFrame): Original table with numeric values.

    Returns:
        Styler: A pandas table highlighting the lowest fee, the most
            campgrounds and the fewest visits.
    """
    colors = pd.DataFrame("", index=shown.index, columns=shown.columns)
    for row, pick in BEST.items():
        values = pd.to_numeric(comparison.loc[row], errors="coerce").dropna()
        if values.nunique() < 2:
            continue  # all the same, or only one park has a number
        best = pick(values)
        for code, value in values.items():
            if value == best:
                colors.loc[ROW_NAMES[row], comparison.loc["full_name", code]] = BEST_STYLE
    return shown.style.apply(lambda _: colors, axis=None)


def crowd_chart(calendar, small=False):
    """Build a bar chart of average visits by month.

    Args:
        calendar (list[int]): Average visits from January to December.
        small (bool): Use a shorter chart without axes or a legend if True.

    Returns:
        alt.Chart: A chart with the suggested month in orange and other busy
            months in green.

    Raises:
        ValueError: If the calendar does not cover 12 months or has no visits.
    """
    busy = parkmatch.busiest_months(calendar)
    spot = parkmatch.sweet_spot(calendar)["month"]
    kinds = []
    for month in range(1, 13):
        if month == spot:
            kinds.append("Sweet spot")
        elif month in busy:
            kinds.append("Busiest months")
        else:
            kinds.append("Other months")
    data = pd.DataFrame({
        "Month": [name[:3] for name in MONTH_NAMES],
        "Month name": MONTH_NAMES,
        "Visits": calendar,
        "Kind": kinds,
    })
    colors = alt.Scale(domain=["Busiest months", "Sweet spot", "Other months"],
                       range=[GREEN, ORANGE, GRAY])
    x_axis = None if small else alt.Axis(labelAngle=0, ticks=False, domain=False)
    y_axis = None if small else alt.Axis(format="~s", ticks=False, domain=False,
                                         labelExpr="datum.value == 0 ? '0' : datum.label")
    legend = None if small else alt.Legend(orient="top", title=None)
    chart = alt.Chart(data).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        x=alt.X("Month:N", sort=None, title=None, axis=x_axis),
        y=alt.Y("Visits:Q", title=None, axis=y_axis),
        color=alt.Color("Kind:N", scale=colors, legend=legend),
        tooltip=[alt.Tooltip("Month name:N", title="Month"),
                 alt.Tooltip("Visits:Q", title="Average visits", format=",")],
    )
    return chart.properties(height=64 if small else 240)


def hero_html(table, monthly):
    """Build the banner at the top of the page.

    Args:
        table (pd.DataFrame): Parks including Mount Rainier and its photo URL.
        monthly (pd.DataFrame): Monthly visits for parks with data.

    Returns:
        str: HTML for the banner with a photo and park counts.

    Raises:
        IndexError: If the table has no row for Mount Rainier.
    """
    photo = table.loc[table["park_code"] == "mora", "image_url"].iloc[0]
    counted = monthly["park_code"].nunique()
    return f"""
<div class="pm-hero">
  <div class="bg" style="background-image: url('{escape(photo)}')"></div>
  <div class="in">
    <div class="pm-kicker">U.S. National Park System</div>
    <div class="pm-title">Find a park that fits you, <em>and the month to go</em></div>
    <p>Answer three questions, look up any of the {len(table)} parks and sites, and see when
    each one gets busy.</p>
    <div class="pm-stats"><span>{len(table)} parks and sites</span>
    <span>{counted} with visits counted by month</span>
    <span>Visits averaged over 2022 to 2025</span></div>
  </div>
</div>"""


def photo_html(park, height=190, chip=None, partial=False):
    """Build a park photo with its name and location.

    Args:
        park (pd.Series): One row from the park table.
        height (int): Photo height in pixels.
        chip (str | None): Optional text in the corner of the photo.
        partial (bool): Use the partial match color if True.

    Returns:
        str: HTML for the park photo and its labels.
    """
    image = park["image_url"] if isinstance(park["image_url"], str) else ""
    about = [park["designation"], str(park["states"]).replace(",", ", ")]
    about = " · ".join(part for part in about if isinstance(part, str) and part)
    chip_html = ""
    if chip:
        chip_html = f'<span class="pm-chip{" part" if partial else ""}">{escape(chip)}</span>'
    return (
        f'<div class="pm-photo" style="height: {height}px">'
        f"<div class=\"img\" style=\"background-image: url('{escape(image)}')\"></div>{chip_html}"
        f'<div class="txt"><div class="name">{escape(park["full_name"])}</div>'
        f'<div class="sub">{escape(about)}</div></div></div>'
    )


def check_badges(checks):
    """Format each check as a badge.

    Args:
        checks (list[tuple[str, bool]]): Each label and whether the park passed.

    Returns:
        str: Streamlit Markdown with green badges for passes and gray badges for misses.
    """
    badges = []
    for label, passed in checks:
        if passed:
            badges.append(f":green-badge[:material/check: {label}]")
        else:
            badges.append(f":gray-badge[:material/close: {label}]")
    return " ".join(badges)


def visits_chip(park):
    """Create a photo label for the park's 2025 visits.

    Args:
        park (pd.Series): One park row with a visits field.

    Returns:
        tuple[str, bool]: The visit count or "Visits not counted", followed by
            False to use the standard label color.
    """
    if pd.isna(park["visits"]):
        return "Visits not counted", False
    return f"{short_number(park['visits'])} visits in 2025", False


def match_chip(park):
    """Summarize a park's match on its photo.

    Args:
        park (pd.Series): One park row with checks and visits.

    Returns:
        tuple[str, bool]: The label and whether the match is partial.
            With no checks, the label shows visits instead.
    """
    checks = park["checks"]
    if not checks:
        return visits_chip(park)
    passed = sum(ok for _, ok in checks)
    if passed == len(checks):
        return "Full match", False
    return f"{passed} of {len(checks)} checks", True


def open_park(code):
    """Select a park for the "Up close" section of Plan a trip.

    Args:
        code (str): Park code selected on a card.

    Returns:
        None: Saves the code in st.session_state["plan_open"].
    """
    st.session_state["plan_open"] = code


def add_to_compare(name):
    """Add a park to the Compare tab if there is room.

    Args:
        name (str): Full name of the park to add.

    Returns:
        None: Updates st.session_state["compare"] if fewer than three parks
            are selected. Shows a message in either case.
    """
    chosen = st.session_state.get("compare", [])
    if len(chosen) >= 3:
        st.toast("Compare holds three parks. Remove one on the Compare tab first.")
        return
    st.session_state["compare"] = chosen + [name]
    st.toast(f"Added {name} to Compare.", icon=":material/check:")


def compare_button(name, key, label="Compare"):
    """Show a button that adds a park to Compare when clicked.

    Args:
        name (str): Full name of the park.
        key (str): Unique Streamlit key for this button.
        label (str): Button text before the park is added.

    Returns:
        None: Displays the button. It reads "Added" and is disabled if already selected.
    """
    added = name in st.session_state.get("compare", [])
    st.button("Added" if added else label, key=key, disabled=added,
              icon=":material/check:" if added else ":material/add:",
              on_click=add_to_compare, args=(name,))


def park_cards(parks, chip, show_checks):
    """Show park cards in rows of three.

    Args:
        parks (pd.DataFrame): Parks to display in their current order.
        chip (Callable): Function that takes one park and returns its label
            and a partial match flag.
        show_checks (bool): Show the match badges if True.

    Returns:
        None: Displays photos, visit information and action buttons on the page.
    """
    rows = [park for _, park in parks.iterrows()]
    for start in range(0, len(rows), 3):
        for column, park in zip(st.columns(3), rows[start:start + 3]):
            with column.container(border=True):
                text, partial = chip(park)
                st.html(photo_html(park, chip=text, partial=partial))
                if show_checks and park["checks"]:
                    st.markdown(check_badges(park["checks"]))
                calendar = calendar_for(park["park_code"])
                if calendar:
                    st.altair_chart(crowd_chart(calendar, small=True), width="stretch")
                    st.caption(f"Sweet spot: {sweet_spot_words(calendar)}")
                else:
                    st.caption("The NPS doesn't count visits here by month.")
                with st.container(horizontal=True):
                    st.button("Details", key=f"card_open_{park['park_code']}",
                              icon=":material/arrow_downward:", on_click=open_park,
                              args=(park["park_code"],))
                    compare_button(park["full_name"], f"card_add_{park['park_code']}")


def show_park(table, code, where):
    """Show details for one park on the page.

    Args:
        table (pd.DataFrame): Park data from load_table().
        code (str): Code of the park to show.
        where (str): "plan" or "search" to give each tab a unique button key.

    Returns:
        None: Displays park details, visit data when available and an NPS link.

    Raises:
        IndexError: If the park code is missing from the table.
    """
    park = table.loc[table["park_code"] == code].iloc[0]
    summary = parkmatch.park_summary(table, code)
    calendar = calendar_for(code)
    st.html(photo_html(park, height=300))
    fee, camps, visits, spot = st.columns(4)
    fee.metric("Entrance fee", fee_words(park["entrance_fee"]).capitalize(), border=True,
               height="stretch")
    camps.metric("Campgrounds", summary["campgrounds"], border=True, height="stretch")
    if summary["visits"] is not None:
        visits.metric("Visits in 2025", f"{summary['visits']:,}", border=True, height="stretch")
    else:
        visits.metric("Visits in 2025", "Not counted", border=True, height="stretch")
    if calendar:
        best = parkmatch.sweet_spot(calendar)
        peak = MONTH_NAMES[best["peak"] - 1][:3]
        spot.metric("Sweet spot", MONTH_NAMES[best["month"] - 1], border=True, height="stretch",
                    delta=f"{best['fewer_percent']}% fewer than {peak}",
                    delta_color="orange", delta_arrow="down")
        st.altair_chart(crowd_chart(calendar), width="stretch")
        st.caption(
            f"Average visits by month, 2022 to 2025. Busiest: "
            f"{month_list(parkmatch.busiest_months(calendar))}. Quietest: "
            f"{month_list(parkmatch.quietest_months(calendar))}. The sweet spot is the month "
            "with the fewest people that still gets at least half as many as the busiest month."
        )
    else:
        spot.metric("Sweet spot", "No data", border=True, height="stretch")
        st.caption("The NPS doesn't count visits here by month, so there's no crowd calendar.")
    if summary["description"]:
        st.write(summary["description"])
    if summary["activities"]:
        shown = summary["activities"][:14]
        more = len(summary["activities"]) - len(shown)
        badges = " ".join(f":gray-badge[{activity}]" for activity in shown)
        st.markdown(f"**Things to do:** {badges}" + (f" and {more} more" if more else ""))
    with st.container(horizontal=True):
        st.link_button("Official NPS page", summary["url"], icon=":material/open_in_new:")
        compare_button(park["full_name"], f"{where}_add_{code}", label="Add to compare")


st.set_page_config(page_title="ParkMatch", page_icon=":material/landscape:", layout="wide")
st.html(STYLE)
table = load_table()
monthly = load_monthly()
state_list = parkmatch.all_values(table, "states", sep=",")
st.html(hero_html(table, monthly))

plan_tab, search_tab, compare_tab = st.tabs(
    [":material/explore: Plan a trip", ":material/search: Search all parks",
     ":material/compare_arrows: Compare"]
)

# Use cases 5 and 6: three questions, then the parks that fit and when to go.
with plan_tab:
    first, second, third = st.columns(3, gap="large")
    scenery = first.pills("**1.** What kind of scenery?", list(SCENERY), key="scenery",
                          format_func=lambda key: with_icon(key, SCENERY[key][0]), wrap=True)
    activities = second.pills("**2.** What do you want to do?", list(ACTIVITY_GROUPS),
                              selection_mode="multi", key="plan_activities", wrap=True,
                              format_func=lambda key: with_icon(key, ACTIVITY_GROUPS[key][0]))
    season = third.pills("**3.** When are you going?", list(SEASONS), key="season", wrap=True,
                         format_func=lambda key: with_icon(key, key.capitalize()))
    extra, where = st.columns([2, 1], gap="large")
    needs = extra.pills("Anything else?", list(NEEDS), selection_mode="multi", key="needs",
                        format_func=lambda key: with_icon(key, NEEDS[key]), wrap=True)
    plan_states = where.multiselect("Stay in these states", state_list, key="plan_states",
                                    placeholder="Anywhere")

    if scenery or activities or season or needs or plan_states:
        matches = find_matches(scenery, tuple(activities), season, tuple(needs),
                               tuple(plan_states))
        top = matches.head(6)
        full = int((matches["match_score"] == 1).sum()) if not matches.empty else 0
        if matches.empty:
            st.subheader("No parks match")
            st.info("Try taking away an answer.")
        else:
            if full:
                st.subheader(plural(full, "park matches every answer", "parks match every answer"))
            else:
                st.subheader("No park matches every answer, so here are the closest")
            caption = ("Parks that pass the most checks come first, then the most visited. "
                       "A green badge means the park passes that check.")
            if len(matches) > full:
                others = plural(len(matches) - full, "more park matches", "more parks match")
                caption = f"{others} some of your answers. {caption}"
            st.caption(caption)
            park_cards(top, match_chip, show_checks=True)
        if len(matches) > len(top):
            with st.expander(f"See all {len(matches)}, best matches first"):
                everything = pd.DataFrame({
                    "Photo": matches["image_url"],
                    "Park": matches["full_name"],
                    "States": matches["states"],
                    "Match": matches["match_score"],
                    "Passes": [", ".join(label for label, ok in checks if ok)
                               for checks in matches["checks"]],
                })
                st.dataframe(everything, hide_index=True, column_config={
                    "Photo": st.column_config.ImageColumn(width="small"),
                    "Match": st.column_config.ProgressColumn(min_value=0, max_value=1,
                                                             format="percent"),
                })
    else:
        top = table[table["designation"] == "National Park"].nlargest(6, "visits")
        st.subheader("Most visited national parks")
        st.caption("Answer any of the questions above, and this turns into your matches.")
        park_cards(top, visits_chip, show_checks=False)

    # Look closely at the park whose Details button was pressed, or else the first card.
    if not top.empty:
        if st.session_state.get("plan_open") not in list(top["park_code"]):
            st.session_state["plan_open"] = top["park_code"].iloc[0]
        code = st.session_state["plan_open"]
        st.subheader(f"Up close: {top.loc[top['park_code'] == code, 'full_name'].iloc[0]}")
        show_park(table, code, "plan")

# Use cases 1, 2 and 4: filters, the parks that fit in a list and on a map, one park up close.
with search_tab:
    with st.container(border=True):
        first, second, third = st.columns(3)
        states = first.multiselect("States", state_list, key="states", placeholder="Any state")
        wanted = second.multiselect("Activities", parkmatch.all_values(table, "activities"),
                                    key="activities", placeholder="Any activity")
        amenities = third.multiselect(
            "Facilities, including accessibility", parkmatch.all_values(table, "amenities"),
            key="facilities", placeholder="Any facility",
        )
        fee_column, camp_column = st.columns(2)
        max_fee = None
        if fee_column.checkbox("Set a highest entrance fee"):
            max_fee = fee_column.slider("Highest entrance fee ($)", 0, 30, 15)
        needs_campground = camp_column.checkbox("I need a campground")

    hits = parkmatch.find_parks(
        table,
        states=states,
        activities=wanted,
        amenities=amenities,
        max_fee=max_fee,
        needs_campground=needs_campground,
    )
    st.subheader(plural(len(hits), "park found", "parks found"))
    if hits.empty:
        st.info("No parks found. Try removing a filter or raising the fee limit.")
    else:
        results = hits[["image_url", "full_name", "states", "match_reasons"]].rename(columns={
            "image_url": "Photo", "full_name": "Park", "states": "States",
            "match_reasons": "Why it matches",
        })
        picked = st.dataframe(
            results, hide_index=True, height=360, key="results", on_select="rerun",
            selection_mode="single-row",
            column_config={"Photo": st.column_config.ImageColumn(width="small")},
        )
        st.caption("Click a row, or a dot on the map, to see that park up close below.")

        st.subheader("Map")
        clicked = st_folium(
            parkmatch.make_park_map(hits),
            height=450,
            use_container_width=True,
            returned_objects=["last_object_clicked_tooltip"],
        )
        with st.expander("The same parks as a table, for anyone who can't use the map"):
            links = {"NPS page": st.column_config.LinkColumn()}
            st.dataframe(parkmatch.map_table(hits), hide_index=True, column_config=links)

        st.subheader("One park up close")
        names = list(hits["full_name"])
        # Open the park that was clicked last, in the list or on the map.
        latest = {
            "row": names[picked.selection.rows[0]] if picked.selection.rows else None,
            "map": clicked.get("last_object_clicked_tooltip") if clicked else None,
        }
        for source, name in latest.items():
            if name != st.session_state.get(f"last_{source}"):
                st.session_state[f"last_{source}"] = name
                if name in names:
                    st.session_state["park"] = name
        if st.session_state.get("park") not in names:
            st.session_state["park"] = names[0]
        name = st.selectbox("Park", names, key="park")
        show_park(table, code_for(hits, name), "search")

# Use case 3: compare two or three parks side by side.
with compare_tab:
    st.subheader("Compare up to three parks")
    chosen = st.multiselect("Pick two or three parks", sorted(table["full_name"]),
                            max_selections=3, key="compare", placeholder="Type a park name")
    if len(chosen) < 2:
        st.info("Pick two or three parks here, or press Compare on a park in Plan a trip.")
    else:
        codes = [code_for(table, park) for park in chosen]
        for column, code in zip(st.columns(len(codes)), codes):
            with column:
                st.html(photo_html(table.loc[table["park_code"] == code].iloc[0], height=170))
                calendar = calendar_for(code)
                if calendar:
                    st.altair_chart(crowd_chart(calendar, small=True), width="stretch")
                    st.caption(f"Sweet spot: {sweet_spot_words(calendar)}")
                else:
                    st.caption("The NPS doesn't count visits here by month.")
        comparison = parkmatch.compare_parks(table, codes)
        st.table(mark_best(readable(comparison), comparison))
        st.caption("Green marks the park that does best in a row: the lowest fee, the most "
                   "campgrounds or the fewest visits.")

st.divider()
st.caption(
    "Park details come from the National Park Service API. Monthly visits come from NPS Visitor "
    "Use Statistics ([doi:10.57830/2317666](https://doi.org/10.57830/2317666)), averaged over "
    "2022 to 2025. Photos: National Park Service. ParkMatch is a class project for CSE 583 at "
    "the University of Washington and isn't affiliated with the NPS. "
    "[Code on GitHub](https://github.com/EstelleJJJJJ/ParkMatch)"
)
