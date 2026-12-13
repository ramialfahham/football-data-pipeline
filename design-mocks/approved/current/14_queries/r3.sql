with fx as (select * from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select fx.fixture_sk, h.total_meetings, h.wins, h.draws, h.losses, h.goals_for, h.goals_against, h.meetings_last5, h.wins_last5, h.draws_last5, h.losses_last5,
 cast(h.last_meeting_at as string) last_meeting_at, h.last_meeting_league_code, h.last_meeting_goals_for, h.last_meeting_goals_against, h.last_meeting_result, to_json_string(h.recent_meetings) recent
from fx join `football-data-pipeline-gcp.marts.mart_head_to_head` h on h.team_sk=fx.home_team_sk and h.opponent_team_sk=fx.away_team_sk where fx.round_order=13
