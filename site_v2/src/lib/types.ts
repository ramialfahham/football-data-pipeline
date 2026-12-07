// Types for the fixture payload (scripts/export_site_data.py :: shape_fixture_payload).
// Mirrors the served shape; the frontend reads these, never reshapes facts.

// The catalogue's `format` values, reused rather than restated: a served format that did not match
// what `formatValue` accepts would be a runtime surprise the compiler could have caught (#41).
import type { SingleFormat } from "./format";
import type { Direction } from "./bars";

/** One Form comparison row as `src/data/metric_rows.json` serves it from the catalogue. */
export interface ServedMetricRow {
  metric_id: string;          // the key on w1 / w2
  label_i18n_key: string;
  metric_group: string;
  metric_order: number;
  direction: Direction;
  format: SingleFormat;
  per_match: boolean;
  is_key_metric: boolean;     // one of the team's key metrics, the ones a shorter list keeps
}

export interface WindowStats {
  window_type?: string | null;
  games_in_window?: number | null;   // W1
  games_played?: number | null;      // W2
  games_with_team_stats?: number | null;
  contributing_competitions?: string[] | null;
  points_won?: number | null;
  wins?: number | null;              // W2
  draws?: number | null;             // W2
  losses?: number | null;            // W2
  season_api_year?: number | null;
  // metric fields (goals_per_match, passes_accuracy_pct, clean_sheets, games, …)
  [key: string]: number | string | string[] | null | undefined;
}

export interface Standing {
  group_name?: string | null;
  is_knockout?: boolean | null;
  league_rank?: number | null;
  standing_points?: number | null;
  standing_played?: number | null;
  standing_goals_diff?: number | null;
  standing_form?: string | null;
}

export interface FormMatch {
  recency_rank: number;
  played_fixture_sk?: number | null;
  played_league_code?: string | null;
  played_kickoff_datetime?: string | null;
  played_round_name?: string | null;
  home_away?: string | null;
  goals_for?: number | null;
  goals_against?: number | null;
  result?: string | null;
  shootout_for?: number | null;
  shootout_against?: number | null;
  /** The chip: result, except that a match decided on penalties is W for the side that went through. */
  result_after_shootout?: string | null;
  opponent_name?: string | null;
  opponent_logo_url?: string | null;
  has_team_stats?: boolean | null;
  has_player_stats?: boolean | null;
}

/** One row of a Players to watch board: the player and the board's value. */
export interface WatchPlayer {
  player_sk: number;
  player_name?: string | null;
  player_photo_url?: string | null;
  position_code?: string | null;
  value?: number | null;
}

/** One Players to watch board of a side: its metric, the catalogue's name key and format, its rows. */
export interface WatchBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  rows: WatchPlayer[];
}

/** A side's Players to watch: the window its boards cover, and the boards in the block's order. */
export interface PlayersToWatch {
  window_type?: string | null;
  boards: WatchBoard[];
}

export interface Side {
  team_id: number;
  name?: string | null;
  slug?: string | null;
  crest?: string | null;
  country?: string | null;
  form?: WindowStats | null;
  standing?: Standing | null;
  form_window?: FormMatch[];
  players_to_watch?: PlayersToWatch | null;
  /** The team's next match in any competition, as the site's match row with its place among all
   *  matches by kick-off (mart_competition_fixtures); absent when it is this one. */
  next_match?: (CompetitionFixture & { league_code: string; kickoff_order: number }) | null;
}

export interface RecentMeeting {
  fixture_api_id?: number | null;
  kickoff_datetime?: string | null;
  league_code?: string | null;
  home_away?: string | null;
  goals_for?: number | null;
  goals_against?: number | null;
  result?: string | null;
  shootout_for?: number | null;
  shootout_against?: number | null;
}

export interface HeadToHead {
  total_meetings?: number | null;
  wins?: number | null;
  draws?: number | null;
  losses?: number | null;
  goals_for?: number | null;
  goals_against?: number | null;
  meetings_last5?: number | null;
  last_meeting_at?: string | null;
  last_meeting_league_code?: string | null;
  last_meeting_goals_for?: number | null;
  last_meeting_goals_against?: number | null;
  last_meeting_result?: string | null;
  recent_meetings?: RecentMeeting[];
  intro?: Record<string, string> | null;
}

