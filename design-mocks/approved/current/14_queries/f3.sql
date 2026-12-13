with fx as (select fixture_sk, round_order, home_team_sk, away_team_sk from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select fx.round_order, count(i.fixture_sk) rows_, countif(i.home_league_rank is not null and i.away_league_rank is not null) ranks,
 countif(i.home_goals_per_match_recent is not null and i.away_goals_per_match_recent is not null) goals_recent,
 countif(i.home_shots_per_match_recent is not null and i.away_shots_per_match_recent is not null) shots_recent,
 countif(i.home_passes_accuracy_pct_recent is not null and i.away_passes_accuracy_pct_recent is not null) pass_acc,
 countif(i.home_form_games_played>0 and i.away_form_games_played>0) form,
 min(least(i.home_form_games_played,i.away_form_games_played)) min_form_games
from fx left join `football-data-pipeline-gcp.marts.mart_matchday_insights` i using (fixture_sk) group by 1 order by 1
