select round_order, count(*) n, countif(is_played) played,
 countif(array_length(goals)>0) with_goal_rows,
 countif(is_played and array_length(goals)=coalesce(goals_home,0)+coalesce(goals_away,0)) goals_rows_match_score,
 countif(is_played and coalesce(goals_home,0)+coalesce(goals_away,0)=0) nil_nil,
 countif((select count(*) from unnest(goals) g where g.minute_elapsed is not null)=array_length(goals) and array_length(goals)>0) all_minutes,
 countif(venue_name is not null) venue, countif(halftime_home is not null) ht,
 string_agg(distinct lineup_state) lineup_states, string_agg(distinct goal_data_state) goal_states,
 countif(is_match_that_matters) matters
from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13) group by 1 order by 1
