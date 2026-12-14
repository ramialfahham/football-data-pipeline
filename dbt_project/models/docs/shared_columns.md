{% docs league_code %}
The competition a row belongs to, as this pipeline's internal code (`BL1`, `PL`, `PD`, …),
matching `docs/competition_registry.yml`. Slice by this to get one competition's rows; use
`league_name` for anything a reader sees.

It is a discriminator, not a BigQuery partition or cluster key — no model declares either.
{% enddocs %}


{% docs league_code_ingest_provenance %}
Which tracked league's pull surfaced this row, pinned deterministically.

This is ingest provenance, **not** the competition the event belongs to. Transfers are global
player events, so filtering by this and expecting a complete picture of a player's or a club's
moves will silently give a partial answer.
{% enddocs %}


{% docs league_sk %}
Competition identity key: `league_api_id` cast to INT64, globally unique in API-Football.
It is `dim_league`'s own key, and the join key to `dim_league` from anywhere else.
{% enddocs %}


{% docs season_api_year %}
The provider's season year, which is the year the season starts. A 2024/25 season is 2024.
{% enddocs %}


{% docs season_sk %}
Competition-season identity key, built from (`league_api_id`, `season_api_year`), so it identifies
one competition in one season rather than a season on its own. It is
`dim_competition_season`'s own key, and the join key to it from anywhere else.
{% enddocs %}


{% docs team_sk %}
Team identity key: `team_api_id` cast to INT64, globally unique in API-Football. It is
`dim_team`'s own key, and the join key to `dim_team` from anywhere else.
{% enddocs %}


{% docs player_sk %}
Player identity key: `player_api_id` cast to INT64, globally unique in API-Football. It is
`dim_player`'s own key, and the join key to `dim_player` from anywhere else.
{% enddocs %}


{% docs fixture_sk %}
Fixture identity key: `fixture_api_id` cast to INT64, globally unique in API-Football. It is
`fct_fixture`'s own key, and the join key to `fct_fixture` from anywhere else.
{% enddocs %}


{% docs raw_ingested_at %}
UTC timestamp of the raw row this row was derived from. Lineage, not an event time — it records
when the payload was ingested, not when anything happened on a pitch.
{% enddocs %}


<!-- PROMOTED, NOT AUTHORED. Every block below is the sentence these columns already
     carried at the site that had one, moved here verbatim so the name is defined once
     instead of once per model. Nothing was rewritten: `--promote-shared-docs` refuses to
     write unless the text a block resolves to equals the text it replaced.

     ⛔ AND THAT REFUSAL IS NOT ENOUGH ON ITS OWN. It proves the sentence is unchanged
     where it already existed; it says nothing about whether the sentence is TRUE at the
     blank sites the block is then pointed at. SIX names were pulled from this set for
     exactly that reason:
       · `is_home` said "the upcoming fixture" while reaching four models grained on a
         finished one;
       · `opponent_shots_total` said "cumulative" while one of its models holds the
         per-match value;
       · `games_with_opp_stats`, `games_with_player_stats` and
         `goals_against_in_save_games` said "window legs" while reaching a
         season-cumulative model;
       · `result` claimed to come from `int_legs__team_match` while `mart_player_match_log`
         never reads that model and recomputes the value itself.
     ⛔ THE LAST ONE IS THE WARNING. A block that names its SOURCE model makes a claim
     about provenance, and provenance is checkable only in the SQL — reading the sentence
     is not enough, and a sweep that read sentences marked it safe. **Before adding a block
     here, open every model it will reach and read the SQL.** -->



{% docs away_team_sk %}
FK to dim_team for the away side.
{% enddocs %}


{% docs ball_possession_percent %}
Ball possession as an integer percent (0-100).
{% enddocs %}


{% docs coach_sk %}
Coach identity key: `coach_api_id` cast to INT64. It is `dim_coach`'s own key, and the join
key to `dim_coach` from anywhere else.
{% enddocs %}


{% docs coach_api_id %}
The provider's own identifier for a coach, unique across API-Football and stable across the
clubs a coach works at, so the same person keeps one id through their career. `coach_sk` is
this value cast to INT64; both are carried so a row can be joined on either.
{% enddocs %}


{% docs contributing_competitions %}
Array of distinct league_codes from which the window legs were drawn.
{% enddocs %}


{% docs draws %}
Draws (all).
{% enddocs %}


