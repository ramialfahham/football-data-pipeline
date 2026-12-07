# Social images of a match, a player or a team

Run these from the repository root, with the repository's Python environment, a Google Cloud login and Microsoft Edge:

| Image | Command | File |
|---|---|---|
| Pre-match | `python design-mocks/social/prematch.py <fixture_slug>` | `design-mocks/social/out/<fixture_slug>/<fixture_slug>_linkedin.png` |
| Post-match | `python design-mocks/social/postmatch.py <fixture_slug>` | `design-mocks/social/out/<fixture_slug>_spielende/<fixture_slug>_linkedin_spielende.png` |
| Player | `python design-mocks/social/player.py <player_sk> --lang de` (or `en`) | `design-mocks/social/out/player_<player_sk>_<lang>/player_<player_sk>_linkedin_<lang>.png` |
| Team | `python design-mocks/social/team.py <team_sk> --lang de` (or `en`) | `design-mocks/social/out/team_<team_sk>_<lang>/team_<team_sk>_linkedin_<lang>.png` |
| League | `python design-mocks/social/league.py <league_code>` (e.g. `PL`), or `--all --pdf` for the five leagues and one carousel PDF | `design-mocks/social/out/league_<league_code>/<league_code>_deserved_en.png`, carousel `design-mocks/social/out/league_deserved_carousel.pdf` |
| Position matrix | `python design-mocks/social/matrix.py` | `design-mocks/social/out/matrix/top7_matrix_en.png` |

Each image is 1080x1350. Git ignores `out/`.

The post-match image reads the marts only. It is available once the nightly build has loaded the match. Its rows stand in the metric catalogue's order.

The player image compares a player in the featured season, in the position and pool of the Player page. Its rows are the key player metrics, in the catalogue's order. The crest and the club are the current club. They can differ from the club of that season, so look at them before you post.

The team image shows a team in its featured season. It has the deserved points of the Team page and seven season values against the league. In every row, further right and 1st mean the higher value, goals against and shots on target against included. Its chart draws the line that the served deserved points lie on. The team's name and gap value stand where they cover no other team's dot.

A run stops with `REFUSED:` and a reason when it cannot state every value on the image.

The post-match run also stops on these:

- a match that did not end after normal full time
- an awarded result
- goals or team stats that are not recorded
- names or scorers that do not fit the image

The player run also stops on these:

- a goalkeeper, because the Player page compares goalkeepers on other metrics
- a featured season that is not a club season
- a player who is not ranked: under the minutes floor in the position, or player stats that are withheld
- a player without a ranked value in one of the rows
- a position without a word in the language
- in German, a nation that `GERMAN_NATIONS` in `player.py` does not list
- names or lines that do not fit the image

In German, add a nation to `GERMAN_NATIONS` to draw its players. The site has no German nation names.

The team run also stops on these:

- teams of the league with unequal match counts, because one line on season points is then wrong
- served deserved points that do not lie on one straight line, because the warehouse capped one of them
- a league without deserved points, for example a cup or a table in several groups
- team stats that do not cover every match of the team
- a table that holds other points for the team than its results give, for example after a points deduction
- a table without a row that counts all the team's matches
- points that differ from the deserved points by another value than the served difference
- a team without a ranked value in one of the rows
- a chart without a place for the name and gap value that leaves every dot visible
- names or lines that do not fit the image

The league image is the Deserved points table of the competition page, in English, for the league's latest season with deserved points in `mart_team_profile`. Its teams stand in the served deserved order. When the teams' match counts differ, the kick line names the range, for example "Matchdays 13–14". The run stops when a team lacks a value or a rank does not follow from the deserved points. The column heads are in `HEADS` in `league.py`, because the site has no short forms of them yet.

The position matrix is in English and names the leader per position and metric across the seven leagues in `LEAGUES` in `matrix.py`, per 90 minutes, from `mart_player_competition_benchmarks`. A player whose metric is blank in that mart is not ranked and does not stand in the grid. The run stops when a cell has no leader, a leader has no club, a league is missing or the leagues are not in one season.

**Frozen:** `assets/` holds the templates' own copies of the CSS, the Inter font with its licence, and the logo. A site change does not change an image. The designs, the labels and the metric order change only on request.
