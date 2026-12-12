with fx as (select fixture_sk from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order=12)
select s.fixture_sk, s.player_sk, s.player_name, s.team_name, s.team_sk, s.opponent_name, s.position_code, s.minutes_played,
 s.goals_total, s.goals_assists, s.cards_yellow, s.cards_red, s.penalty_scored, s.is_starter
from fx join `football-data-pipeline-gcp.marts.mart_player_fixture_stats` s using (fixture_sk)
where coalesce(s.goals_total,0)+coalesce(s.goals_assists,0)>0 or coalesce(s.cards_yellow,0)+coalesce(s.cards_red,0)>0
