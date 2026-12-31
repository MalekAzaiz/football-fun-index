-- The dashboard shows the very numbers the model uses, for every past and upcoming match.
-- Percentiles are left out: they are only for display.
{% set columns = [] %}
{% for column in adapter.get_columns_in_relation(ref('fct_match_preview')) %}
{% if not column.name.endswith('_percentile') %}{% do columns.append(column.name) %}{% endif %}
{% endfor %}
{% set columns = columns | join(', ') %}

(
    select {{ columns }} from {{ ref('ml_training_set') }}
    union all
    select {{ columns }} from {{ ref('ml_upcoming_matches') }}
)
except distinct
select {{ columns }} from {{ ref('fct_match_preview') }}
