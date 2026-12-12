with fx as (select fixture_sk, round_order, home_team_sk, away_team_sk from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select fx.round_order, count(*) fixtures, countif(h.total_meetings>0) with_meetings, countif(h.total_meetings>=5) five_plus,
 min(h.total_meetings) min_m, max(h.total_meetings) max_m, countif(h.recent_meetings is not null) recent
from fx left join `football-data-pipeline-gcp.marts.mart_head_to_head` h on h.team_sk=fx.home_team_sk and h.opponent_team_sk=fx.away_team_sk group by 1 order by 1
