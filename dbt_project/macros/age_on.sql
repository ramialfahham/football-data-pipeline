{#
  Whole years from born_on to on_date. A birthday counts as passed once on_date's month and day
  reach it, so a 29 February birthday passes on 1 March in a common year.
#}
{% macro age_on(born_on, on_date) -%}
    (
        date_diff({{ on_date }}, {{ born_on }}, year)
        - if(format_date('%m%d', {{ on_date }}) < format_date('%m%d', {{ born_on }}), 1, 0)
    )
{%- endmacro %}
