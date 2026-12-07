{#
  age_on, the age rule of mart_player_profile, against hand-computed ages: a birthday on, before
  and after the day, 29 February in common and leap years, and a year boundary.
#}
{{ config(severity = 'error') }}

with cases as (
    select date '2000-06-15' as born_on, date '2025-06-14' as on_date, 24 as expected_age
    union all select date '2000-06-15', date '2025-06-15', 25
    union all select date '2000-06-15', date '2025-06-16', 25
    union all select date '2004-02-29', date '2025-02-28', 20
    union all select date '2004-02-29', date '2025-03-01', 21
    union all select date '2004-02-29', date '2028-02-28', 23
    union all select date '2004-02-29', date '2028-02-29', 24
    union all select date '2000-12-31', date '2001-01-01', 0
    union all select date '2000-01-01', date '2000-12-31', 0
)

select
    born_on,
    on_date,
    expected_age,
    {{ age_on('born_on', 'on_date') }} as computed_age
from cases
where {{ age_on('born_on', 'on_date') }} != expected_age
