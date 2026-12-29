import pandas as pd
import pytest

from ml.features import FEATURES, make_features


def test_only_known_features_are_kept(matches: pd.DataFrame) -> None:
    features = make_features(matches.assign(home_goals=3))
    assert list(features.columns) == FEATURES
    forbidden = {"fun_score", "match_id", "match_label", "match_date", "season_code"}
    assert not forbidden & set(FEATURES)


def test_missing_values_stay_missing(matches: pd.DataFrame) -> None:
    assert make_features(matches)["home_avg_fun_score"].isna().sum() == 6 * 6


def test_one_match_gets_the_same_types_as_many(matches: pd.DataFrame) -> None:
    assert make_features(matches.head(1)).dtypes.equals(make_features(matches).dtypes)


def test_unknown_league_is_refused(matches: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="N1"):
        make_features(matches.assign(league_code="N1"))
