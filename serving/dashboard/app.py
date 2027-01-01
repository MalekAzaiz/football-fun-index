"""Streamlit dashboard: past matches ranked by fun score, and upcoming ones by predicted fun.

Run it with `uv run poe dashboard`.
"""

import logging
import os
import tomllib
from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from serving.dashboard.charts import chances_bar, form_bars, score_bar
from serving.dashboard.data import (
    WarehouseBusy,
    WarehouseNotReady,
    filter_matches,
    load_last_run,
    load_matches,
    load_previews,
    load_team_trends,
    rank_by_fun,
    warehouse_path,
)
from serving.dashboard.explain import explain_score
from serving.dashboard.preview import compare_form, result_chances, warn_short_form
from serving.dashboard.teams import (
    LISTED_TEAMS,
    clicked_team,
    listed_teams,
    load_logos,
    rank_teams,
    ranking_chart,
    team_matches,
    team_profiles,
    trend_chart,
    trend_points,
)
from serving.dashboard.upcoming import (
    ApiNotReady,
    api_url,
    filter_upcoming,
    load_training_text,
    load_upcoming,
)

DEFAULT_LEAGUES = ["Premier League", "La Liga"]  # of the teams page
PROJECT_FILE = Path(__file__).resolve().parents[2] / "pyproject.toml"
REPOSITORY_URL = "https://github.com/MalekAzaiz/football-fun-index"
DEFINITION_URL = (
    "https://github.com/MalekAzaiz/football-fun-index/blob/main/"
    "docs/decisions/0004-fun-score-definition.md"
)
CACHE_SECONDS = 600
logger = logging.getLogger(__name__)

UPCOMING_CACHE_SECONDS = 60  # short: matches leave the list at kickoff
CATEGORIES = {
    "action_score": ("Action", "Did a lot happen?"),
    "thriller_score": ("Thriller", "Was the result close?"),
    "twists_score": ("Twists", "Did the match turn around?"),
    "openness_score": ("Openness", "Did both teams attack?"),
}


@st.cache_data(ttl=CACHE_SECONDS, show_spinner="Loading matches...")
def _cached_matches(path: Path) -> pd.DataFrame:
    return load_matches(path)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner="Loading team form...")
def _cached_previews(path: Path) -> pd.DataFrame:
    return load_previews(path)


@st.cache_data(ttl=UPCOMING_CACHE_SECONDS, show_spinner="Asking for predictions...")
def _cached_upcoming(url: str) -> pd.DataFrame:
    return load_upcoming(url)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner="Loading teams...")
def _cached_team_trends(path: Path) -> pd.DataFrame:
    return load_team_trends(path)


@st.cache_data(show_spinner=False)
def _cached_logos() -> dict[str, str]:
    return load_logos()


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def _cached_last_run(path: Path) -> pd.Timestamp:
    return load_last_run(path)


@st.cache_data(ttl=CACHE_SECONDS, show_spinner=False)
def _cached_training_text(url: str) -> str:
    return load_training_text(url)


def get_matches() -> pd.DataFrame:
    """Return every past match, or say that they are not ready and stop the page."""
    return _read_or_stop(_cached_matches)


def get_previews() -> pd.DataFrame:
    """Return what was known before each match, or say it is not ready and stop the page."""
    return _read_or_stop(_cached_previews)


def _read_or_stop(read: Callable[[Path], pd.DataFrame]) -> pd.DataFrame:
    try:
        return read(warehouse_path())
    except WarehouseNotReady as error:
        # the page is for visitors, the log is for us
        logger.error("%s: run `uv run poe ingest`, then `uv run poe transform`", error)
        st.error("The data is not ready yet. Please come back in a few minutes.")
    except WarehouseBusy:
        st.error("The database is being updated. Try again in a few seconds.")
    st.stop()