export interface Fixture {
  type: string;
  fixture_id: number;
  slug: string;
  kickoff?: string | null;
  kickoff_local?: string | null;
  kickoff_zone_label?: string | null;
  status?: string | null;
  unplayed_state?: UnplayedState | null;
  league_code: string;
  league_name?: string | null;
  season?: number | null;
  round?: string | null;
  round_order?: number | null;
  /** True when the match is in its competition's next round; the match page then shows its full preview. */
  is_next_round?: boolean;
  venue?: string | null;
  is_played?: false;
  home: Side;
  away: Side;
  head_to_head?: HeadToHead | null;
}

// The played match payload (scripts/export_site_data.py :: shape_played_fixture_payload).

export interface PlayedResult {
  goals_home?: number | null;
  goals_away?: number | null;
  shootout_home?: number | null;
  shootout_away?: number | null;
  /** The team that won or went through; null on a draw. */
  winner_team_id?: number | null;
  /** not_played, played or abandoned on an awarded result; null otherwise. */
  award_kind?: "not_played" | "played" | "abandoned" | null;
  /** The team the league awarded the match to where it set no score; null elsewhere. */
  awarded_to_team_id?: number | null;
  on_pitch_home?: number | null;
  on_pitch_away?: number | null;
}

export interface PlayedGoal {
  side?: "home" | "away" | null;
  player_id?: number | null;
  player_name?: string | null;
  minute?: number | null;
  minute_extra?: number | null;
  goals?: number | null;
  penalties?: number | null;
  is_own_goal: boolean;
  assist_player_id?: number | null;
  assist_player_name?: string | null;
  score_home_after?: number | null;
  score_away_after?: number | null;
}

export interface MatchLeaderRow {
  rank?: number | null;
  value?: number | null;
  player_id?: number | null;
  name?: string | null;
  club?: string | null;
  club_slug?: string | null;
  crest?: string | null;
}

export interface MatchLeaderBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  rows: MatchLeaderRow[];
}

export interface LineupPlayer {
  player_id?: number | null;
  name?: string | null;
  photo?: string | null;
  position_code?: string | null;
  is_starter: boolean;
  minute_on?: number | null;
  minute_on_extra?: number | null;
  minute_off?: number | null;
  minute_off_extra?: number | null;
  replaced_player_name?: string | null;
  minutes?: number | null;
}

export interface PlayedSide extends Side {
  formation?: string | null;
  has_team_stats: boolean;
  has_player_stats: boolean;
  match_stats?: WindowStats | null;
  lineup: LineupPlayer[];
}

export interface PlayedFixture {
  type: string;
  fixture_id: number;
  slug: string;
  kickoff?: string | null;
  status?: string | null;
  league_code: string;
  league_name?: string | null;
  season?: number | null;
  round?: string | null;
  round_order?: number | null;
  is_next_round: false;
  is_played: true;
  venue?: string | null;
  result: PlayedResult;
  /** What the goal data holds, as mart_competition_fixtures.goal_data_state names it. */
  goal_data_state?: string | null;
  goals: PlayedGoal[];
  lineup_state?: "confirmed" | "researched" | "not_available" | null;
  leaders: MatchLeaderBoard[];
  home: PlayedSide;
  away: PlayedSide;
}

