"""Rank the teams by how entertaining their matches are, and draw their trend over time."""

import base64
from io import BytesIO
from pathlib import Path

import altair as alt
import pandas as pd
from PIL import Image, ImageDraw

# One file per official team name. The logos belong to the clubs (see the README).
LOGO_FOLDER = Path(__file__).resolve().parent / "logos"
LOGO_PIXELS = 56
LISTED_TEAMS = 10
# The chosen team, then the one it is compared with. Checked for colour blindness, on light and
# dark pages.
COLORS = ["#338ced", "#e76624"]
# Readable on light and dark pages: Streamlit can report the wrong theme when a page opens
GRAY = "#808080"
ROW_HEIGHT = 38
AXIS_HEIGHT = 80
NAMES_WIDTH = 205  # pixels
TREND_HEIGHT = 250
LABEL_HEIGHT = 30  # pixels between two team names, so that they never overlap
CLICK = "clicked"


def rank_teams(teams: pd.DataFrame, period: list[str]) -> pd.DataFrame:
    """Rank the teams that played every season of `period`, the most fun first.

    `teams` has one row per team and match.
    """
    chosen = teams[teams["season"].isin(period)]
    ranking = chosen.groupby("team", as_index=False).agg(
        seasons=("season", "nunique"),
        matches=("fun_score", "size"),
        avg_fun_score=("fun_score", "mean"),
    )
    ranking = ranking[ranking["seasons"] == len(period)]
    ranking = ranking.sort_values(["avg_fun_score", "team"], ascending=[False, True])
    ranks = ranking["avg_fun_score"].rank(method="min", ascending=False).astype(int)
    return ranking.assign(rank=ranks)[["rank", "team", "avg_fun_score", "matches"]].reset_index(
        drop=True
    )


def trend_points(teams: pd.DataFrame, period: list[str], shown: list[str]) -> pd.DataFrame:
    """Return the matches to draw, in the order of `shown`. The first ones have no trend yet."""
    points = teams[teams["season"].isin(period) & teams["team"].isin(shown)]
    points = points.dropna(subset="trend_fun_score")
    order = points["team"].map(shown.index)
    return points.assign(order=order).sort_values(["order", "match_date"]).drop(columns="order")


def team_matches(
    teams: pd.DataFrame, period: list[str], team: str, latest: bool, count: int
) -> pd.DataFrame:
    """Return the latest matches of a team in `period`, or its most fun ones."""
    played = teams[teams["season"].isin(period) & (teams["team"] == team)]
    order = ["match_date"] if latest else ["fun_score", "match_date"]
    return played.sort_values(order, ascending=False).head(count)


def team_profiles(
    teams: pd.DataFrame,
    matches: pd.DataFrame,
    period: list[str],
    ranked: list[str],
    categories: list[str],
) -> pd.DataFrame:
    """Return one row per ranked team: its average goals and categories, and its home and away fun.

    `matches` has one row per match, with the details that `teams` does not have.
    """
    played = teams[teams["season"].isin(period) & teams["team"].isin(ranked)]
    details = matches[["match_id", "home_team", "total_goals", *categories]]
    played = played.merge(details, on="match_id")
    at_home = played["team"] == played["home_team"]
    played = played.assign(
        home_fun=played["fun_score"].where(at_home), away_fun=played["fun_score"].where(~at_home)
    )
    return played.groupby("team")[["total_goals", "home_fun", "away_fun", *categories]].mean()


def listed_teams(ranking: pd.DataFrame, chosen: str, calmest: bool) -> pd.DataFrame:
    """Return the first teams of the ranking, or the last ones, and always the chosen team."""
    ordered = ranking[::-1] if calmest else ranking
    listed = ordered.head(LISTED_TEAMS)
    if chosen in set(listed["team"]):
        return listed
    return pd.concat([listed, ranking[ranking["team"] == chosen]])


def spread(heights: list[float], gap: float) -> list[float]:
    """Move the heights of two names apart if they are closer than `gap`."""
    if len(heights) < 2 or abs(heights[0] - heights[1]) >= gap:
        return heights
    middle = sum(heights) / 2
    first_is_higher = heights[0] >= heights[1]
    return [middle + gap / 2, middle - gap / 2][:: 1 if first_is_higher else -1]


