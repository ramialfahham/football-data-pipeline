with fx as (select fixture_sk, home_team_name h, away_team_name a, goals_home+goals_away score_goals, goals from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order=12),
ps as (select fixture_sk, sum(goals_total) pg, sum(goals_assists) pa from `football-data-pipeline-gcp.marts.mart_player_fixture_stats` where league_code='BL1' and season_api_year=2026 and round_name like '%12' group by 1)
select h, a, score_goals, ps.pg, ps.pa, array_length(fx.goals) goal_rows, (select string_agg(format('%s %s %d%s', g.side, g.player_name, g.minute_elapsed, if(g.is_own_goal,' OG','')) , '; ') from unnest(fx.goals) g) detail
from fx left join ps using (fixture_sk) order by 1
