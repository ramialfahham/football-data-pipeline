with fx as (select fixture_sk, round_order, home_team_sk, away_team_sk from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select fx.round_order, count(distinct fx.fixture_sk) fixtures, count(distinct s.fixture_sk) fixtures_with_players,
 count(s.player_sk) player_rows, countif(s.has_stat_line) stat_lines, countif(s.is_starter) starters,
 count(distinct if(s.has_stat_line, s.fixture_sk, null)) fixtures_with_stat_lines,
 sum(s.goals_total) goals, sum(s.goals_assists) assists, sum(s.cards_yellow) yellow, sum(s.cards_red) red,
 countif(s.shots_total is not null) shots_rows, countif(s.passes_key is not null) keypass_rows, countif(s.duels_won is not null) duel_rows
from fx left join `football-data-pipeline-gcp.marts.mart_player_fixture_stats` s using (fixture_sk) group by 1 order by 1
