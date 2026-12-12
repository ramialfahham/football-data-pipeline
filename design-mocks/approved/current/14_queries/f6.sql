select count(*) teams, min(played) min_played, max(played) max_played, countif(form is not null) form, string_agg(distinct table_kind) kinds, string_agg(distinct coalesce(group_name,'-')) grp
from `football-data-pipeline-gcp.marts.mart_standings` where league_code='BL1' and season_api_year=2026