{% docs fixture_date %}
Kickoff date (UTC).
{% enddocs %}


{% docs goal_diff %}
Goals scored minus goals conceded across the season's finished matches. Computed from this
pipeline's own match records rather than read from a competition's published table, so it is
the difference over the matches held here rather than the one that table shows.
{% enddocs %}


{% docs fouls_drawn %}
Fouls suffered - the times an opponent fouled this player - from the provider's per-player
match statistics. On a row grained to a team rather than a player it is the total over that
team's players in that match, so it counts only the players the statistics feed covers.
{% enddocs %}


{% docs fouls_committed %}
Fouls committed, from the provider's per-player match statistics. On a row grained to a team
rather than a player it is the total over that team's players in that match, so it counts only
the players the statistics feed covers.
{% enddocs %}


{% docs fouls %}
Fouls this team committed in the match, from its cleaned statistics line.
{% enddocs %}


{% docs goals_diff %}
Goal difference.
{% enddocs %}


{% docs home_away %}
Which side the team played on in this match: `home` or `away`, never anything else. It follows
the provider's nominal home side, so a match played at a neutral venue still has one team
marked `home`.
{% enddocs %}


{% docs home_team_sk %}
FK to dim_team for the home side.
{% enddocs %}


{% docs is_captain %}
True when the provider recorded this player as captain for the match. NULL where the feed says
nothing, which is not the same as false.
{% enddocs %}


{% docs is_starter %}
Derived: minutes > 0 AND NOT is_substitute.
{% enddocs %}


{% docs is_substitute %}
True when the provider listed the player among the substitutes for this match. It is a bench
SELECTION, not an appearance: a substitute who is never brought on is still true here and has
zero minutes, so counting appearances from this column alone overstates them badly.
{% enddocs %}


{% docs is_starter__lineup %}
True when the match line-ups name the player in the starting eleven; false for a player on the
bench.
{% enddocs %}


{% docs is_starter__fixture %}
True when the player started the match. A confirmed or researched team sheet decides where it
names the player. Elsewhere the stat line decides: minutes > 0 and not listed among the
substitutes.
{% enddocs %}


{% docs is_substitute__fixture %}
True when the player was on the bench at kick-off, whether or not they came on. A confirmed or
researched team sheet decides where it names the player; elsewhere the provider's stat line does.
{% enddocs %}


{% docs table_points %}
Points in the official league table: the points won less the points the league had taken off the
team by then.
{% enddocs %}


{% docs counts_in_season %}
True where the match counts in the season totals of its competition: the matches the competition
counts in its official table, as the round's phase declares it (dim_round, counts_in_team_totals).
Every phase of a cup or a tournament counts; a domestic league's play-off or placement match is
false, and stays in every match list and in the form window.
{% enddocs %}

{% docs counts_in_team_season %}
True where the match counts in its team-season's totals. That is counts_in_season, or every match
of a team-season that has no match with counts_in_season. A club that played only play-off matches
in a league-season keeps that season.
{% enddocs %}

{% docs is_table_shootout %}
True where a shoot-out decided a match in a round played for a table. The shoot-out winner then gets
2 points instead of 1. A shoot-out in a cup or play-off round is false. The match stays a draw in
our counts; some providers' tables count it as won by one goal by the shoot-out winner.
{% enddocs %}

{% docs is_table_shootout_win %}
True where the team won a shoot-out after a drawn match in a league table round. Such a win gives
the team 2 points instead of 1. A shoot-out in a cup or play-off round is false.
{% enddocs %}


{% docs has_player_page %}
True when the player gets a Player page. That takes 3 matches played this season or last, in any
competition we hold, club or national team. A match played means minutes above 0. A national-team
edition counts when its last match is on or after 1 July of last season. Then every match of it
counts.
{% enddocs %}

{% docs has_stat_line__player %}
True where the provider sent a statistics line for this player in this match. False for a player
only the line-ups name: a statistic of that row is NULL unless the team sheet or the match events
give it.
{% enddocs %}


{% docs lineup_state__sheet %}
Whether the match's team sheets can be shown. confirmed: the provider's sheets pass every line-up
check in the cleaning rules. researched: the sheets come from fixture_lineup_corrections, an
official source. not_available: the provider's sheets fail at least one check, so they are not
shown.
{% enddocs %}


