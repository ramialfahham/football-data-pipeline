{#
  Every team metric a surface computes equals its metric_catalogue formula, recomputed here from
  int_legs__team_match and int_legs__team_from_players over the surface's own window, under the
  rules in models/docs/metric_rules.md; a season or page-window surface counts the matches that
  count in the team-season (counts_in_team_season). The formula is read from the seed at run time, so a surface
  that drifts from the catalogue, or a catalogue change the surfaces did not follow, fails here.
  Floats compare at a relative 1e-9. On int_team_season__metrics a team-season whose results
  disagree with the provider's standings (team_seasons_off_standings) expects every value blank.

  One row per disagreeing value (surface, metric, grain, model value, expected value), plus one per
  grain present on one side only.
#}
{{ config(store_failures = true, severity = 'error') }}
-- depends_on: {{ ref('metric_catalogue') }}
-- depends_on: {{ ref('int_legs__team_match') }}
-- depends_on: {{ ref('int_legs__team_from_players') }}
-- depends_on: {{ ref('int_team_momentum_window') }}
-- depends_on: {{ ref('int_team_season__metrics_cumulative') }}
-- depends_on: {{ ref('int_team_season__metrics') }}
-- depends_on: {{ ref('int_team_momentum__metrics') }}
-- depends_on: {{ ref('mart_team_window_metrics') }}
-- depends_on: {{ ref('int_team_window__metrics') }}
-- depends_on: {{ ref('int_team_competition_phase__metrics') }}
-- depends_on: {{ ref('int_team__featured_season') }}
-- depends_on: {{ ref('int_competition_season__club_windows') }}
-- depends_on: {{ ref('int_round_names') }}
-- depends_on: {{ ref('dim_league') }}

{% set surfaces = [
    {'model': 'int_team_season__metrics_cumulative', 'rows': 'season_rows',
     'grain': ['team_sk', 'league_code', 'season_api_year', 'match_number'], 'windowed': true},
    {'model': 'int_team_season__metrics', 'rows': 'season_rows',
     'grain': ['team_sk', 'season_sk'], 'windowed': false, 'off_standings': true},
    {'model': 'int_team_momentum__metrics', 'rows': 'momentum_rows',
     'grain': ['upcoming_fixture_sk', 'team_sk'], 'windowed': false},
    {'model': 'mart_team_window_metrics', 'rows': 'window_mart_rows',
     'grain': ['fixture_sk', 'team_sk'], 'windowed': false},
    {'model': 'int_team_window__metrics', 'rows': 'team_window_rows',
     'grain': ['team_sk', 'window_type'], 'windowed': false},
    {'model': 'int_team_competition_phase__metrics', 'rows': 'phase_rows',
     'grain': ['team_sk', 'season_sk'], 'windowed': false},
] %}
{% set forfeit_counted = ['points_won', 'goals', 'goals_against'] %}
{% set member_floor = 100 %}
{% set checks = [] %}

{% if execute %}
    {% set seed = run_query(
        "select metric_id, numerator_expr, denominator_expr from " ~ ref('metric_catalogue')
        ~ " where entity = 'team' and computation_kind = 'expression'"
        ~ " and base_relation in ('int_legs__team_match', 'int_legs__team_from_players') order by metric_id"
    ) %}
    {% for s in surfaces %}
        {% set columns = [] %}
        {% for c in adapter.get_columns_in_relation(ref(s.model)) %}
            {% do columns.append(c.name | lower) %}
        {% endfor %}
        {% set over = ' over w' if s.windowed else '' %}
        {% set metrics = [] %}
        {% for row in seed.rows %}
            {% set metric = row[0] | string | trim | lower %}
            {% if metric in columns %}
                {% set counted = 'true' if metric in forfeit_counted else 'not is_awarded_result' %}
                {% set parts = [] %}
                {% for expr in [row[1], row[2]] %}
                    {% set e = (expr | string | trim) if expr is not none else '' %}
                    {% if e %}
                        {% set gated = modules.re.sub(
                            '\\b(sum|countif)\\(([^()]*)\\)',
                            'case when countif(' ~ counted ~ ' and (\\2) is null)' ~ over
                            ~ ' > 0 then null else \\1(case when ' ~ counted ~ ' then \\2 end)' ~ over ~ ' end',
                            e | replace('count(*)', '__matches__')
                        ) %}
                        {% do parts.append(gated | replace('__matches__', 'countif(' ~ counted ~ ')' ~ over)) %}
                    {% endif %}
                {% endfor %}
                {% set expected = parts[0] if parts | length == 1 else 'safe_divide(' ~ parts[0] ~ ', ' ~ parts[1] ~ ')' %}
                {% do metrics.append({'metric': metric, 'expected': expected}) %}
            {% endif %}
        {% endfor %}
        {% do checks.append({'surface': s, 'metrics': metrics}) %}
    {% endfor %}
    {% set total = checks | map(attribute='metrics') | map('length') | sum %}
    {% if total < member_floor %}
        {{ exceptions.raise_compiler_error(
            "the formula recompute built " ~ total ~ " surface metrics (floor " ~ member_floor
            ~ "): the seed read or the surface columns stopped matching, and a check over nothing passes silently"
        ) }}
    {% endif %}
{% endif %}

with leg_counts as (
    {{ team_season_counts_from_legs(ref('int_legs__team_match')) }}
),

-- a team-season whose results disagree with the provider's standings is withheld, so its
-- whole-season values must be blank; derived from the legs and fct_standings, never from the flag
off_standings_seasons as (
    select distinct
        team_sk,
        season_sk
    from (
        {{ team_seasons_off_standings('leg_counts', ref('fct_standings'), ref('fct_standings_points_adjustment')) }}
    )
),

legs as (
    select
        tm.*,
        tp.passes_key,
        tp.tackles,
        tp.interceptions,
        tp.blocks,
        tp.duels,
        tp.duels_won,
        tp.dribbles,
        tp.dribbles_success
    from {{ ref('int_legs__team_match') }} as tm
    left join {{ ref('int_legs__team_from_players') }} as tp
        on tm.fixture_sk = tp.fixture_sk and tm.team_sk = tp.team_sk
),

season_rows as (
    select
        *,
        row_number() over (
            partition by team_sk, league_code, season_api_year
            order by kickoff_datetime asc, fixture_sk asc
        ) as match_number
    from legs
    where counts_in_team_season
),

momentum_rows as (
    select
        w.upcoming_fixture_sk,
        legs.*
    from {{ ref('int_team_momentum_window') }} as w
    inner join legs
        on w.leg_fixture_sk = legs.fixture_sk and w.team_sk = legs.team_sk
    where w.upcoming_fixture_sk is not null
),

window_mart_rows as (
    select
        upcoming_fixture_sk as fixture_sk,
        * except (upcoming_fixture_sk, fixture_sk)
    from momentum_rows
),

team_window_rows as (
    select
        w.window_type,
        legs.*
    from {{ ref('int_team__featured_season') }} as f
    inner join {{ ref('int_competition_season__club_windows') }} as w
        on f.featured_season_sk = w.anchor_season_sk
    inner join legs
        on f.team_sk = legs.team_sk and w.season_sk = legs.season_sk and legs.counts_in_team_season
),

phase_rows as (
    select legs.*
    from legs
    inner join {{ ref('dim_league') }} as c
        on legs.league_code = c.league_code
    inner join {{ ref('int_round_names') }} as r
        on
            legs.league_code = r.league_code
            and legs.season_api_year = r.season_api_year
            and legs.round_name = r.round_name
    where
        c.entity_type = 'club'
        and c.competition_type not in ('domestic_league', 'domestic_cup')
        and r.round_stage_kind = 'table'
),

{% for check in checks %}
{% set s = check.surface %}
{{ s.model }}__expected as (
    select
        {% for key in s.grain %}{{ key }},{% endfor %}
        {% for m in check.metrics %}
        {{ m.expected }} as {{ m.metric }}{% if not loop.last %},{% endif %}
        {% endfor %}
    from {{ s.rows }}
    {% if s.windowed %}
    window w as (
        partition by team_sk, league_code, season_api_year
        order by kickoff_datetime asc, fixture_sk asc
        rows between unbounded preceding and current row
    )
    {% else %}
    group by {{ s.grain | join(', ') }}
    {% endif %}
),

{{ s.model }}__compared as (
    select
        '{{ s.model }}' as surface,
        to_json_string(struct(
            {% for key in s.grain %}coalesce(e.{{ key }}, m.{{ key }}) as {{ key }}{% if not loop.last %}, {% endif %}{% endfor %}
        )) as grain,
        m.{{ s.grain[0] }} is not null as in_model,
        e.{{ s.grain[0] }} is not null as in_expected,
        [
            {% for m in check.metrics %}
            struct(
                '{{ m.metric }}' as metric_id,
                cast(m.{{ m.metric }} as float64) as model_value,
                {% if s.off_standings %}if(d.team_sk is not null, null, cast(e.{{ m.metric }} as float64)){% else %}cast(e.{{ m.metric }} as float64){% endif %} as expected_value
            ){% if not loop.last %},{% endif %}
            {% endfor %}
        ] as metric_values
    from {{ s.model }}__expected as e
    full outer join {{ ref(s.model) }} as m
        on {% for key in s.grain %}e.{{ key }} = m.{{ key }}{% if not loop.last %} and {% endif %}{% endfor %}
    {% if s.off_standings %}
    left join off_standings_seasons as d
        on coalesce(e.team_sk, m.team_sk) = d.team_sk and coalesce(e.season_sk, m.season_sk) = d.season_sk
    {% endif %}
){% if not loop.last %},{% endif %}
{% endfor %}

{% for check in checks %}
select
    surface,
    if(in_model and in_expected, v.metric_id, 'grain on one side only') as metric_id,
    grain,
    v.model_value,
    v.expected_value
from {{ check.surface.model }}__compared, unnest(metric_values) as v
where
    not (in_model and in_expected)
    or (v.model_value is null) != (v.expected_value is null)
    or abs(v.model_value - v.expected_value) > 1e-9 * greatest(1, abs(v.expected_value))
{% if not loop.last %}
union all
{% endif %}
{% endfor %}
