"""Streamlit dashboard: rank past matches by fun score, find a match, see why it scored so.

Run it with `uv run poe dashboard`.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from serving.dashboard.data import (
    WarehouseBusy,
    WarehouseNotReady,
    filter_matches,
    load_matches,
    rank_by_fun,
    warehouse_path,
)
from serving.dashboard.explain import explain_score

DEFINITION_URL = (
    "https://github.com/MalekAzaiz/football-fun-index/blob/main/"
    "docs/decisions/0004-fun-score-definition.md"
)
CACHE_SECONDS = 600
CATEGORIES = {
    "action_score": ("Action", "Did a lot happen?"),
    "thriller_score": ("Thriller", "Was the result close?"),
    "twists_score": ("Twists", "Did the match turn around?"),
    "openness_score": ("Openness", "Did both teams attack?"),
}


@st.cache_data(ttl=CACHE_SECONDS, show_spinner="Loading matches...")
def _cached_matches(path: Path) -> pd.DataFrame:
    return load_matches(path)


def get_matches() -> pd.DataFrame:
    """Return every match, or show what to do and stop the page."""
    try:
        return _cached_matches(warehouse_path())
    except WarehouseNotReady:
        st.error(
            "There are no matches yet. Run `uv run poe ingest`, then `uv run poe transform`, "
            "and reload this page."
        )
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


def show_match(match: Mapping[str, Any]) -> None:
    """Show one match: its fun score, its four categories and why it got them."""
    date = match["match_date"]
    st.subheader(match["match_name"])
    st.caption(
        f"{match['league_name']}, {date.day} {date:%B %Y}, half-time {match['half_time_score']}"
    )
    st.metric("Fun score, out of 100", f"{match['fun_score']:.1f}")
    for column, (name, question) in CATEGORIES.items():
        score = round(match[column])
        text_side, bar_side = st.columns([1, 2], vertical_alignment="center")
        text_side.markdown(f"{name}: **{score}**", help=question)
        bar_side.progress(score)
    st.markdown(f"**Why this score?** {explain_score(match)}")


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


def _footer() -> None:
    st.caption(
        "Data: [football-data.co.uk](https://www.football-data.co.uk). "
        f"[How the fun score is defined]({DEFINITION_URL})."
    )


def main() -> None:
    """Run the app, opening on the ranking."""
    st.set_page_config(page_title="Football Fun Index", layout="wide")
    pages = [
        st.Page(most_fun_page, title="Most fun matches", default=True),
        st.Page(find_match_page, title="Find a match"),
    ]
    st.navigation(pages, position="top").run()


if __name__ == "__main__":
    main()
