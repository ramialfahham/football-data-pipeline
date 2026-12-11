{#- A date under 13 years before the record was ingested, or 1 January 1970, is the provider's placeholder: empty. -#}
{% macro possible_birth_date(birth_date, ingested_at) -%}
    if(
        {{ birth_date }} > date_sub(date({{ ingested_at }}), interval 13 year)
        or {{ birth_date }} = date '1970-01-01',
        cast(null as date),
        {{ birth_date }}
    )
{%- endmacro %}