{% docs lineup_state %}
What a played match's line-ups hold. confirmed: the provider's team sheets pass every line-up
check. researched: the sheets come from an official source. not_available: the provider sent no
sheets, or its sheets fail a check and no official source replaces them. NULL on a match not
played.
{% enddocs %}


{% docs shirt_number__lineup %}
The number the line-ups give the player for this match.
{% enddocs %}


{% docs team_formation %}
The formation the team started the match in, as the line-ups give it (e.g. 4-2-3-1). NULL where
the line-ups give none.
{% enddocs %}

{% docs failed_checks %}
The line-up checks the match fails, by name: two_sheets, eleven_starters, squad_lists,
player_stats_team, player_on_both_sheets, substitutions, two_people_one_id. Empty when it passes
every one.
{% enddocs %}

{% docs position_role %}
A midfielder's role in the season his page position comes from: DM, CM or AM, that season's
midfield_role in int_player_season__metrics. It comes from his matches that season or, without one, from his other
seasons; a midfielder no match gives a role counts as CM. NULL for every other position.
{% enddocs %}

{% docs midfield_role %}
A midfielder's role in the match, from his line on the grid: DM (defensive), CM (central) or AM
(attacking). A substitute takes the line of the player he replaced, followed back to the starter.
A starter the sheet names no position for counts when his stats line codes him as a midfielder.
One midfield line is central. With two or more lines, the lowest is defensive
when it holds one or two players. The highest is attacking when it holds one to three. Any other
midfield line is central. A midfielder placed on the defence line is defensive, on the attack line
attacking. NULL for every other player, and where neither his start nor the slot he took has a grid
place and a formation.
{% enddocs %}


{% docs grid_position %}
The player's place in the starting formation, as the line-ups give it: row:column, row 1 being
the goalkeeper. NULL for a player on the bench and where the line-ups give none.
{% enddocs %}


{% docs lineup_order %}
The player's place on the team sheet, 1 first: the starters, then the substitutes. A provider
sheet keeps the provider's order of starters; a researched sheet lists them by pitch position, row
then column. Substitutes who came on follow in the order they came on, then the rest by shirt
number.
{% enddocs %}


{% docs shootout_home %}
The home side's goals in the penalty shoot-out. NULL where the match had no shoot-out or its
result is withheld.
{% enddocs %}


{% docs shootout_away %}
The away side's goals in the penalty shoot-out. NULL where the match had no shoot-out or its
result is withheld.
{% enddocs %}


{% docs halftime_score %}
The side's goals at half-time. NULL where the match is not played, its result is withheld, or the
provider's half-time, full-time and extra-time scores do not add up to its goals.
{% enddocs %}


{% docs fulltime_score %}
The side's goals after 90 minutes. NULL where the match is not played, its result is withheld, or
the provider's half-time, full-time and extra-time scores do not add up to its goals.
{% enddocs %}


{% docs extratime_score %}
The side's goals scored in extra time alone, not the score after it. NULL where no extra time was
played or the provider gives none, where the result is withheld, or where the provider's half-time,
full-time and extra-time scores do not add up to its goals.
{% enddocs %}


{% docs shootout_for %}
This team's goals in the penalty shoot-out. NULL where the match had no shoot-out or its result is
withheld.
{% enddocs %}


{% docs shootout_against %}
The opponent's goals in the penalty shoot-out. NULL where the match had no shoot-out or its result
is withheld.
{% enddocs %}


{% docs result_after_shootout %}
The match's W/D/L chip from this team's side: result, except that a match decided on penalties is
W for the side that went through and L for the other. Every count of wins, draws, losses and points
reads result, never this column.
{% enddocs %}


{% docs winner_team %}
The team that won the match or went through. On an awarded result it is the awarded team, and on
a match settled on penalties the shoot-out's winner. Otherwise it is the side with more goals.
NULL on a draw, on a match not played and where the result is withheld.
{% enddocs %}


{% docs match_length_minutes %}
The match's regular playing time, stoppage time not included: 120 where it went to extra time
(status AET, or a shoot-out in a round whose regulations play extra time first, from the round's
round_names row), 90 otherwise. NULL for a shoot-out in a round that declares no rule. A player's
minutes never exceed it.
{% enddocs %}

{% docs result_needs_research %}
True where the match's result fails a result check and no sourced correction passes it. Its
goals, shoot-out and winner are then withheld, blank until research stands in the
fixture_result_corrections seed.
{% enddocs %}

