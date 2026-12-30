-- Every average has a percentile between 0 and 100, and a missing average has none.
{% for side in ['home', 'away'] %}
{% for average in [
    'goals_scored', 'goals_conceded', 'shots_on_target_for', 'shots_on_target_against',
    'fun_score',
] %}
select match_id, '{{ side }}_{{ average }}' as problem
from {{ ref('fct_match_preview') }}
where
    ({{ side }}_avg_{{ average }} is null) <> ({{ side }}_{{ average }}_percentile is null)
    or {{ side }}_{{ average }}_percentile not between 0 and 100
{% if not loop.last %}union all{% endif %}
{% endfor %}
{% if not loop.last %}union all{% endif %}
{% endfor %}
