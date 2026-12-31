{# What DuckDB and BigQuery write differently (ADR 0013). Everything else in the models is SQL
   that both understand. #}

{# The odds columns have names such as "Avg>2.5", which BigQuery refuses: the loader renames them.
   Quoted, because one column is called AS. #}
{% macro raw_column(name) -%}
    {{ adapter.dispatch('raw_column')(name) }}
{%- endmacro %}

{% macro duckdb__raw_column(name) -%}
    "{{ name }}"
{%- endmacro %}

{% macro bigquery__raw_column(name) -%}
    `{{ name | replace('>2.5', '_over_2_5') | replace('<2.5', '_under_2_5') }}`
{%- endmacro %}

{# The part of `text` inside the only group of `pattern`. #}
{% macro extract_group(text, pattern) -%}
    {{ adapter.dispatch('extract_group')(text, pattern) }}
{%- endmacro %}

{% macro duckdb__extract_group(text, pattern) -%}
    regexp_extract({{ text }}, '{{ pattern }}', 1)
{%- endmacro %}

{% macro bigquery__extract_group(text, pattern) -%}
    regexp_extract({{ text }}, r'{{ pattern }}')
{%- endmacro %}

{% macro parse_day(text, format) -%}
    {{ adapter.dispatch('parse_day')(text, format) }}
{%- endmacro %}

{% macro duckdb__parse_day(text, format) -%}
    cast(strptime({{ text }}, '{{ format }}') as date)
{%- endmacro %}

{% macro bigquery__parse_day(text, format) -%}
    parse_date('{{ format }}', {{ text }})
{%- endmacro %}

{% macro parse_utc(text, format) -%}
    {{ adapter.dispatch('parse_utc')(text, format) }}
{%- endmacro %}

{% macro duckdb__parse_utc(text, format) -%}
    strptime({{ text }}, '{{ format }}')
{%- endmacro %}

{% macro bigquery__parse_utc(text, format) -%}
    parse_timestamp('{{ format }}', {{ text }})
{%- endmacro %}

{% macro parse_hour(text) -%}
    {{ adapter.dispatch('parse_hour')(text) }}
{%- endmacro %}

{% macro duckdb__parse_hour(text) -%}
    cast({{ text }} as time)
{%- endmacro %}

{% macro bigquery__parse_hour(text) -%}
    parse_time('%H:%M', {{ text }})
{%- endmacro %}

{# dbt.type_float() is only 32 bits on DuckDB. #}
{% macro type_double() -%}
    {{ adapter.dispatch('type_double')() }}
{%- endmacro %}

{% macro duckdb__type_double() -%}double{%- endmacro %}

{% macro bigquery__type_double() -%}float64{%- endmacro %}