/** Narrow a payload value to a finite number (metric fields arrive as number | null). */
export function asNumber(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

// ---------------------------------------------------------------------------
// Team payload (scripts/export_site_data.py :: shape_team_payload, over
// mart_team_profile + mart_team_fixtures). Mirrors the served shape; the frontend
// reads these and never reshapes facts.
// ---------------------------------------------------------------------------

export interface Venue {
  name?: string | null;
  city?: string | null;
  capacity?: number | null;
}

export interface TeamFixture {
  opponent_name?: string | null;
  opponent_logo_url?: string | null;
  is_home?: boolean | null;
  kickoff_datetime?: string | null;
  kickoff_local?: string | null;
  kickoff_zone_label?: string | null;
  round_name?: string | null;
  goals_for?: number | null;
  goals_against?: number | null;
  result?: string | null;      // "W" | "D" | "L" | null (upcoming)
  status_short?: string | null;
  shootout_for?: number | null;
  shootout_against?: number | null;
  result_after_shootout?: string | null;
}

/** One match of a team's schedule: a scheduled match (with the mart's per-competition
 *  `upcoming_rank`) or a result of the featured season's year, with its match id. */
export interface TeamScheduleFixture extends TeamFixture {
  fixture_id: number;
  league_code: string;
  upcoming_rank: number | null;
}

export interface TeamSchedule {
  upcoming: TeamScheduleFixture[];   // soonest first
  results: TeamScheduleFixture[];    // newest first
}

/** One competition of the featured season's year (mart_team_competitions), in the served order. */
export interface TeamCompetition {
  league_code: string;
  competition_type: string | null;
  standing_rank: number | null;
  played: number | null;
  wins: number | null;
  draws: number | null;
  losses: number | null;
  goals_for: number | null;
  goals_against: number | null;
  points: number | null;
  latest_played_round_label_i18n_key: string | null;
  latest_played_round_number: number | null;
  latest_played_round_letter: string | null;
  reached_round_label_i18n_key: string | null;
  reached_round_number: number | null;
  reached_round_letter: string | null;
  reached_round_stage_kind: string | null;   // "table" | "knockout" | "final"
  cup_status: string | null;                 // "through" | "knocked_out" | "winners" | null
}

/** Every club's value for one metric in the team's league-season: the strip plot. */
export interface LeagueStrip {
  metric_key: string;
  clubs: { name: string; value: number | null; is_self: boolean }[];
}

/** One team in the league-season deserved-vs-actual scatter (the hero). Every value is
 *  a served column the model already computed; `deserved` is its least-squares fit. */
export interface ScatterDot {
  name?: string | null;
  sotd: number | null;          // shots-on-target difference per match (x)
  points: number | null;        // points won (y)
  deserved: number | null;      // the model's deserved_points at this team (on the trend line)
  is_self: boolean;
}

/** One rank-vs-league benchmark row (mart_team_competition_benchmarks) — the Performance
 *  tab's "vs the league" panel. `rank` is RAW value-descending (the frontend makes it
 *  direction-aware for display); `metric_value`/`league_median` are the served units
 *  (ratios 0..1 for percent metrics). ⚠ `metric_key` is the catalogue metric this panel ranks,
 *  which is not always the display row's `field`: the clean-sheet row is keyed
 *  `clean_sheets_pct` here — resolve it with `teamBinding()`, never with `field`. */
export interface Benchmark {
  metric_key: string;
  metric_value?: number | null;
  metric_value_prev_season?: number | null;
  rank?: number | null;
  team_count?: number | null;
  league_median?: number | null;
  league_p25?: number | null;
  league_p75?: number | null;
  vs_median_delta?: number | null;
}

/** One squad member (mart_roster identity + the per-club season stats joined from
 * mart_player_career by player_sk). Stats are null when the player has no career row
 * (never appeared in a finished-match squad); the squad block lists every member.
 * `position` is the raw provider word (Goalkeeper/Defender/Midfielder/Attacker); the
 * GK/DEF/MID/FWD grouping is frontend display. */
export interface SquadMember {
  player_id: number;
  name?: string | null;
  position?: string | null;
  nationality?: string | null;
  birth_date?: string | null;
  photo?: string | null;
  appearances?: number | null;
  minutes_per_appearance?: number | null;
  goals?: number | null;
  assists?: number | null;
}

/** One `seasons[]` row: a mart_team_profile row (identity stripped) + fixtures + scatter. */
export interface TeamSeason {
  league_code: string;
  season_api_year: number;
  competition_type?: string | null;
  /**
   * The season this team's page opens on, decided in the warehouse (#846) and served here.
   * Exactly one season per team carries `true`, asserted by a dbt test. Not optional: a page
   * that has to cope with the flag being absent would need a fallback, and the fallback is the
   * defect this replaced.
   */
  is_featured_season: boolean;
  // record / rank / form
  latest_rank?: number | null;
  points?: number | null;
  played?: number | null;
  wins?: number | null;
  draws?: number | null;
  losses?: number | null;
  goals_for?: number | null;
  goals_against?: number | null;
  goal_diff?: number | null;
  /** The COUNT of shut-outs (mart_team_profile, from mart_team_season). The Performance tab's
   *  rate lives on the benchmark and on `clean_sheets_pct_*_season` below, not here. */
  clean_sheets?: number | null;
  latest_form?: string | null;
  season_games_played?: number | null;
  // deserved-vs-actual (domestic single-ladder only; null otherwise)
  deserved_points?: number | null;
  deserved_points_gap?: number | null;
  shots_on_goal_difference_per_match?: number | null;
  shots_on_goal_per_match?: number | null;
  shots_on_goal_against_per_match?: number | null;
  deserved_scatter?: ScatterDot[];
  // year-over-year (games-aligned; domestic only, null otherwise)
  yoy_games_played_cutoff?: number | null;
  points_this_season?: number | null;
  points_delta_yoy?: number | null;
  goals_for_this_season?: number | null;
  goals_for_delta_yoy?: number | null;
  goals_against_this_season?: number | null;
  goals_against_delta_yoy?: number | null;
  // fixtures (GAP-15): next fixture + last-5 results
  next_fixture?: TeamFixture | null;
  recent_results?: TeamFixture[];
  // rank-vs-league benchmarks (GAP-23) — the Performance tab's "vs the league" panel.
  benchmarks?: Benchmark[];
  // squad (identity + per-club season stats) — the Overview's Squad block.
  squad?: SquadMember[];
  season_label?: string | null;
  points_prev_season?: number | null;
  points_rank_prev_season?: number | null;
  deserved_rank?: number | null;
  longest_unbeaten_run?: number | null;
  longest_winless_run?: number | null;
  biggest_win_league_code?: string | null;
  biggest_win_opponent_name?: string | null;
  biggest_win_home_away?: string | null;
  biggest_win_goals_for?: number | null;
  biggest_win_goals_against?: number | null;
  biggest_win_kickoff_datetime?: string | null;
  heaviest_defeat_league_code?: string | null;
  heaviest_defeat_opponent_name?: string | null;
  heaviest_defeat_home_away?: string | null;
  heaviest_defeat_goals_for?: number | null;
  heaviest_defeat_goals_against?: number | null;
  heaviest_defeat_kickoff_datetime?: string | null;
  // the featured season only
  competitions?: TeamCompetition[];
  league_strip?: LeagueStrip[];
}

export interface Team {
  type: string;
  team_id: number;
  slug: string;
  name?: string | null;
  country?: string | null;
  crest?: string | null;
  founded_year?: number | null;
  venue?: Venue | null;
  recent_matches?: FormMatch[];
  schedule?: TeamSchedule;
  /** This season over all the club's competitions (mart_team_page_window_metrics); null for a
   *  national team, which has no club window. */
  this_season?: TeamThisSeason | null;
  /** Compared with last season: this season so far against the whole of last season; null when
   *  the club played no match last season. */
  last_season?: TeamLastSeasonWindow | null;
  seasons: TeamSeason[];
}

export interface TeamThisSeason {
  matches: number;
  wins: number;
  /** The competitions of the season, in the served competition order. */
  league_codes: string[];
  /** The card counts by metric key: goals, goals_against, cards_yellow, cards_red. */
  cards: Record<string, number | null>;
  /** The metrics both comparisons show, as the warehouse serves them. */
  comparison_keys: string[];
}

export interface TeamLastSeasonWindow {
  matches: number;
  matches_prev: number;
  metrics: { metric_key: string; value: number | null; value_prev: number | null }[];
}

// ---------------------------------------------------------------------------
// Landing payload (scripts/export_site_data.py :: shape_landing_payload).
// Spec: docs/wireframes/10_home.md. Three modules in their locked order.
// ---------------------------------------------------------------------------

/** One competition of Next matches, in the order served (mart_next_matchday.competition_order),
 *  its fixtures as the site's one match row takes them, in the served row order. */
export interface LandingUpcomingGroup {
  league_code: string;
  league_name?: string | null;
  competition_slug?: string | null;
  crest?: string | null;
  season?: number | null;
  fixtures: CompetitionFixture[];
}

/** The landing payload's shapes for the THREE composed modules (docs/wireframes/10_home.md §0):
 *  next matches -> Top players -> Top teams; the two boards blocks' rows follow below.
 *
 *  Three interface sets were removed and none is coming back in this shape: the stats teasers
 *  (LandingScorer / LandingStandingRow / LandingStats) and TrendingStory, both cut — and
 *  BrowseCompetition / LandingBrowse, cut (its only value was
 *  reachability into the long-tail team/player pages, both already blocked on data-quality
 *  work, so a competitions-only version had nothing left to solve). */
/** One row of a Top players board: a league's rank-1 player on that board (#40).
 *
 *  `league_name` is carried even though the board has one row per league, because the reader
 *  cannot infer the competition from the club alone. */
export interface LandingBoardRow {
  player_id: number | null;
  slug: string;
  name: string | null;
  club: string | null;
  club_slug: string | null;
  crest: string | null;
  league_code: string | null;
  league_name: string | null;
  value: number | null;
}

/** One board: a single metric, its rows already ordered by value, at most 7 of them.
 *
 *  ⚠ `label_i18n_key` and NOT a name: the board is titled by the metric catalogue, which is the
 *  single source of metric labels (#327). The component resolves it through `metricLabel()`.
 *  A board with no data never reaches here — the export omits it entirely (#40), so this type
 *  has no empty state to model. */
export interface LandingBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  per_match: boolean;
  rows: LandingBoardRow[];
}

