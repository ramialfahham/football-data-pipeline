{#
    One row per competition — the SINGLE source for the competitions page (#54, #62 step 3).
    Before this, that page would have read four things to render one row: the registry YAML,
    the competition types, the confederations and dim_league. content_architecture.md §1 forbids
    that, and #62 is the fix.

    ORDERING. This mart carries the ordering INPUTS as facts and does not pre-bake the answer.
    The page spec declares the ORDER BY (sorting is arrangement, not a fact a visitor reads).
    The rule is:

        has an upcoming fixture       -- the 20 dormant competitions cannot compete on proximity
        days until next kickoff       -- BUCKETED BY CALENDAR DAY, not by timestamp
        region_rank                   -- the judgement, and the only hand-set input
        next_kickoff_datetime         -- deterministic tiebreak inside a day
        league_code                   -- full determinism

    and for competitions with nothing upcoming: last_kickoff_datetime descending, most recently
    played first. Bucketing by day is deliberate: the raw clock would rank the Eredivisie above
    the Premier League on a shared matchday for kicking off at 10:15 instead of 19:00.

    The registry's `sort_order` is deliberately ABSENT — it is obsolete. Its last consumer on the
    site was the home page's browse block, since dropped; it now feeds only
    `build_nav()`/`nav.json`, an export target with no frontend consumer. Either way it is not
    this model's ordering basis, and this model does not remove it.

    LABELS. English name AND i18n key, never a translated string.
    region_label_i18n_key is NULL when the region is a country, because a country name is an
    entity name rather than chrome.
#}

with import_dim_region as (
    select * from {{ ref('dim_region') }}
),

import_dim_league as (
    select * from {{ ref('dim_league') }}
),

import_dim_competition_season as (
    select * from {{ ref('dim_competition_season') }}
),

import_fct_fixture as (
    select * from {{ ref('fct_fixture') }}
),

import_mart_next_matchday as (
    select * from {{ ref('mart_next_matchday') }}
),

-- The competition's current round: the one round its next matchday is in.
current_round as (
    select
        league_code,
        {{ one_value('round_label_i18n_key') }} as current_round_label_i18n_key,
        {{ one_value('round_number') }} as current_round_number,
        {{ one_value('round_letter') }} as current_round_letter
    from import_mart_next_matchday
    group by league_code
),

-- Kickoff proximity, per competition. Split rather than conditionally aggregated so each side
-- keeps its own grain: the next fixture ahead of now, and the last one behind it.
next_fixture as (
    select
        league_code,
        min(kickoff_datetime) as next_kickoff_datetime
    from import_fct_fixture
    where is_upcoming
    group by league_code
),

last_fixture as (
    select
        league_code,
        max(kickoff_datetime) as last_kickoff_datetime
    from import_fct_fixture
    where is_finished
    group by league_code
),

latest_season as (
    select
        league_code,
        tier
    from import_dim_competition_season
    qualify row_number() over (partition by league_code order by season_api_year desc) = 1
),

-- The season the competition's page shows: its latest season with a fixture.
latest_fixture_season as (
    select
        league_code,
        max(season_api_year) as season_api_year
    from import_fct_fixture
    group by league_code
),

shown_season as (
    select
        seasons.league_code,
        seasons.season_label
    from import_dim_competition_season as seasons
    inner join latest_fixture_season
        on
            seasons.league_code = latest_fixture_season.league_code
            and seasons.season_api_year = latest_fixture_season.season_api_year
),

-- A blank display_group means "not browsable" and the seed uses it deliberately for the three
-- friendly types (#54 note 3). Excluded here rather than given a heading. Today this removes
-- ZERO rows -- no registry competition carries a friendly type -- but the rule is the seed's,
-- not this model's, and encoding it here keeps the page correct the day one is onboarded.
browsable as (
    select
        leagues.league_code,
        leagues.competition_type,
        leagues.slug,
        leagues.confederation,
        leagues.entity_type,
        leagues.league_name,
        leagues.league_logo_url,
        leagues.league_country,
        leagues.competition_type_label_en as category_label_en,
        leagues.competition_type_label_i18n_key as category_label_i18n_key
    from import_dim_league as leagues
    where
        leagues.display_group is not null
        and trim(leagues.display_group) != ''
)

select
    browsable.league_code,
    browsable.competition_type,
    browsable.entity_type,
    browsable.slug,
    browsable.category_label_en,
    browsable.category_label_i18n_key,
    browsable.confederation,
    latest_season.tier,
    confed.region_rank,
    browsable.league_name as competition_name,
    browsable.league_logo_url as logo_url,
    next_fixture.next_kickoff_datetime,
    last_fixture.last_kickoff_datetime,
    shown_season.season_label,
    current_round.current_round_label_i18n_key,
    current_round.current_round_number,
    current_round.current_round_letter,

    -- The region sub-line resolves HERE, so the page never sees the branch (#54 note 4).
    -- Which relationship is populated IS the answer (#69 step 5): league_country is NULL for
    -- every international/continental competition (the base layer turns the provider's 'World'
    -- sentinel into NULL, never a corrected string), so testing it directly replaces the
    -- competition_types.single_country flag that was considered and rejected -- there is no
    -- second taxonomy statement to keep in sync with the FK.
    coalesce(browsable.league_country, confed.region_name) as region_label_en,
    case
        when browsable.league_country is null then confed.region_name_i18n_key
    end as region_label_i18n_key
from browsable
left join import_dim_region as confed
    on browsable.confederation = confed.region_key
left join next_fixture
    on browsable.league_code = next_fixture.league_code
left join last_fixture
    on browsable.league_code = last_fixture.league_code
left join current_round
    on browsable.league_code = current_round.league_code
left join latest_season
    on browsable.league_code = latest_season.league_code
left join shown_season
    on browsable.league_code = shown_season.league_code
