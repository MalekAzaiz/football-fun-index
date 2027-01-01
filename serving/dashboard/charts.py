"""Draw the form of two teams, and the chances of each result, as HTML bars.

HTML rather than Altair: the text takes the color of the page, light or dark. Streamlit can
report the wrong theme when a page opens, which would hide the text of an Altair chart.
"""

from html import escape

import pandas as pd

# Checked for colour blindness and contrast, on light and dark pages. Not green and red:
# conceding many goals is bad for a team, but can be fun to watch.
COLORS = {"home": "#3987e5", "draw": "#8c8c8c", "away": "#d95926"}
TRACK = "rgba(140, 140, 140, 0.25)"
SMALL = "font-size:0.875rem"
# A thin line at 50, white on a dark page and black on a light one
MIDDLE = (
    '<div style="position:absolute;left:50%;top:-3px;bottom:-3px;'
    'border-left:1px solid currentColor"></div>'
)


def form_bars(form: pd.DataFrame) -> str:
    """Draw one line per number: the home bar grows to the left, the away bar to the right.

    The averages are in the middle, next to their name. The bar and the figure at its end are
    the percentile. `form` comes from `compare_form`.
    """
    teams = form.drop_duplicates("side").set_index("side")["team"]
    lines = [_labels([("home", teams["home"]), ("away", teams["away"])])]
    for number, pair in form.groupby("number", sort=False):
        home, away = (pair[pair["side"] == side].iloc[0] for side in ("home", "away"))
        lines.append(
            '<div style="display:grid;align-items:center;gap:0.4rem;margin-top:0.6rem;'
            "grid-template-columns:"
            '2.25rem 1fr 2.1rem minmax(6rem, 0.9fr) 2.1rem 1fr 2.25rem">'
            f'<span style="{SMALL};text-align:right">{home["rank"]}</span>{_bar(home)}'
            f'<b style="text-align:right">{home["average"]}</b>'
            f'<span style="{SMALL};text-align:center">{escape(number)}</span>'
            f"<b>{away['average']}</b>"
            f'{_bar(away)}<span style="{SMALL}">{away["rank"]}</span></div>'
        )
    return "".join(lines)


def chances_bar(chances: pd.DataFrame) -> str:
    """Draw the chances of each result as one bar split in three."""
    results = list(chances.itertuples())
    parts = "".join(
        f'<div title="{escape(row.result)}: {row.chance:.0%}" '
        f'style="width:{row.chance:.1%};background:{COLORS[row.side]}"></div>'
        for row in results
    )
    return (
        _labels([(row.side, f"{row.result} {row.chance:.0%}") for row in results])
        + '<div style="display:flex;gap:2px;height:1rem;margin-top:0.5rem;'
        f'border-radius:4px;overflow:hidden">{parts}</div>'
    )


def score_bar(score: int) -> str:
    """Draw a score from 0 to 100, with a line at 50."""
    return (
        f'<div style="position:relative;height:0.5rem;background:{TRACK}">'
        f'<div style="height:100%;width:{score}%;background:{COLORS["home"]}"></div>'
        f"{MIDDLE}</div>"
    )


def _bar(row: pd.Series) -> str:
    """Draw one bar on its track, with a line in the middle, and explain it on hover."""
    start = "right" if row["side"] == "home" else "left"
    return (
        f'<div title="{escape(row["team"])}: {row["meaning"]}" '
        f'style="position:relative;height:0.8rem;background:{TRACK}">'
        f'<div style="position:absolute;{start}:0;height:100%;width:{row["percentile"]:.1f}%;'
        f'background:{COLORS[row["side"]]}"></div>'
        f"{MIDDLE}</div>"
    )


def _labels(labels: list[tuple[str, str]]) -> str:
    """Write labels from left to right, each after a square of its colour."""
    items = "".join(
        f'<span><span style="color:{COLORS[side]}">&#9632;</span> {escape(label)}</span>'
        for side, label in labels
    )
    return f'<div style="display:flex;justify-content:space-between;gap:1rem">{items}</div>'