/** One row of a Top teams board: the league's top team on that metric.
 *
 *  ⚠ `slug` is SERVED — `dim_team.team_slug`, assigned in the warehouse (#852), never derived here.
 *  Every row links out; #41 says that is why the block exists. `league_name` is carried for the
 *  same reason as on the player rows: the reader cannot infer the competition from the team alone
 *  on a board that spans seven of them. */
export interface LandingTeamBoardRow {
  team_id: number | null;
  slug: string;
  name: string | null;
  crest: string | null;
  league_code: string | null;
  league_name: string | null;
  value: number | null;
}

/** One team board: a single metric, its rows already ordered by the warehouse, at most 7.
 *
 *  ⚠ `format` is SERVED, and it must be: the four boards do NOT share one. goals and shots on goal
 *  are `decimal_1`, passes and duels are `decimal_0`, per the metric catalogue. A component that
 *  picked a formatter would render one pair wrong. Same reason `label_i18n_key` is a key and not a
 *  name — the catalogue is the single source of both (#327). */
export interface LandingTeamBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  per_match: boolean;
  rows: LandingTeamBoardRow[];
}

/** A Home board as the Home blocks hand it to the shared board: each row with its place on it. */
export interface LandingRankedBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  per_match: boolean;
  rows: ((LandingBoardRow | LandingTeamBoardRow) & { rank: number })[];
}