def most_fun_page() -> None:
    """Rank the matches that fit the filters, most fun first."""
    st.title("Most fun matches")
    matches = get_matches()

    league_box, season_box, team_box = st.columns(3)
    league = league_box.selectbox(
        "League", sorted(matches["league_name"].unique()), index=None, placeholder="All leagues"
    )
    season = season_box.selectbox(
        "Season", _seasons(matches), index=None, placeholder="All seasons"
    )
    team = team_box.selectbox(
        "Team",
        _teams(filter_matches(matches, league)),
        index=None,
        placeholder="All teams",
        key="ranking_team",  # keeps the team when the league changes its options
    )

    found = rank_by_fun(filter_matches(matches, league, season, team))
    if found.empty:
        st.info("No match fits these filters.")
    else:
        st.caption(f"{len(found):,} matches. Click a column name to sort, or a row for details.")
        columns = ["rank", "match_name", "season", *CATEGORIES, "fun_score"]
        selected = _pick_match(found, columns, key=f"ranking {league} {season} {team}")
        if selected is not None:
            show_match(selected)
    _footer()


def find_match_page() -> None:
    """List the matches of one team, newest first, and show the one clicked."""
    st.title("Find a match")
    matches = get_matches()

    team_box, opponent_box, season_box = st.columns(3)
    team = team_box.selectbox("Team", _teams(matches), index=None, placeholder="Choose a team")
    of_team = filter_matches(matches, team=team)
    opponent = opponent_box.selectbox(
        "Opponent",
        [name for name in _teams(of_team) if name != team],
        index=None,
        placeholder="Any opponent",
        disabled=team is None,
    )
    season = season_box.selectbox(
        "Season",
        _seasons(of_team),
        index=None,
        placeholder="All seasons",
        disabled=team is None,
        key="find_season",  # keeps the season when the team changes its options
    )

    found = filter_matches(of_team, season=season, opponent=opponent)
    if team is None:
        st.info("Choose a team to see its matches.")
    elif found.empty:
        st.info("No match fits these filters.")
    else:
        found = found.sort_values(["match_date", "match_id"], ascending=False)
        list_side, details_side = st.columns(2, gap="large")
        with list_side:
            selected = _pick_match(
                found,
                ["match_name", "match_date", "fun_score"],
                key=f"find {team} {opponent} {season}",
            )
        with details_side:
            if selected is None:
                st.info("Click a match to see its score per category.")
            else:
                show_match(selected)
    _footer()


def teams_page() -> None:
    """Rank the teams from calm to fun, and tell the story of the one that is clicked."""
    st.title("Most fun teams")
    teams = _read_or_stop(_cached_team_trends)

    league_box, seasons_box = st.columns(2, gap="large")
    leagues = league_box.multiselect(
        "Leagues",
        sorted(teams["league_name"].unique()),
        default=DEFAULT_LEAGUES,
        placeholder="All leagues",
    )
    period = _choose_period(seasons_box, sorted(teams["season"].unique()))
    if not period:
        st.info("Pull the two ends of the slider apart to choose at least one season.")
        _footer()
        return
    searched = st.multiselect(
        "Search teams by name",
        sorted(teams["team"].unique()),
        max_selections=LISTED_TEAMS,
        placeholder="One or several teams, from any league",
    )
    everywhere = bool(searched) or not leagues
    in_leagues = teams if everywhere else teams[teams["league_name"].isin(leagues)]
    ranking = rank_teams(in_leagues, period)
    found = ranking[ranking["team"].isin(searched)] if searched else ranking
    missing = [team for team in searched if team not in set(found["team"])]
    if missing:
        st.caption(f"Not in the top leagues in all these seasons: {', '.join(missing)}.")
    if found.empty:
        st.info("No team to show. Try other teams, leagues or seasons.")
        _footer()
        return

    # The chosen team lives in the "Investigate a team" box. A click on the ranking changes it.
    if st.session_state.get("team") not in set(found["team"]):
        st.session_state["team"] = found["team"].iloc[0]
    ranking_side, team_side = st.columns(2, gap="large")
    with ranking_side:
        _show_ranking(ranking, found)
    with team_side:
        _show_team(in_leagues, period, ranking, found)
    with st.expander(f"All {len(ranking)} teams"):
        _show_all_teams(ranking)
    st.caption(
        "Only teams that played every season of the period are ranked. Over one season, a gap of "
        "5 points between two teams can be luck. A team also depends on its opponents."
    )
    _footer()


