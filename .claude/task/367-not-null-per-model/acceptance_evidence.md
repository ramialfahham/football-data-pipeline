# Evidence — one not-null test per model

## Coverage: the parsed manifests of main and this branch

`dbt parse` of main (76ea36c7) and of this branch, compared node by node:

- not_null tests on main: 1,044 (model, column, where) triples.
- not_null_columns entries on this branch: 1,044, the same triples; none missing, none extra.
- not_null_columns tests: 191, at most one per model or seed; none carries a `where`, a severity
  other than error, or store_failures.
- The other 1,167 tests: identical nodes and configs on both.
- Models 151, seeds 40, sources 12 on both.

## The test catches NULLs, and a `where` limits it to its rows

Read-only queries against prod, the compiled test unchanged except for one column nulled on a
fingerprint-chosen part of the rows:

| model | column nulled | rows nulled | of them in the column's `where` | test returned |
|---|---|---|---|---|
| fct_fixture_player_stats | team_sk | 2,242 | 2,242 (no `where`) | team_sk, 2,242 |
| mart_leaderboards | fixture_sk | 65,702 | 23,222 (`window_type = 'match'`) | fixture_sk, 23,222 |

Unmutated, both tests return no rows.

## Billed bytes, dry runs against prod

| scope | before | after |
|---|---|---|
| mart_leaderboards | 16 queries, 707 MiB | 1 query, 535 MiB |
| fct_fixture_player_stats | 6 queries, 148 MiB | 1 query, 137 MiB |
| every not-null check | 1,044 queries, 12.00 GiB | 191 queries, 4.79 GiB |

The before total matches the 11.9 GiB the nightly billed for not_null tests. The saving is about
7.2 GiB a night; the 3.5 GiB the checks scan stays.