export interface Landing {
  type: string;
  upcoming: LandingUpcomingGroup[];
  /** Absent when no board had data — the block then does not render at all (#40). */
  top_players?: LandingBoard[];
  /** Absent when no board had data, exactly as above (#41). */
  top_teams?: LandingTeamBoard[];
  /** Present only when no slot is in season and the boards show the last completed season; the
   *  season's label, which the intros name. */
  fallback_season?: string;
}

/** One row of competition_index.json, mart_competition_index verbatim (#62 step 5). Ordering
 *  facts (region_rank, next/last kickoff) are carried as data; the ORDER BY itself is applied at
 *  render time by lib/competitionOrder.mjs, never baked into this shape. */
export interface CompetitionIndexRow {
  league_code: string;
  competition_type: string;
  entity_type: "club" | "national";
  slug: string;
  category_label_en: string;
  category_label_i18n_key: string;
  confederation: string;
  region_rank: number;
  competition_name: string | null;
  logo_url: string | null;
  next_kickoff_datetime: string | null;
  last_kickoff_datetime: string | null;
  region_label_en: string;
  region_label_i18n_key: string | null;
  /** The season the competition's page shows, as the warehouse names it: 2026/27 for a
   *  split-year competition, 2026 otherwise. */
  season_label: string | null;
  /** The round the competition's next matchday is in: its copy key, number and group letter;
   *  null when nothing is scheduled. */
  current_round_label_i18n_key: string | null;
  current_round_number: number | null;
  current_round_letter: string | null;
}

