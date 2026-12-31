{# Percentile (0-100) of `value` among the reference matches (ADR 0004).

   100 x (reference matches below + (reference matches equal + 1) / 2) / reference matches,
   at most 100. Every row gets a percentile, but only rows where `is_reference` is true are
   counted: new matches never move old scores. #}
{% macro reference_percentile(value, is_reference='is_reference') -%}
    least(
        100.0,
        100.0 * (
            -- below or equal, minus equal = below
            sum(case when {{ is_reference }} then 1 else 0 end) over (
                order by {{ value }} range between unbounded preceding and current row
            )
            - {{ _reference_equal(value, is_reference) }}
            + ({{ _reference_equal(value, is_reference) }} + 1) / 2.0
        ) / sum(case when {{ is_reference }} then 1 else 0 end) over ()
    )
{%- endmacro %}

{# Reference matches with the same value. Not `partition by`: BigQuery refuses it on decimals. #}
{% macro _reference_equal(value, is_reference) -%}
    sum(case when {{ is_reference }} then 1 else 0 end) over (
                order by {{ value }} range between current row and current row
            )
{%- endmacro %}