{% docs team_needs_research %}
True where the line is filed under a team that did not play the match. Both of the match's
teams must be known. The line is then left out of the facts and is on
mart_competition_research_list, until a fixture_team_id_overrides row files it under the right team.
{% enddocs %}

{% docs player_team_needs_research %}
True where the player's stat line and his events of the match name different teams of the match.
Own goals are left out. The squad list and his other matches cannot decide which team is right.
His stat line and his events are then left out of the facts. They are on
mart_competition_research_list until a fixture_lineup_corrections row names his team.
{% enddocs %}

{% docs scorer_needs_research %}
True on a provider goal whose scorer was not on the pitch at its minute on a confirmed or
researched line-up; the scorer is then blank, and so are his goals in the match. Also true on a
provider goal that counts and names no scorer (no player id and no name). Where is_goal is
also true, the goal awaits research; once the match's goals come from the fixture_goal_corrections
seed, the provider goal no longer counts. False on every other event.
{% enddocs %}

{% docs assist_needs_research %}
True on a provider goal whose assister was not on the pitch at its minute on a confirmed or
researched line-up; the assister is then blank, and so are his assists in the match. Where is_goal
is also true, the goal awaits research; once the match's goals come from the
fixture_goal_corrections seed, the provider goal no longer counts. False on every other event.
{% enddocs %}


{% docs minute_on %}
The minute of normal time a substitution brought the player on. NULL for a player who did not
come on as a substitute.
{% enddocs %}


{% docs minute_on_extra %}
Minutes into added time, on top of minute_on. NULL for a substitution in normal play.
{% enddocs %}


{% docs minute_off %}
The minute of normal time a substitution took the player off. NULL for a player not
substituted off.
{% enddocs %}


{% docs minute_off_extra %}
Minutes into added time, on top of minute_off. NULL for a substitution in normal play.
{% enddocs %}


{% docs replaced_player_sk %}
The player this substitute replaced, which is player_sk in dim_player. NULL for a player who did
not come on as a substitute.
{% enddocs %}


{% docs kickoff_datetime %}
Full kickoff timestamp.
{% enddocs %}


{% docs last_kickoff_at %}
The player's latest match at this club that competition-season (max kickoff, from
int_player_club_season__metrics); a career-log ordering signal (within-club season order), not
a displayed metric.
{% enddocs %}


{% docs latest_form %}
Recent-form string from fct_standings (e.g. WDLWW). Null when standings are absent for that
season.
{% enddocs %}



{% docs losses %}
Losses (all).
{% enddocs %}


{% docs minutes_played %}
Minutes this player was on the pitch in the match's regular time, stoppage time not counted: from
the team sheet and its substitutions, else from the player's line, never more than the match's
length (the cleaning_rules doc block). Zero for a named substitute who was not brought on.
{% enddocs %}


{% docs opponent_team_sk %}
The other side's team_sk; the row carries the team's perspective of the fixture.
{% enddocs %}


{% docs passes_accuracy_percent %}
Pass accuracy as an integer percent (0-100).
{% enddocs %}


{% docs penalty_scored %}
Penalties this player scored in the match: the same number as the player's penalty goals, from
the match events and never more than his goals. Where the provider's own per-player count
differs, it is replaced by that number.
{% enddocs %}


{% docs penalty_saved %}
Penalties this player saved in the match, from the cleaned per-player statistics. It is the
goalkeeper's side of a penalty - not a penalty this player took and missed.
{% enddocs %}


{% docs penalty_missed %}
Penalties this player took and did not score in the match, from the cleaned per-player
statistics.
{% enddocs %}


{% docs player_api_id %}
API-Football player id.
{% enddocs %}


{% docs player_first_name %}
Player first name.
{% enddocs %}


{% docs player_last_name %}
Player last name.
{% enddocs %}




{% docs red_cards %}
Red cards shown to this team in the match, from the provider's team match statistics. It is
the team's own statistics line rather than a sum of its players' cards, and it is NULL rather
than zero when the competition supplies no team statistics for the fixture.
{% enddocs %}


{% docs prompt_version %}
Version of the research prompt or ingest job (e.g. wc_squad_value_v1).
{% enddocs %}


{% docs round_order %}
Matchday number parsed from round_name (null if non-numeric).
{% enddocs %}