export interface CompetitionIndex {
  type: string;
  competitions: CompetitionIndexRow[];
}

/** teams_index.json — mart_team_index, one row per team with a page, ordered by name. */
export interface TeamIndexRow {
  team_name: string;
  team_slug: string;
  team_country: string | null;
  entity_type: "club" | "national";
  region_key: string | null;
  region_rank: number | null;
  region_label_i18n_key: string | null;
  country_region_key: string | null;
  country_order: number | null;
  league_code: string | null;
  team_order_in_country: number | null;
  top_club_rank: number | null;
  national_team_rank: number | null;
  national_team_region_rank: number | null;
  crest: string | null;
}

export interface TeamIndex {
  type: string;
  national_teams_first: boolean;
  teams: TeamIndexRow[];
}

/** players_index.json — mart_player_index, one row per player with a page, in the served nation
 *  order, with the Players page's flags and the World's best nominees. */
export interface PlayerIndexRow {
  player_id: number;
  slug: string;
  name: string | null;
  photo: string | null;
  position_group: "ATT" | "MID" | "DEF" | "GK" | null;
  position_role?: "DM" | "CM" | "AM" | null;
  nation: string | null;
  region_key: string | null;
  nation_order: number;
  order_in_nation: number;
  club: string | null;
  nation_slug: string | null;
  hub: boolean;
  hub_in_position: boolean;
  nation_page: boolean;
}

export interface PlayerIndex {
  type: string;
  worlds_best: { player_id: number; list: string; award: string | null; edition_year: number | null; order: number }[];
  players: PlayerIndexRow[];
}

/** competitions/{league_code}/{season}.json — one competition-season's page payload, every block
 *  a mart read whole or filtered by served columns (fetch_competition_payloads). Selection and
 *  ordering by served columns only; the page picks and renders, it never computes. */
export interface TeamRef {
  team_id: number | null;
  name: string | null;
  slug: string | null;
  crest: string | null;
}

export interface FixtureRef {
  fixture_id: number;
  slug: string;
  kickoff: string | null;
  round: string | null;
  home: TeamRef;
  away: TeamRef;
  goals_home?: number | null;
  goals_away?: number | null;
  is_match_that_matters?: boolean;
}

/** The provider's official standings row as published, plus the section kind the warehouse
 *  resolved from the section name. Every column is mart_standings' own. */
export interface StandingRow {
  group_name: string | null;
  table_kind: "league" | "group" | "conference" | "split_round" | "ranking";
  team_sk: number;
  team_name: string | null;
  team_slug: string | null;
  team_logo_url: string | null;
  standing_rank: number;
  points: number | null;
  goals_scored: number | null;
  goals_conceded: number | null;
  goals_diff: number | null;
  form: string | null;
  played: number | null;
  wins: number | null;
  draws: number | null;
  losses: number | null;
}

/** One row of the Deserved points table (mart_team_profile): the served deserved rank the table
 *  is ordered by, the shot balance, the fitted points, the actual points and the gap. */
export interface DeservedRow extends TeamRef {
  points: number | null;
  deserved_points: number | null;
  deserved_points_gap: number | null;
  deserved_rank: number | null;
  shots_on_goal_difference_per_match: number | null;
}

/** One row of a competition-page board: the mart's dense rank and value, the entity's identity
 *  and slug (served, never derived here), and for a player the club under the name. */
export interface CompetitionBoardRow {
  rank: number | null;
  value: number | null;
  slug: string | null;
  name: string | null;
  crest: string | null;
  team_id?: number | null;
  player_id?: number | null;
  club?: string | null;
  club_slug?: string | null;
}

