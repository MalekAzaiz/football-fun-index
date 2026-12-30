{# Shared by results and fixtures: a match keeps its id once it is played. #}
{% macro football_data_match_id() -%}
    md5(concat_ws('|', season_code, league_code, HomeTeam, AwayTeam))
{%- endmacro %}

{% macro football_data_match_label() -%}
    concat(
        '20', left(season_code, 2), '/', right(season_code, 2), ' ',
        league_code, ' · ', HomeTeam, ' v ', AwayTeam
    )
{%- endmacro %}

{% macro football_data_league_name() -%}
    case league_code
        when 'E0' then 'Premier League'
        when 'SP1' then 'La Liga'
        when 'D1' then 'Bundesliga'
        when 'I1' then 'Serie A'
        when 'F1' then 'Ligue 1'
    end
{%- endmacro %}