{% docs shots_outside_box %}
Shots this team took from outside the penalty area, from its cleaned statistics line.
{% enddocs %}


{% docs shots_off_goal %}
Shots by this team that missed the target, from its cleaned statistics line.
{% enddocs %}


{% docs shots_blocked %}
Shots by this team that were blocked before reaching the goal, from its cleaned statistics line.
It counts the team's OWN attempts that an opponent blocked - not blocks this team made.
{% enddocs %}


{% docs shots_on_goal__team_match %}
Shots on target by this team, from its cleaned statistics line.
{% enddocs %}


{% docs shots_total__team_match %}
Shots this team took, from its cleaned statistics line.
{% enddocs %}


{% docs offsides__team_match %}
Times this team was caught offside, from its cleaned statistics line.
{% enddocs %}


{% docs passes_total__team_match %}
Passes this team attempted, from its cleaned statistics line.
{% enddocs %}


{% docs passes_accurate__team_match %}
This team's passes that reached a teammate, from its cleaned statistics line.
{% enddocs %}


{% docs duels__team_from_players %}
One-on-one challenges for the ball, on the ground or in the air, that this team's players contested
in the match, summed over its players.
{% enddocs %}


{% docs duels_won__team_from_players %}
One-on-one challenges for the ball, on the ground or in the air, that this team's players won in the
match, summed over its players.
{% enddocs %}


{% docs dribbles__team_from_players %}
Times this team's players tried to dribble past an opponent in the match, summed over its players.
{% enddocs %}


{% docs dribbles_success__team_from_players %}
Dribbles in which this team's players got past an opponent in the match, summed over its players.
{% enddocs %}


{% docs shirt_number %}
The number this player wore in this match, from the provider's per-player statistics. It is
recorded per match rather than as a squad registration, so it can differ between matches in
the same season.
{% enddocs %}


{% docs source_code %}
Provenance (e.g. GEMINI_RESEARCH_V1); null when no estimate loaded.
{% enddocs %}


{% docs standings_group_description %}
API standings row description (e.g. group or stage label) from the same fct_standings row as
latest_rank. Null when standings are absent. The provider may reuse the same label across
different physical groups.
{% enddocs %}


{% docs starts %}
Matches this player started - not named among the substitutes, and with recorded playing time. A
confirmed or researched team sheet decides where it names the player; elsewhere the stat line
does. Counted over the matches the row covers, so a player who changed clubs mid-season has one row
per club at the finest grain and one for the whole competition-season at season grain. NULL
when a match's minutes are unknown or a club has a match with no player data at all.
{% enddocs %}


{% docs status_short %}
API-Football short status code.
{% enddocs %}


{% docs team_api_id %}
API-Football team id.
{% enddocs %}


{% docs team_code %}
Short team code (3-4 letters) from API-Football.
{% enddocs %}


{% docs team_goals_season %}
The goals the club scored on the pitch that competition-season (the denominator).
{% enddocs %}


{% docs team_slug %}
The team's permanent, locale-independent URL segment, derived in base_apif__teams_global from
the corrected name. It carries no provider id except in the terminal collision case, the only
place an id appears in any URL. BOTH tests are load-bearing. `unique`: two teams on one slug
means two pages resolving to one path, and in a static build one silently overwrites the other.
`not_null`: the ladder yields NULL rather than invent a stranger URL, so that test IS the
escalation path — it stops the build and names the team for a human to resolve.
{% enddocs %}


{% docs upcoming_fixture_sk %}
The not-yet-played fixture these figures are prepared for. It is a `fixture_sk`, so it joins to
the fixture like any other; it is what makes a row a preview of one specific match rather than
a standing summary of the team or player.
{% enddocs %}


{% docs wins %}
Wins (all).
{% enddocs %}


{% docs yellow_cards %}
Yellow cards shown to this team in the match, from the provider's team match statistics. It is
the team's own statistics line rather than a sum of its players' cards, and it is NULL rather
than zero when the competition supplies no team statistics for the fixture.
{% enddocs %}


{% docs benchmark_round_stage_kind %}
The rounds the competition-season is benchmarked over. It is table when only the league or group phase counts, without qualifiers and knockout rounds; empty when every match counts.
{% enddocs %}


{% docs fixture_api_id %}
API-Football's numeric id for the fixture, as the provider returns it at `$.fixture.id`.
{% enddocs %}