/** One board of the Rankings tab: the metric (its label key, format and group from the
 *  catalogue), whether it is a per-match rate (the title then spells "per match" out), the
 *  served rank order, and at most five rows as the warehouse ordered them. Nothing renders
 *  `rank_order`; it tells a reader of the payload which end of the metric the board ranks, and the
 *  built-page check which boards may carry a zero. A board with no rows is not served. */
export interface CompetitionBoard {
  metric_key: string;
  label_i18n_key: string;
  format: SingleFormat;
  metric_group: string;
  per_match: boolean;
  rank_order: "asc" | "desc";
  rows: CompetitionBoardRow[];
}

export interface SeasonSummary {
  matches_played: number | null;
  total_goals: number | null;
  goals_per_match: number | null;
  home_away_matches: number | null;
  home_wins: number | null;
  away_wins: number | null;
  home_away_draws: number | null;
  biggest_margin: FixtureRef | null;
  most_goals: FixtureRef | null;
  longest_unbeaten_run: number | null;
  longest_unbeaten_teams: TeamRef[];
  longest_winless_run: number | null;
  longest_winless_teams: TeamRef[];
}

/** Why a match that is not played has no result (mart_competition_fixtures.unplayed_state). */
export type UnplayedState = "postponed" | "abandoned" | "cancelled" | "awaiting_result";

/** One fixture of a competition-season as mart_competition_fixtures serves it: the played flag,
 *  the score once played, the served slug, and the flag of the one match that matters. */
export interface CompetitionFixture {
  fixture_id: number;
  slug: string | null;
  kickoff: string | null;
  kickoff_local?: string | null;
  kickoff_zone_label?: string | null;
  status: string | null;
  unplayed_state?: UnplayedState | null;
  is_played: boolean;
  goals_home: number | null;
  goals_away: number | null;
  shootout_home?: number | null;
  shootout_away?: number | null;
  winner_team_id?: number | null;
  /** The score after 90 minutes and at half-time; null where the provider's stages do not add up to the goals. */
  fulltime_home?: number | null;
  fulltime_away?: number | null;
  halftime_home?: number | null;
  halftime_away?: number | null;
  home: TeamRef;
  away: TeamRef;
  is_match_that_matters: boolean;
}

/** One round of a competition-season: the provider's name, the copy key that names it the way
 *  its competition does with the number and group letter that name shows, its matchday number
 *  where the provider's name carries one, its place in the season's sequence, whether it is the
 *  next round, its fixtures. */
export interface CompetitionRound {
  round: string;
  round_label_i18n_key: string | null;
  round_number: number | null;
  round_letter: string | null;
  round_order: number | null;
  round_sequence: number | null;
  is_next_round: boolean;
  fixtures: CompetitionFixture[];
}

/** A match on a day of the Matches page: is_utc_day is true on its UTC date and false on a
 *  neighbouring day only some time zones put it on. */
export interface MatchDayFixture extends CompetitionFixture {
  is_utc_day: boolean;
}

/** One competition on a day of the Matches page: its served facts and its matches that day, in
 *  the served order. */
export interface MatchDayCompetition {
  league_code: string;
  name: string | null;
  slug: string | null;
  crest: string | null;
  entity_type: "club" | "national" | null;
  confederation: string | null;
  region_rank: number | null;
  fixtures: MatchDayFixture[];
}

/** One day of the Matches page (matches/{yyyy-mm-dd}.json): the mart decides the day's matches,
 *  its neighbouring days with a match, and whether the page opens on it. */
export interface MatchDayPayload {
  type: "match_day";
  day: string;
  is_opening_day: boolean;
  previous_day: string | null;
  next_day: string | null;
  competitions: MatchDayCompetition[];
}

export interface CompetitionPayload {
  type: string;
  league_code: string;
  season: number;
  /** The season as the warehouse names it: 2026/27 for a split-year competition, 2026 otherwise. */
  season_label: string | null;
  slug: string | null;
  name: string | null;
  crest: string | null;
  competition_type: string | null;
  entity_type: "club" | "national" | null;
  standings: StandingRow[];
  deserved: DeservedRow[];
  summary: SeasonSummary | null;
  fixtures?: CompetitionRound[];
  team_boards?: CompetitionBoard[];
  player_boards?: CompetitionBoard[];
}
