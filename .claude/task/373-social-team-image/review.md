# Review — claude/373-social-team-image — 2026-11-30

diff_sha256: 6ea63a1e0d555eeb85b106d4f12ef518975f49d473904926bc34cc568000b724

rounds: 2

## bi-analyst-reviewer
VERDICT: PASS
findings:
- [nit] marker hides a near-coincident dot: design-mocks/social/team.py `circle class="mine"` r=5.5, design-mocks/social/assets/team.css halo — Newcastle and Hull hide each other's dot on their own images (near-equal data)
- [nit] label sits away from what it labels: design-mocks/social/team.py NAME_PLACES, GAP_PLACES, label_places — the Ipswich and Coventry names are nearer a grey dot than the team's own; the Manchester City and Bournemouth gap values sit on the other side from the gap line
- [nit] old saved data gives a traceback: design-mocks/social/team.py `data["standings"]` in model() — a data.json saved without standings, passed with `--data`, raises KeyError instead of `REFUSED:`
- [nit] footnote capacity: design-mocks/social/team.py footnote join and fit check — a second short-count row likely does not fit (not measured), so the fit check would refuse the league
- [nit] unit missing: design-mocks/social/team.py `cards` — the first card has no "per match"
- [nit] wrong refusal reason: design-mocks/social/team.py served_line and the matching README line — a league with a forfeit is reported as capped
- [nit] percentage rows without volume: design-mocks/social/team.py METRICS — the three percentage rows show no counts; the design is approved, no change asked
risks_checked:
- Renders of 19 teams: no name or gap value covers another team's dot or crosses a visible gap line, and no label is clipped.
- Label placement code and the FIT_SCRIPT dot check as the backstop, by reading: with no free place the run refuses.
- Points deduction: check_table_points against mart_standings refuses a deducted or stale table row; README and test match.
- Not run by the reviewer: tests, generator, Edge fit check, ci_local, pixel comparison, BigQuery.

## fixes
- chart labels hide other teams' dots | sweep: both text labels of the chart (team name, gap value) are placed against every other team's dot and the gap line, and the Edge fit check measures their drawn boxes against every other dot | test: tests/test_social_team.py::test_no_label_stands_on_another_teams_dot
- wrong points beside the official place after a points deduction | sweep: the header values were traced to their source; the points come from results and the place from the table, so the points are checked against mart_standings | test: tests/test_social_team.py::test_a_points_deduction_stops_the_run

## escalations
(none)