{% docs league_api_id %}
API-Football's own numeric id for the competition, matching `provider_league_id` in
`docs/competition_registry.yml`. Stable for a given competition across seasons; use
`league_code` to slice by this pipeline's own competition identifier instead.
{% enddocs %}

{% docs team_name__provider %}
The team's name as this endpoint's payload returns it, before the `team_name_overrides`
corrections that `base_apif__teams_global` applies to produce the settled `dim_team.team_name`.
The provider's own label can be short, ambiguous, or a stale sponsor name — for a display-ready
name see `dim_team.team_name` or a mart already joined to it.
{% enddocs %}

{% docs team_country__provider %}
The country of the team as this endpoint's payload returns it ($.team.country), with HTML-encoded
characters decoded.
{% enddocs %}

{% docs team_logo_url__provider %}
URL of the team's crest as this endpoint's payload returns it ($.team.logo).
{% enddocs %}

{% docs player_name__provider %}
The player's name as this endpoint's payload returns it, with HTML-encoded characters decoded.
{% enddocs %}

{% docs player_photo_url__provider %}
URL of the player's photo as this endpoint's payload returns it.
{% enddocs %}

{% docs round_name__provider %}
The round of the competition the fixture belongs to, as the provider's round text
($.league.round).
{% enddocs %}

{% docs minutes_played__provider %}
Minutes the player was on the pitch in the match, as the provider reports them
($.statistics[0].games.minutes).
{% enddocs %}

{% docs passes_accuracy_percent__provider %}
The provider's passes.accuracy figure for the player ($.statistics[0].passes.accuracy) with any
percent sign removed. The provider sends either a percentage or a count of accurate passes,
depending on the fetch; base_apif__fixture_players tells them apart.
{% enddocs %}

{% docs fouls_drawn__provider %}
Fouls the player won, as the provider reports them ($.statistics[0].fouls.drawn).
{% enddocs %}

{% docs fouls_committed__provider %}
Fouls the player committed, as the provider reports them ($.statistics[0].fouls.committed).
{% enddocs %}

{% docs penalty_scored__provider %}
Penalties the player scored, as the provider reports them ($.statistics[0].penalty.scored).
{% enddocs %}

{% docs penalty_missed__provider %}
Penalties the player missed, as the provider reports them ($.statistics[0].penalty.missed).
{% enddocs %}

{% docs penalty_saved__provider %}
Penalties the player saved, as the provider reports them ($.statistics[0].penalty.saved).
{% enddocs %}

{% docs team_season_sk %}
Surrogate key over (team_sk, season_sk): one team's one competition-season. Generated once in
int_team_season__metrics and carried unchanged everywhere else it appears.
{% enddocs %}

{% docs season_games_played__whole_season %}
Finished matches the team played in the season: games_played at the season's final matchday
(the last row of int_team_season__metrics_cumulative for this team-season). NULL only where the
team-season is withheld against the provider's standings. A team-season row exists only once the
team has played at least one match.
{% enddocs %}

{% docs stat_coverage_season_games %}
Games this season with a shots-on-target stat line present for the team — the coverage count
the shots-on-target rates are gated on and divide by, instead of games played. At most
season_games_played, and fewer wherever the provider's stat line is missing or the match was
awarded rather than played. NULL only where the team-season is withheld.
{% enddocs %}

{% docs player_stat_coverage_season_games %}
Games this season with a player-derived team stat line present (at least one player row for the
team that match) — the coverage count the player-derived team rates divide by
(passes_key_per_match, tackles_per_match, interceptions_per_match, blocks_per_match,
defensive_actions_per_match, duels_per_match, duels_won_pct). At most season_games_played.
NULL only where the team-season is withheld.
{% enddocs %}

{% docs games_with_team_stats__season %}
Games in the season that carry a team statistics line — at most games played, and fewer
wherever a match was awarded (a technical loss or walkover has no stat line and never will) or
the provider sent none. The denominator of the team-feed per-match rates on the same row,
exposed so a rate can be multiplied back out. NULL only where the team-season is withheld.
{% enddocs %}

{% docs wins_sum_season %}
Matches the team has won this season, counted from the match result. Totalled over the season.
NULL only where the team-season is withheld.
{% enddocs %}

{% docs draws_sum_season %}
Matches the team has drawn this season, counted from the match result. Totalled over the
season. NULL only where the team-season is withheld.
{% enddocs %}