def ranking_chart(
    listed: pd.DataFrame, ranking: pd.DataFrame, chosen: str, logos: dict[str, str]
) -> alt.LayerChart:
    """Place each team on a scale from calm to fun. A click on a row reports its team."""
    rows = listed.assign(
        logo=listed["team"].map(logos),
        label=listed["rank"].astype(str) + "  " + listed["team"],
        chosen=listed["team"] == chosen,
        average=50,
    )
    # The scale covers every ranked team, so it stays the same for the first and the last ones
    low = min(ranking["avg_fun_score"].min(), 50) - 2
    high = max(ranking["avg_fun_score"].max(), 50) + 4
    # The names are inside the chart, left of the scale, so that the whole row can be clicked
    scale = alt.Scale(
        domain=[low, high], range=[NAMES_WIDTH, alt.ExprRef("width")], nice=False, zero=False
    )
    y = alt.Y("team:N", sort=list(rows["team"]), axis=None)
    x = alt.X(
        "avg_fun_score:Q",
        scale=scale,
        title="calmer  \u2190  fun score  \u2192  more fun",
        axis=alt.Axis(tickCount=5, grid=False, titleColor=GRAY, titleFontWeight="normal"),
    )
    color = alt.condition("datum.chosen", alt.value(COLORS[0]), alt.value(GRAY))
    tooltip = [
        alt.Tooltip("team:N", title="Team"),
        alt.Tooltip("avg_fun_score:Q", title="Average fun", format=".1f"),
        alt.Tooltip("matches:Q", title="Matches"),
    ]
    teams = alt.Chart(rows)
    bands = (
        teams.mark_rect(color=COLORS[0], cornerRadius=6, cursor="pointer")
        .encode(
            x=alt.value(0),
            x2=alt.value("width"),
            y=y,
            opacity=alt.condition("datum.chosen", alt.value(0.15), alt.value(0)),
            tooltip=tooltip,
        )
        .add_params(alt.selection_point(name=CLICK, fields=["team"]))
    )
    average = teams.mark_rule(color=GRAY, strokeDash=[4, 4]).encode(
        x=alt.X("average:Q", scale=scale)
    )
    stems = teams.mark_rule(strokeWidth=3, cursor="pointer").encode(
        x=alt.X("average:Q", scale=scale), x2="avg_fun_score:Q", y=y, color=color
    )
    dots = teams.mark_circle(size=160, opacity=1, cursor="pointer").encode(x=x, y=y, color=color)
    images = (
        teams.transform_filter("isValid(datum.logo)")
        .mark_image(width=30, height=30, cursor="pointer")
        .encode(x=x, y=y, url="logo:N", tooltip=tooltip)
    )
    # The score goes on the outer side of the logo, away from the line
    score = {"x": x, "y": y, "text": alt.Text("avg_fun_score:Q", format=".1f")}
    style = {"fontSize": 13, "fontWeight": 600, "color": GRAY, "cursor": "pointer"}
    fun_scores = (
        teams.transform_filter("datum.avg_fun_score >= 50")
        .mark_text(align="left", dx=21, **style)
        .encode(**score)
    )
    calm_scores = (
        teams.transform_filter("datum.avg_fun_score < 50")
        .mark_text(align="right", dx=-21, **style)
        .encode(**score)
    )
    names = teams.mark_text(align="left", fontSize=14, cursor="pointer").encode(
        x=alt.value(10), y=y, text="label:N", color=color
    )
    layers = alt.layer(bands, average, stems, dots, images, fun_scores, calm_scores, names)
    return _style(layers.properties(height=ROW_HEIGHT * len(rows) + AXIS_HEIGHT))


def clicked_team(event: dict) -> str | None:
    """Return the team that was clicked in the ranking chart, if any."""
    points = event["selection"].get(CLICK) or []
    return points[0]["team"] if points else None


