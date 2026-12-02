{% docs metric_catalogue %}
Every metric we compute, one row per metric and entity (a team or a player). A row holds what the
metric means (description) and how it is computed (base_relation, numerator_expr, denominator_expr,
computation_kind). It also holds the key of its name (label_i18n_key) and which way is better
(direction, interpretation). How it is shown is format, metric_group, metric_group_order,
metric_order and is_key_metric. Every
model that computes a metric follows its row's formula. A row is window-free: which matches a
metric counts, and when its value is blank, are the rules below, never part of a row.

How every metric is computed:

- R1 A metric with a formula is that formula summed over the matches of its window: a ratio is a
  sum over a sum, never an average of match ratios.
- R2 A window chooses matches; it never makes a new metric.
- R3 A forfeit (AWD/WO) is a result awarded without the match being played. It counts in
  points_won, goals and goals_against and in the counts of matches, wins, draws and losses, as the
  league table counts it; every other metric counts played matches only. No player appears in a
  forfeit. A league match level at full time and decided by a shoot-out gives the shoot-out winner
  2 points and the loser 1.
- R4 A metric is blank when any match it counts lacks an input.
- R5 A ratio over zero is blank.
- R6 A team's year-over-year covers all the club's competitions. A player's covers all club
  competitions at any club. Both compare this season so far against the whole of last season.
  Either is blank when either side is.
- R7 Results the league publishes (the score, the league table) are taken as published, never
  computed. The one exception: teams level on points stand in the order of the league's own
  tie-break rule. A count of results or a playing-time fact (minutes, starts) is a fact, not
  a catalogue metric.

A metric computed by a model (deserved points and its ranks, the contribution share, the league
position) is described on that model. A row that varies by window names its window in its
window_type column.
{% enddocs %}

{% docs ranking_rules %}
Who enters a ranking or a benchmark. A player's minutes and attempts floors grow with the
matches his team has played, then stop: the minutes floor is half of his team's minutes so far, up
to 270 minutes, and an attempts floor is 1 attempt for each match his team has played, up to 10
attempts. A player who changed club counts the matches of his last club. A player enters a rate
ranking from the minutes floor, the finishing one also from 1 shot on target for each match his
team has played, up to 10 shots on target, and the pass-accuracy and finishing rankings are for
outfield players. A percentage ranking also needs its attempts floor. The attempts are shots for
shooting accuracy, dribbles for dribble success, duels for duels won and shots on target faced for
save percentage. Only goalkeepers enter the goals-against ranking. A team enters a ranking from
its first finished match. A ranking that lists the most first leaves out a zero, except on a
difference, where zero is a value. A board is shown only when every team or player in its field
has a value. A competition-season with a match missing the input has no board of that metric. A
player enters a benchmark from the minutes floor in a position, the finishing one also from 1 shot
on target for each match his team has played, up to 10 shots on target, there; a benchmark compares
players of one position group, goalkeepers on saves, goals against and passing and outfield players
on every other metric. A team enters a benchmark from 1 finished match.
{% enddocs %}

{% docs window_type__form %}
Which matches the window holds. `last_5`: the team's last five finished matches before the
fixture, across its club or its national-team competitions, for a club this season's only.
`tournament_to_date`: every finished match of the team in this tournament edition before the
fixture. `qualifiers`: before the team's first match of a tournament, every finished match of the
team in that tournament's qualifying competitions. `match`: the fixture itself, once played; the
window of one on that match's page. The player tables and the form list leave it out.
{% enddocs %}
