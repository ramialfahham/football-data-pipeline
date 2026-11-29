# Social images of a match

Run these from the repository root, with the repository's Python environment, a Google Cloud login and Microsoft Edge:

| Image | Command | File |
|---|---|---|
| Pre-match | `python design-mocks/social/prematch.py <fixture_slug>` | `design-mocks/social/out/<fixture_slug>/<fixture_slug>_linkedin.png` |
| Post-match | `python design-mocks/social/postmatch.py <fixture_slug>` | `design-mocks/social/out/<fixture_slug>_spielende/<fixture_slug>_linkedin_spielende.png` |

Each image is 1080x1350. Git ignores `out/`.

The post-match image reads the marts only. It is available once the nightly build has loaded the match. Its rows stand in the metric catalogue's order.

A run stops with `REFUSED:` and a reason when it cannot state every value on the image.

The post-match run also stops on these:

- a match that did not end after normal full time
- an awarded result
- goals or team stats that are not recorded
- names or scorers that do not fit the image

**Frozen:** `assets/` holds the templates' own copies of the CSS, the Inter font with its licence, and the logo. A site change does not change an image. The designs, the labels and the metric order change only on request.
