{#
  Every listed column of the model is never NULL, checked in one scan: one failing row per column
  that holds NULLs, with the count. An entry is a column name, or a `name` and `where` pair for a
  column that must be filled only on the rows the condition holds.
#}
{% test not_null_columns(model, columns) %}
{%- set names = [] -%}
{%- set counts = [] -%}
{%- for entry in columns -%}
    {%- if entry is mapping -%}
        {%- do names.append(entry['name']) -%}
        {%- do counts.append('countif(' ~ entry['name'] ~ ' is null and (' ~ entry['where'] ~ ')) as ' ~ entry['name']) -%}
    {%- else -%}
        {%- do names.append(entry) -%}
        {%- do counts.append('countif(' ~ entry ~ ' is null) as ' ~ entry) -%}
    {%- endif -%}
{%- endfor %}

with null_rows_per_column as (
    select
        {{ counts | join(',\n        ') }}
    from {{ model }}
)

select
    column_name,
    null_rows
from null_rows_per_column
unpivot (null_rows for column_name in ({{ names | join(', ') }}))
where null_rows > 0

{% endtest %}
