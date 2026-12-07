-- mart_competition_season_summary serves the home/draw/away split of a national-team
-- competition-season over the matches played at the home side's ground and leaves it NULL where
-- the season has none. A match counts when its round is played at the teams' home grounds, it
-- was not awarded without being played, and its venue lies in the home team's territory:
-- home_away_matches equals the count of those, and a season with none has home_away_matches,
-- home_wins, home_away_draws and away_wins all NULL. The three results recount those matches by
-- goals, or by the score on the pitch where a played or abandoned match was awarded. A match
-- that passes the first two conditions but whose venue has no territory fails, and so does a
-- finished national-team match whose round declares no venue model: no match falls on neither
-- side.
--
-- Recomputed from fct_fixture, dim_round and dim_team, not from the mart's CTEs.
--
-- Returns a row (= fails) per national-team competition-season where any property does not hold.
{{ config(store_failures = true) }}

with national_matches as (
    select
        f.league_code,
        f.season_api_year,
        r.played_at_home_grounds,
        f.venue_country,
        t.team_country as home_country,
        if(
            f.award_kind in ('played', 'abandoned'),
            sign(f.on_pitch_home - f.on_pitch_away),
            sign(f.goals_home - f.goals_away)
        ) as home_margin_sign,
        coalesce(r.played_at_home_grounds and f.venue_country = t.team_country, false) as at_home_ground
    from {{ ref('fct_fixture') }} as f
    inner join {{ ref('dim_league') }} as l
        on f.league_code = l.league_code
    left join {{ ref('dim_round') }} as r
        on
            f.league_code = r.league_code
            and f.season_api_year = r.season_api_year
            and f.round_name = r.round_name
    left join {{ ref('dim_team') }} as t
        on f.home_team_sk = t.team_sk
    where
        l.entity_type = 'national'
        and f.is_finished
        and f.counts_in_team_totals
        and f.goals_home is not null
        and f.goals_away is not null
        and f.award_kind is distinct from 'not_played'
),

expected as (
    select
        league_code,
        season_api_year,
        countif(at_home_ground) as home_ground_matches,
        countif(at_home_ground and home_margin_sign = 1) as home_ground_wins,
        countif(at_home_ground and home_margin_sign = 0) as home_ground_draws,
        countif(at_home_ground and home_margin_sign = -1) as home_ground_losses,
        countif(played_at_home_grounds and venue_country is null) as no_territory_matches,
        countif(played_at_home_grounds is null) as undeclared_matches
    from national_matches
    group by league_code, season_api_year
)

select
    e.league_code,
    e.season_api_year,
    e.home_ground_matches,
    e.no_territory_matches,
    e.undeclared_matches,
    s.home_away_matches,
    s.home_wins,
    s.home_away_draws,
    s.away_wins
from expected as e
left join {{ ref('mart_competition_season_summary') }} as s
    on
        e.league_code = s.league_code
        and e.season_api_year = s.season_api_year
where
    e.no_territory_matches > 0
    or e.undeclared_matches > 0
    or (
        e.home_ground_matches > 0
        and (
            s.home_away_matches is distinct from e.home_ground_matches
            or s.home_wins is distinct from e.home_ground_wins
            or s.home_away_draws is distinct from e.home_ground_draws
            or s.away_wins is distinct from e.home_ground_losses
        )
    )
    or (
        e.home_ground_matches = 0
        and (
            s.home_away_matches is not null
            or s.home_wins is not null
            or s.home_away_draws is not null
            or s.away_wins is not null
        )
    )
