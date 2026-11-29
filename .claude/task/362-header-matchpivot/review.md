# Review — claude/362-header-logo-matchpivot-6a163d

diff_sha256: 5cccdf62e4d79c6d99386657f7bb8a3724dee8923de72a3a46a56eb777ca0420

rounds: 5
rounds_cap_override: approved in chat, 28 Nov 2026

## bi-analyst-reviewer
VERDICT: PASS
findings:
- [nit] stale-description: site_v2/src/lib/kickoffZone.mjs:4, site_v2/src/lib/kickoffZone.test.mjs:79 — the module header and one test title still say a list keeps its served order, while `fileRows` sorts a headed list by its zone day
- [nit] evidence-gap: .claude/task/362-header-matchpivot/rendered_page_evidence.md — no observation covers a row whose time is not set, because the committed sample has no such fixture, so only unit tests cover it
risks_checked:
- Day-heading order with an untimed row among timed rows: `fileRows` stable-sorts a headed list by zone day, ties in served order, a dayless row keeping the day of the row before it, so each day is headed once in date order. The new Los Angeles node test was traced by hand, not run.
- Every headed list (MatchdaySchedule, NextMatches, HeroFixtures, TeamFixtureGroup) is served in ascending kick-off order; no newest-first list goes through the sort.
- Repeat runs and zone changes start from the served order through `kofAt`; the fold count stays the build's.
- Matches page groups have no day heading, so nothing is reordered there.
- An untimed row's zone label is the fan's; its TBC copy is unchanged; a status tag leaves no label to rewrite.
- 00_overview.md, the MatchRow comment and the module behaviour agree; no new string, metric or field binding.
- The rendered evidence for the Matches page in five zones and the Bundesliga rounds in Tokyo is consistent with the sort leaving ordered timed lists unchanged.

## cto-reviewer
VERDICT: PASS
findings:
- [nit] decision-authority-wording: the MR head's list-ordering line — it did not say whose call the ordering rule is
- [nit] protected-override-rows: .claude/task/362-header-matchpivot/contract.md:77-81 — `protected_override` names fewer docs/design/components.yml rows than the branch changes; the MR head names them all, and the merge approves that list
risks_checked:
- The change since the round-4 PASS touches 00_overview.md, MatchRow.astro, kickoffZone.mjs, its node test and test_kickoff_zone_362.py; none is a guard path, and contract.md and components.yml are unchanged.
- No new mechanism: the sort and the restore of served order are part of the declared client zone script.
- No new dependency, cost, credential, permission or hook, gate or CI change.

## fixes
- A match with no confirmed kick-off was filed under the zone day while its match header keeps the served date | sweep: grep of site_v2/src for data-ko, data-day and data-kotz; MatchRow marks an untimed row with its served day and Masthead zone-formats only a timed match | test: tests/test_kickoff_zone_362.py::test_only_a_timed_match_row_follows_the_zone_and_an_untimed_one_keeps_its_served_date
- Day headings repeated out of date order when an untimed row stood among timed rows | sweep: grep of site_v2/src for DateHeading, fxgroup and fileRows; all four headed lists are re-filed through fileRows | test: site_v2/src/lib/kickoffZone.test.mjs

## escalations
(none)