{% docs losses_sum_season %}
Matches the team has lost this season, counted from the match result. Totalled over the season.
NULL only where the team-season is withheld.
{% enddocs %}

{% docs total_shots_sum_season %}
Shots the team took, from its cleaned statistics line, summed over its played matches this
season.
{% enddocs %}

{% docs opponent_total_shots_sum_season %}
Shots the team's opponents took, from their cleaned statistics lines, summed over the team's
played matches this season.
{% enddocs %}

{% docs shots_on_goal_sum_season %}
Shots on target the team had, from its cleaned statistics line, summed over its played matches
this season.
{% enddocs %}

{% docs opponent_corner_kicks_sum_season %}
Corner kicks the team's opponents won, from their cleaned statistics lines, summed over the
team's played matches this season.
{% enddocs %}

{% docs passes_accurate_sum_season %}
The team's passes that reached a teammate, from its cleaned statistics line, summed over its
played matches this season.
{% enddocs %}

{% docs passes_total_sum_season %}
Passes the team attempted, from its cleaned statistics line, summed over its played matches this
season.
{% enddocs %}

{% docs season_matchdays_used %}
Count of distinct matchday labels (round_name) among the team's finished matches this season,
from int_legs__team_match. Can differ from season_games_played where more than one of the
team's matches shares a round_name. NULL only where the team-season is withheld.
{% enddocs %}

{% docs unbeaten_run %}
The team's current run of consecutive matches without a loss, counting back from its most
recent match this season and stopping at the first loss. Equals matches_in_season if the team
has not lost all season. Never NULL.
{% enddocs %}

{% docs win_run %}
The team's current run of consecutive wins, counting back from its most recent match this
season and stopping at the first non-win (draw or loss). Equals matches_in_season if the team
has won every match this season. Never NULL.
{% enddocs %}

{% docs winless_run %}
The team's current run of consecutive matches without a win, counting back from its most recent
match this season and stopping at the first win. Equals matches_in_season if the team has not
won all season. Never NULL.
{% enddocs %}

{% docs clean_sheet_run %}
The team's current run of consecutive matches without conceding, counting back from its most
recent match this season and stopping at the first match it conceded in. Equals
matches_in_season if the team has not conceded all season. Never NULL.
{% enddocs %}

{% docs scoring_run %}
The team's current run of consecutive matches in which the team scored, counting back from its
most recent match this season and stopping at the first match it failed to score in. Equals
matches_in_season if the team has scored in every match this season. Never NULL.
{% enddocs %}

{% docs played__team_season %}
Finished matches from mart_team_season; NULL when no standings rollup exists for the
team-season.
{% enddocs %}

{% docs round_name %}
The round this match belongs to, as the provider's round text (for example 'Regular Season - 12'
or 'Quarter-finals'); where the provider files the match under another round's name, the
organiser's round from the fixture_round_corrections seed. Free text whose shape varies by
competition, so it reads well and sorts badly — never parsed into a value here.
{% enddocs %}

{% docs competition_type %}
The competition's type (domestic_league, domestic_cup, continental_cup, world_championship, …),
resolved from league_code through dim_league; joins competition_types.
{% enddocs %}

{% docs entity_type %}
Whether the competition this row belongs to is club or national-team football: `club` or
`national`, resolved from league_code through dim_league. Never NULL for a tracked competition,
since dim_league tests its entity_type not null. A NULL means dim_league does not know the row's
competition. The not_null tests on the match-leg and form models treat that as a defect.
{% enddocs %}

{% docs result %}
The match outcome from this row's team's perspective: W (win), D (draw), or L (loss), compared
from the match's own final scoreline, or the team the league awarded it to where it set no score.
{% enddocs %}

{% docs opponent_corner_kicks__leg %}
Corner kicks won by the opponent in this match, from the opponent's cleaned statistics line —
the mirror of the team's own corners.
{% enddocs %}

{% docs yellow_cards__leg %}
Yellow cards shown to this team in this match, from its cleaned statistics line.
{% enddocs %}

{% docs red_cards__leg %}
Red cards shown to this team in this match, from its cleaned statistics line.
{% enddocs %}

{% docs has_stat_line %}
TRUE where the provider sent a statistics line for this team in this match with at least one
value in it, cards included.
{% enddocs %}