def trend_chart(points: pd.DataFrame, logos: dict[str, str]) -> alt.LayerChart:
    """Draw the trend of one or two teams, with the logo and name on the right."""
    teams = list(points["team"].unique())
    low = min(points["trend_fun_score"].min(), 50) - 3
    high = max(points["trend_fun_score"].max(), 50) + 3
    last = points.groupby("team", sort=False).last()
    labels = last.reset_index().assign(
        height=spread(list(last["trend_fun_score"]), (high - low) * LABEL_HEIGHT / TREND_HEIGHT),
        logo=[logos.get(team) for team in teams],
        match_date=points["match_date"].max(),
    )

    color = alt.Color("team:N", scale=alt.Scale(domain=teams, range=COLORS), legend=None)
    x = alt.X("match_date:T", title=None, axis=alt.Axis(format="%b %Y", tickCount=5, grid=False))
    # The same scale on every layer, otherwise the axis starts at 0 and flattens the lines
    scale = alt.Scale(domain=[low, high], nice=False, zero=False)
    y = alt.Y("trend_fun_score:Q", title=None, scale=scale, axis=alt.Axis(tickCount=5))
    label_y = alt.Y("height:Q", title=None, scale=scale)
    tooltip = [
        alt.Tooltip("team:N", title="Team"),
        alt.Tooltip("match_date:T", title="Date", format="%d %b %Y"),
        alt.Tooltip("trend_fun_score:Q", title="Last 5 matches", format=".1f"),
        alt.Tooltip("match_name:N", title="Match"),
        alt.Tooltip("fun_score:Q", title="Fun of this match", format=".1f"),
    ]
    average = (
        alt.Chart(pd.DataFrame({"fun": [50]}))
        .mark_rule(color=GRAY, strokeDash=[4, 4])
        .encode(y=alt.Y("fun:Q", title=None, scale=scale))
    )
    trend = alt.Chart(points)
    # `spell` cuts the line while a club is in another division
    lines = trend.mark_line(strokeWidth=2.5).encode(x=x, y=y, color=color, detail="spell:N")
    targets = trend.mark_circle(size=150, opacity=0).encode(x=x, y=y, tooltip=tooltip)
    names = alt.Chart(labels)
    keys = names.mark_circle(size=90, opacity=1, xOffset=16).encode(x=x, y=label_y, color=color)
    images = (
        names.transform_filter("isValid(datum.logo)")
        .mark_image(width=24, height=24, xOffset=38)
        .encode(x=x, y=label_y, url="logo:N")
    )
    texts = names.mark_text(
        align="left", xOffset=56 if logos else 30, fontSize=13, fontWeight=600, color=GRAY
    ).encode(x=x, y=label_y, text="team:N")
    layers = alt.layer(average, lines, keys, images, texts, targets)
    return _style(layers.properties(height=TREND_HEIGHT))


def _style(chart: alt.LayerChart) -> alt.LayerChart:
    return chart.configure_axis(
        labelColor=GRAY, gridColor=GRAY, gridOpacity=0.2, domain=False, ticks=False
    ).configure_view(stroke=None)


def load_logos(folder: Path = LOGO_FOLDER) -> dict[str, str]:
    """Return the logo of each team as text that a web page can show. No folder, no logo."""
    return {path.stem: _as_web_image(path) for path in sorted(folder.glob("*.png"))}


def _as_web_image(path: Path) -> str:
    """Shrink a logo onto a white square: none is stretched, and dark ones show on a dark page."""
    with Image.open(path) as original:
        logo = original.convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo.thumbnail((LOGO_PIXELS - 8, LOGO_PIXELS - 8))
    square = Image.new("RGBA", (LOGO_PIXELS, LOGO_PIXELS))
    ImageDraw.Draw(square).rounded_rectangle(
        (0, 0, LOGO_PIXELS - 1, LOGO_PIXELS - 1), radius=10, fill="white"
    )
    square.alpha_composite(
        logo, ((LOGO_PIXELS - logo.width) // 2, (LOGO_PIXELS - logo.height) // 2)
    )
    buffer = BytesIO()
    square.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
