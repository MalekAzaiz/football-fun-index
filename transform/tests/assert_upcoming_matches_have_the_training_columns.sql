-- The model predicts on what it learned from: same columns, same order, only the label missing.
{%- set training_set = ref('ml_training_set') -%}
{%- set upcoming_matches = ref('ml_upcoming_matches') -%}
{%- set training = [] -%}
{%- set upcoming = [] -%}
{%- if execute -%}
    {%- for column in adapter.get_columns_in_relation(training_set) -%}
        {%- if column.name != 'fun_score' -%}
            {%- do training.append(column.name ~ ' ' ~ column.dtype) -%}
        {%- endif -%}
    {%- endfor -%}
    {%- for column in adapter.get_columns_in_relation(upcoming_matches) -%}
        {%- do upcoming.append(column.name ~ ' ' ~ column.dtype) -%}
    {%- endfor -%}
{%- endif %}
select 'columns differ' as problem
from (select 1 as one) as one_row
where '{{ training | join(", ") }}' <> '{{ upcoming | join(", ") }}'
