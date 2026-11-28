# Review — claude/362-shot-reach — 2026-11-28

diff_sha256: 511d6b8c9448fbd81168afa793d1888db4d37066c76e3c5ca48693257b51f6be

rounds: 1

## cto-reviewer
VERDICT: PASS
findings:
risks_checked:
- Loosening: skipping header labels only shrinks what the reach can click; a chart reachable only through the header still fails as "no tab shows it" or "no tab shows a scatter plot".
- No pin, baseline or fixture changes; tests/fixtures/chart_screenshots/ is not in the diff.
- .site-header is the real header element; the test asserts the planted radio exists, so it cannot pass vacuously.
- No new mechanism, dependency, credential or recurring cost beyond two page loads in validate:ui.
- The script and its test are not protected paths; decisions_taken declares the header skip as an engineering call.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] test precondition: tests/test_check_chart_screenshots.py::test_finding_a_chart_leaves_the_headers_theme_choice_alone[REACH_JS] - if the strip chart were shown on load, REACH_JS would return before clicking and the case would pass with or without the fix; nothing pins that it starts hidden.
risks_checked:
- label[for]:not(.site-header *) is supported by the Playwright Chromium and is applied to both loops.
- On main the header holds no label[for], so the reach clicks the same labels and the screenshots stay the same.
- The test fails closed when the planting matches nothing or the id already exists; the planted label is the first label[for] and is clicked first without the fix.
- found not in (None, False) requires the chart to still be found while the header is skipped.
- No other script clicks every label; the script only reads dist and writes artifacts, so reruns are safe.
- The test file already runs in validate:ui under needs_site.
- No dependency, lockfile, credential, workflow permission, build output, hosting config or guard hook change.

## escalations
(none)
