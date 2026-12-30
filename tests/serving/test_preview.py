"""What was known before a match, ready to draw."""

import re
from pathlib import Path

import pandas as pd
import pytest

from serving.dashboard.charts import chances_bar, form_bars
from serving.dashboard.data import load_previews
from serving.dashboard.preview import compare_form, result_chances, warn_short_form


@pytest.fixture
def previews(warehouse: Path) -> pd.DataFrame:
    return load_previews(warehouse)


def of(form: pd.DataFrame, side: str) -> pd.DataFrame:
    return form[form["side"] == side].set_index("number")


def test_each_team_gets_its_own_numbers(previews: pd.DataFrame) -> None:
    form = compare_form(previews.loc["villa"], "Aston Villa", "Liverpool")
    home, away = of(form, "home"), of(form, "away")
    assert set(home["team"]) == {"Aston Villa"}
    assert list(home["average"]) == ["3.0", "0.8", "5.6", "3.2", "52.5"]
    assert list(home["percentile"]) == [97.8, 16.0, 82.4, 18.0, 59.3]
    assert list(away["average"]) == ["1.0", "1.2", "6.0", "4.6", "45.8"]
    assert list(away["percentile"]) == [28.8, 41.0, 88.0, 60.0, 40.1]
    assert list(home["rank"]) == ["98%", "16%", "82%", "18%", "59%"]
    assert home.loc["Goals scored", "meaning"] == "higher than about 98% of teams"


def test_team_without_form_has_no_bar(previews: pd.DataFrame) -> None:
    home = of(compare_form(previews.loc["spurs"], "Tottenham", "Chelsea"), "home")
    assert set(home["average"]) == {"-"}
    assert set(home["percentile"]) == {0.0}
    assert set(home["rank"]) == {""}
    assert set(home["meaning"]) == {"no earlier match"}


def test_warning_only_for_short_form(previews: pd.DataFrame) -> None:
    assert warn_short_form(previews.loc["levante"], "Levante", "Barcelona") is None
    warning = warn_short_form(previews.loc["villa"], "Aston Villa", "Liverpool")
    assert warning is not None
    assert "(Liverpool: 4 of 5)" in warning


def test_chances(previews: pd.DataFrame) -> None:
    chances = result_chances(previews.loc["villa"], "Aston Villa", "Liverpool")
    assert chances is not None
    assert list(chances["result"]) == ["Aston Villa", "Draw", "Liverpool"]
    assert list(chances["chance"]) == [0.372, 0.248, 0.380]
    assert result_chances(previews.loc["spurs"], "Tottenham", "Chelsea") is None


def test_home_bars_grow_left_and_away_bars_right(previews: pd.DataFrame) -> None:
    html = form_bars(compare_form(previews.loc["villa"], "Aston Villa", "Liverpool"))
    assert "right:0;height:100%;width:97.8%;background:#3987e5" in html
    assert "left:0;height:100%;width:28.8%;background:#d95926" in html


def test_average_is_next_to_its_name_and_percentile_at_the_end(previews: pd.DataFrame) -> None:
    html = form_bars(compare_form(previews.loc["villa"], "Aston Villa", "Liverpool"))
    texts = [text for text in re.split(r"<[^>]*>", html) if text.strip()]
    first = texts.index("98%")
    assert texts[first : first + 5] == ["98%", "3.0", "Goals scored", "1.0", "29%"]


def test_names_cannot_break_the_page(previews: pd.DataFrame) -> None:
    form = form_bars(compare_form(previews.loc["villa"], '<b>"A"', "B"))
    chances = result_chances(previews.loc["villa"], '<b>"A"', "B")
    assert chances is not None
    for html in (form, chances_bar(chances)):
        assert "&lt;b&gt;&quot;A&quot;" in html
        assert '<b>"A"' not in html