{% docs opponent_shots_on_goal__leg %}
Shots on target by the opponent in this match, from the opponent's cleaned statistics line — the
mirror of the team's own shots_on_target.
{% enddocs %}

{% docs team_name %}
The team's display name: the provider's value with the team_name_overrides corrections already
applied in base, as dim_team publishes it. Every copy of this column elsewhere carries that
same value for the row's team.
{% enddocs %}

{% docs team_logo_url %}
The path of the team's crest on this site, as dim_team publishes it ("/crests/teams/{id}-104.webp"),
copied unchanged wherever a team is shown. NULL when no crest is stored for the team.
{% enddocs %}

{% docs team_country %}
The country the team is registered in, canonicalised and reconciled against dim_country in
base, as dim_team publishes it. NULL when neither the provider row nor `team_country_corrections`
gives one, and when it changed between deliveries with no correction to settle it.
{% enddocs %}


{% docs stats_need_research %}
True where more than 8% of the competition-season's player-match rows of final matches were
corrected or left blank. Its player and team boards are then withheld.
{% enddocs %}


{% docs country_needs_research %}
True where the team has no country. Either no delivery gave one, or its country changed between
deliveries and no team_country_corrections row settles it, so it is withheld.
{% enddocs %}

{% docs player_name %}
The player's display name as the provider gives it, with text sent in the wrong character set
repaired. dim_player publishes it, and it is copied unchanged wherever a player is shown.
{% enddocs %}

{% docs player_photo_url %}
The player's photo URL as dim_player publishes it, copied unchanged wherever a player is shown.
NULL when no photo is ingested for the player.
{% enddocs %}

{% docs player_nationality %}
The player's nationality as dim_player publishes it: the country's name in dim_country, whatever
spelling the provider sent. NULL when none is ingested for the player.
{% enddocs %}

{% docs player_birth_date %}
The player's birth date as dim_player publishes it, parsed from the provider's birth date
field. NULL when that field was missing, not parseable or impossible (under 13 years before the
record was ingested); age is derived at render time and never stored.
{% enddocs %}

{% docs opponent_name %}
The opposing team's display name for this row's fixture, denormalised from dim_team via
opponent_team_sk.
{% enddocs %}

{% docs opponent_logo_url %}
The path of the opposing team's crest on this site for this row's fixture, denormalised from
dim_team via opponent_team_sk. NULL when no crest is stored for the opponent.
{% enddocs %}

{% docs goals_total__leg %}
Goals this player scored in this match, penalties included and own goals not, from the cleaned
per-player statistics.
{% enddocs %}

{% docs goals_assists__leg %}
Assists this player registered in this match, from the cleaned per-player statistics.
{% enddocs %}

{% docs shots_on__leg %}
Shots on target this player took in this match, from the cleaned per-player statistics.
{% enddocs %}

{% docs position_code__leg %}
The player's position for this match: G, D, M or F, as the cleaning rules take it from the
provider. NULL where the provider gives no position.
{% enddocs %}

{% docs is_home__own_fixture %}
True when team_sk is the home side of this row's own fixture, following the provider's nominal
home/away assignment — a match played at a neutral venue still has one side marked home.
{% enddocs %}

{% docs window_type__season_record %}
Which season this row's cumulative record is drawn from: `season_to_date` for the
competition-season the row belongs to, or `prev_season` where a mart falls back to the previous
season because the team or player has not yet played in this one. The intermediate season
records carry only `season_to_date`.
{% enddocs %}

{% docs appearances__season_to_date %}
Finished matches the player actually played (minutes greater than 0) in this
competition-season, summed across every club the player turned out for that season. A squad
member named but never brought on counts 0 rather than being excluded. NULL when a match's
minutes are unknown or a club has a match with no player data at all.
{% enddocs %}

{% docs minutes__season_to_date %}
Total minutes played in this competition-season, summed across every club the player turned out
for that season. NULL when a match's minutes are unknown or a club has a match with no player
data at all.
{% enddocs %}

{% docs substitute_appearances %}
Appearances that came off the bench: matches where the player was listed as a substitute and
still recorded minutes greater than 0. Excludes a named substitute never brought on, so
substitute_appearances plus starts accounts for every appearance. A confirmed or researched team
sheet decides where it names the player; elsewhere the stat line does. NULL when a match's minutes
are unknown or a club has a match with no player data at all.
{% enddocs %}