def _choose_period(box: DeltaGenerator, seasons: list[str]) -> list[str]:
    """Let the visitor choose seasons with a slider, and return them. It opens on the last one.

    The ends are the summers around the seasons. With the seasons themselves, both ends would
    start on the last one, and neither could be dragged.
    """
    first_years = [int(season[:4]) for season in seasons]
    summers = [*first_years, first_years[-1] + 1]
    start, end = box.select_slider(
        "Seasons",
        options=summers,
        value=(summers[-2], summers[-1]),
        format_func=lambda year: f"Summer {year}",
    )
    return [
        season for season, year in zip(seasons, first_years, strict=True) if start <= year < end
    ]


def _show_ranking(ranking: pd.DataFrame, found: pd.DataFrame) -> None:
    chosen = st.session_state["team"]
    order = st.segmented_control("Show", ["Most fun", "Calmest"], default="Most fun", required=True)
    listed = listed_teams(found, chosen, calmest=order == "Calmest")
    key = f"ranking {chosen}"  # a new chart for each team, so that every click counts
    st.altair_chart(
        ranking_chart(listed, ranking, chosen, _cached_logos()),
        key=key,
        on_select=lambda: _choose_clicked_team(key),
    )
    st.caption("Click a team to see its story. The dashed line is an average match: 50.")


def _choose_clicked_team(key: str) -> None:
    team = clicked_team(st.session_state[key])
    if team is not None:
        st.session_state["team"] = team


def _show_team(
    teams: pd.DataFrame, period: list[str], ranking: pd.DataFrame, found: pd.DataFrame
) -> None:
    team_box, compare_box = st.columns(2)
    team = team_box.selectbox("Investigate a team", list(found["team"]), key="team")
    others = sorted(set(teams["team"]) - {team})
    compared = compare_box.selectbox(
        "Compare with", others, index=None, placeholder="Another team", key="compared_team"
    )
    place = ranking[ranking["team"] == team].iloc[0]
    st.subheader(f"{team}: {place['avg_fun_score']:.1f}, number {place['rank']} of {len(ranking)}")

    shown = [name for name in (team, compared) if name]
    points = trend_points(teams, period, shown)
    st.caption("Average fun score of the last 5 matches")
    if not points.empty:
        st.altair_chart(trend_chart(points, _cached_logos()))
    missing = [name for name in shown if name not in set(points["team"])]
    if missing:
        st.caption(f"No line yet, fewer than 5 matches: {', '.join(missing)}.")

    ranked = list(ranking["team"])
    _show_profile(team_profiles(teams, get_matches(), period, ranked, list(CATEGORIES)), team)

    order_box, count_box = st.columns(2)
    order = order_box.segmented_control(
        f"Matches of {team}", ["Most fun", "Latest"], default="Most fun", required=True
    )
    count = count_box.number_input("How many", min_value=1, max_value=50, value=3)
    st.caption("Click a match for its stats.")
    selected = _pick_match(
        team_matches(teams, period, team, latest=order == "Latest", count=count),
        ["match_name", "match_date", "fun_score"],
        key=f"matches {team} {period} {order} {count}",
    )
    if selected is not None:
        matches = get_matches()
        show_match(matches[matches["match_id"] == selected["match_id"]].iloc[0])


def _show_profile(profiles: pd.DataFrame, team: str) -> None:
    """Show what the fun of a team is made of, and its place among the ranked teams."""
    profile = profiles.loc[team]
    places = profiles.rank(method="min", ascending=False).loc[team]
    st.markdown(f"**What is the fun of {team} made of?**")
    for column, (name, question) in CATEGORIES.items():
        score = round(profile[column])
        text = f"{name}: **{score}**, number {places[column]:.0f}"
        _score_bar(text, question, score)
    fun = [
        f"{place} {profile[column]:.1f}"
        for place, column in (("at home", "home_fun"), ("away", "away_fun"))
        if pd.notna(profile[column])
    ]
    st.markdown(f"{profile['total_goals']:.1f} goals per match. Average fun: {', '.join(fun)}.")


