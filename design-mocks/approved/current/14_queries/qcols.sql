select table_name, string_agg(column_name, ', ' order by ordinal_position) cols
from `football-data-pipeline-gcp.marts.INFORMATION_SCHEMA.COLUMNS`
where table_name in ('mart_matchday_insights','mart_fixture_standing_context','mart_next_matchday','mart_head_to_head','mart_player_fixture_stats','mart_team_fixtures','mart_match_days','mart_standings','mart_competition_fixtures')
group by 1 order by 1
