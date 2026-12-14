{#
  A fixture's zone is its venue's (its venue_country_corrections row's, by fixture, else by venue
  name and city, else its venue id's); in a round played at the teams' home grounds, else its club
  home team's ground's; else its competition country's, else UTC; its local kick-off is
  its UTC kick-off on that zone's clock; a fixture with no zone is labelled UTC. Returns the
  fixtures that break any of the three.
#}

with fixtures as (
    select
        fixture_sk,
        venue_api_id,
        venue_name_snapshot,
        venue_city_snapshot,
        league_code,
        season_api_year,
        round_name,
        home_team_sk,
        kickoff_datetime,
        kickoff_time_zone,
        kickoff_local,
        kickoff_zone_label
    from {{ ref('fct_fixture') }}
),

expected as (
    select
        fixtures.*,
        coalesce(
            fixture_corrections.time_zone,
            named_corrections.time_zone,
            venues.time_zone,
            if(rounds.played_at_home_grounds and not home_teams.is_national_team, home_grounds.time_zone, null),
            countries.time_zone
        ) as served_zone
    from fixtures
    left join {{ ref('venue_country_corrections') }} as fixture_corrections
        on fixtures.fixture_sk = fixture_corrections.fixture_id
    left join {{ ref('venue_country_corrections') }} as named_corrections
        on
            named_corrections.fixture_id is null
            and named_corrections.venue_api_id is null
            and coalesce(fixtures.venue_name_snapshot, '') = coalesce(named_corrections.venue_name, '')
            and coalesce(fixtures.venue_city_snapshot, '') = coalesce(named_corrections.venue_city, '')
    left join {{ ref('dim_venue') }} as venues
        on
            fixtures.venue_api_id = venues.venue_api_id
            and fixtures.venue_api_id != '0'
    left join {{ ref('dim_round') }} as rounds
        on
            fixtures.league_code = rounds.league_code
            and fixtures.season_api_year = rounds.season_api_year
            and fixtures.round_name = rounds.round_name
    left join {{ ref('dim_team') }} as home_teams
        on fixtures.home_team_sk = home_teams.team_sk
    left join {{ ref('dim_venue') }} as home_grounds
        on home_teams.venue_api_id = home_grounds.venue_api_id
    left join {{ ref('dim_league') }} as leagues
        on fixtures.league_code = leagues.league_code
    left join {{ ref('dim_country') }} as countries
        on leagues.league_country = countries.country_name
)

select *
from expected
where
    kickoff_time_zone != coalesce(served_zone, 'UTC')
    or kickoff_local != datetime(kickoff_datetime, kickoff_time_zone)
    or (served_zone is null and kickoff_zone_label != 'UTC')