def _show_all_teams(ranking: pd.DataFrame) -> None:
    st.dataframe(
        ranking.assign(logo=ranking["team"].map(_cached_logos())),
        hide_index=True,
        column_order=["rank", "logo", "team", "avg_fun_score", "matches"],
        column_config={
            "rank": st.column_config.NumberColumn("#", width=40),
            "logo": st.column_config.ImageColumn("", width=40),
            "team": "Team",
            "avg_fun_score": st.column_config.NumberColumn("Fun", format="%.1f"),
            "matches": "Matches",
        },
    )


def upcoming_page() -> None:
    """Rank the matches still to come by predicted fun."""
    st.title("Upcoming matches")
    try:
        matches = _cached_upcoming(api_url())
    except ApiNotReady as error:
        logger.error("%s", error)
        st.error("The predictions are not available right now. Please try again in a minute.")
        _footer()
        return

    league_box, day_box, team_box = st.columns(3)
    league = league_box.selectbox(
        "League", sorted(matches["league"].unique()), index=None, placeholder="All leagues"
    )
    day = day_box.selectbox(
        "Day",
        sorted(matches["kickoff"].dropna().dt.date.unique()),
        index=None,
        placeholder="All days",
        format_func=_short_day,
        key="upcoming_day",  # keeps the day when the matches of another one kick off
    )
    team = team_box.selectbox(
        "Team",
        _teams(filter_upcoming(matches, league)),
        index=None,
        placeholder="All teams",
        key="upcoming_team",  # keeps the team when the league changes its options
    )

    found = filter_upcoming(matches, league, day, team)
    if matches.empty:
        st.info("No upcoming match for now. New ones appear when their fixtures are published.")
    elif found.empty:
        st.info("No match fits these filters.")
    else:
        st.caption(
            "The most fun first, as predicted before kickoff. Predictions stay close to 50, "
            "so take the ranking as a light hint. Click a row for details."
        )
        _training_caption()
        list_side, details_side = st.columns(2, gap="large")
        with list_side:
            selected = _pick_match(
                found,
                ["rank", "match_name", "kickoff", "predicted_fun_score"],
                # the matches are in the key: when one kicks off, the rows move
                key=f"upcoming {' '.join(found['match_id'])}",
            )
        with details_side:
            if selected is None:
                st.info("Click a match to see the form of both teams.")
            else:
                show_upcoming_match(selected)
    _footer()


def show_upcoming_match(match: Mapping[str, Any]) -> None:
    """Show one match to come: its predicted fun and what the model knows about it."""
    kickoff = match["kickoff"]
    when = (
        "kickoff time not known yet"
        if pd.isna(kickoff)
        else f"{kickoff.day} {kickoff:%B %Y, %H:%M} UK time"
    )
    st.subheader(match["match_name"])
    st.caption(f"{match['league']}, {when}")
    st.metric("Predicted fun score, out of 100", f"{match['predicted_fun_score']:.1f}")
    show_before_kickoff(match)


def show_before_kickoff(match: Mapping[str, Any]) -> None:
    """Show the form of both teams and the odds, as they were before the match."""
    st.markdown("**Before kickoff**")
    previews = get_previews()
    if match["match_id"] not in previews.index:
        st.caption("No team form for this match yet. Try again in a few minutes.")
        return
    preview = previews.loc[match["match_id"]]
    teams = match["home_team"], match["away_team"]
    st.caption(
        "In the middle: the average per match, over the last 5 matches of each team. The bars "
        "show the percentage of teams that are below, from 2021/22 to 2025/26. The small line "
        "marks 50%."
    )
    st.html(form_bars(compare_form(preview, *teams)))
    warning = warn_short_form(preview, *teams)
    if warning:
        st.caption(warning)

    chances = result_chances(preview, *teams)
    if chances is None:
        st.markdown("No odds for this match.")
    else:
        st.markdown("**Chances, from the bookmaker odds**")
        st.html(chances_bar(chances))
    goals = preview["over_2_5_goals_probability"]
    if pd.notna(goals):
        st.markdown(f"3 goals or more: **{goals:.0%}**")
    st.caption("This is what the model uses, not the weight of each number in a prediction.")


