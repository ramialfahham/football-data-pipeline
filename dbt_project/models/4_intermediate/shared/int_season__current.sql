{#
  The seasons the build date falls in, one row: the split-year season (it starts on 1 July, so
  it is the year of the date six months back), the calendar-year season, and the start of the
  national-team window, 1 July of last split-year season.
#}

select
    extract(year from date_sub(current_date(), interval 6 month)) as split_year_season,
    extract(year from current_date()) as calendar_year_season,
    date(extract(year from date_sub(current_date(), interval 6 month)) - 1, 7, 1)
        as national_window_start_date
