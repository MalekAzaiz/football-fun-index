-- No leakage: a new column must be added here on purpose, after checking that it is known
-- before kickoff. Goals or shots of the match itself would fail this test.
{%- set allowed = [
    'match_id', 'match_label', 'season_code', 'match_date', 'league_code',
    'home_win_probability', 'draw_probability', 'away_win_probability',
    'over_2_5_goals_probability', 'fun_score'
] -%}
{%- for side in ['home', 'away'] -%}
    {%- for feature in [
        'form_matches', 'avg_goals_scored', 'avg_goals_conceded',
        'avg_shots_on_target_for', 'avg_shots_on_target_against', 'avg_fun_score'
    ] -%}
        {%- do allowed.append(side ~ '_' ~ feature) -%}
    {%- endfor -%}
{%- endfor -%}
{%- set relation = ref('ml_training_set') -%}
{%- set unexpected = [] -%}
{%- if execute -%}
    {%- for column in adapter.get_columns_in_relation(relation) -%}
        {%- if column.name not in allowed -%}
            {%- do unexpected.append(column.name) -%}
        {%- endif -%}
    {%- endfor -%}
{%- endif %}
{% for name in unexpected %}
select '{{ name }}' as unexpected_column
union all
{% endfor %}
select 'none' as unexpected_column from (select 1 as one) as nothing where one = 0