def show_match(match: Mapping[str, Any]) -> None:
    """Show one past match: its fun score, why it got it, and what was known before."""
    date = match["match_date"]
    st.subheader(match["match_name"])
    st.caption(
        f"{match['league_name']}, {date.day} {date:%B %Y}, half-time {match['half_time_score']}"
    )
    st.metric("Fun score, out of 100", f"{match['fun_score']:.1f}")
    for column, (name, question) in CATEGORIES.items():
        score = round(match[column])
        _score_bar(f"{name}: **{score}**", question, score)
    st.markdown(f"**Why this score?** {explain_score(match)}")
    show_before_kickoff(match)


def _score_bar(text: str, question: str, score: int) -> None:
    text_side, bar_side = st.columns([1, 2], vertical_alignment="center")
    text_side.markdown(text, help=question)
    bar_side.html(score_bar(score))


def _pick_match(matches: pd.DataFrame, columns: list[str], key: str) -> pd.Series | None:
    """Show a sortable table and return the row clicked, if any.

    `key` must name the filters: Streamlit then forgets the clicked row when they change.
    """
    bars = {
        # a blank format hides the number: the bar says it, the details give it
        column: st.column_config.ProgressColumn(
            name, help=question, min_value=0, max_value=100, format=" ", color="blue"
        )
        for column, (name, question) in CATEGORIES.items()
    }
    event = st.dataframe(
        matches[columns],
        key=key,
        hide_index=True,
        on_select="rerun",
        selection_mode="single-cell",  # a click anywhere on the row, not only on a tick box
        column_config={
            "rank": st.column_config.NumberColumn("#", help="Rank by fun score", width=50),
            "match_name": st.column_config.TextColumn("Match", width="medium"),
            "match_date": st.column_config.DateColumn("Date", format="D MMM YYYY"),
            "season": "Season",
            "kickoff": st.column_config.DatetimeColumn(
                "Kickoff", help="UK time", format="ddd D MMM, HH:mm"
            ),
            "predicted_fun_score": st.column_config.NumberColumn("Predicted fun", format="%.1f"),
            "fun_score": st.column_config.NumberColumn("Fun", format="%.1f"),
            **bars,
        },
    )
    cells = event.selection.cells
    return matches.iloc[cells[0][0]] if cells else None


def _seasons(matches: pd.DataFrame) -> list[str]:
    return sorted(matches["season"].unique(), reverse=True)


def _teams(matches: pd.DataFrame) -> list[str]:
    return sorted(set(matches["home_team"]) | set(matches["away_team"]))


def _short_day(day: date) -> str:
    return f"{day:%a} {day.day} {day:%b}"


def _training_caption() -> None:
    try:
        st.caption(_cached_training_text(api_url()))
    except ApiNotReady as error:  # the predictions are still worth showing
        logger.warning("%s", error)


def _footer() -> None:
    st.caption(
        f"Data from [football-data.co.uk](https://www.football-data.co.uk){_last_run()}. "
        f"[How the fun score is defined]({DEFINITION_URL}). {_version()}."
    )


def _last_run() -> str:
    try:
        run = _cached_last_run(warehouse_path())
    except (WarehouseNotReady, WarehouseBusy) as error:
        logger.warning("%s", error)
        return ""
    return f", updated {run.day} {run:%B %Y, %H:%M} UK time"


def _version() -> str:
    """Name the version that runs, with a link to its exact code if it was deployed."""
    version = tomllib.loads(PROJECT_FILE.read_text(encoding="utf-8"))["project"]["version"]
    # GitHub Actions gives the Git commit to the Docker image
    commit = os.environ.get("APP_COMMIT")
    return (
        f"[Version {version}]({REPOSITORY_URL}/tree/{commit})" if commit else f"Version {version}"
    )


def main() -> None:
    """Run the app, opening on the ranking."""
    st.set_page_config(page_title="Football Fun Index", layout="wide")
    pages = [
        st.Page(most_fun_page, title="Most fun matches", default=True),
        st.Page(find_match_page, title="Find a match"),
        st.Page(teams_page, title="Most fun teams"),
        st.Page(upcoming_page, title="Upcoming matches"),
    ]
    st.navigation(pages, position="top").run()


if __name__ == "__main__":
    main()
