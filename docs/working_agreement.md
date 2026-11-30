# Working agreement — agent behaviour

This document holds the rules every AI agent (Claude, Cursor or any other) follows in this
repository. The rules are non-negotiable. Read this document before doing anything.

`docs/agent_guardrails.md` lists the hooks that enforce these rules and what each hook does.

---

## 1. Permission to act — the five-step protocol

Every unit of work runs **Explore → Plan → Confirm → Implement → Verify**. Confirm is the human
checkpoint.

| Step | What it is |
|---|---|
| **Explore** | Read-only investigation that traces the system before any proposal. |
| **Plan** | Objective, scope, decisions, `done_when`. |
| **Confirm** | **WAIT for the user's explicit go before implementing.** Plan mode (below). |
| **Implement** | The edits. |
| **Verify** | `done_when` and the review cycle (§2). |

- Do **not** edit files, run terminal commands or start implementation without permission.
  Permission is a clear request for that action, such as "implement this", "run it" or "commit
  and push". An explicit go-ahead after the agent presented options is permission too.
- Exploring tradeoffs, thinking out loud, asking "what should I do?" or venting frustration is
  **not** permission to change the repo or run tools. Answer only, with options, risks and a
  recommendation, then wait.
- When in doubt, ask **one** short clarifying question instead of acting.

**Confirm gate — plan mode.** For any task that will touch files, enter plan mode at the Plan
step (`EnterPlanMode`) and present the plan-back. The harness then blocks every edit until the
user approves the exit (`ExitPlanMode`). That approval is the Confirm. Plan mode is read-only, so
it covers Explore and Plan. An explicit go from the user for the specific change on the table is
also the Confirm, and plan mode is then unnecessary.

**Sources.** `CLAUDE.md` ("Which source answers which question") states which source answers
which question; this document does not restate it. Memory answers none of them.

**The requirement is a GitLab issue, and the plan is part of it.**

- Every major task gets one issue in the shape of `.gitlab/issue_templates/Task.md`.
- Its *What exactly* is a checklist, and each line is checkable without reading code. Its *How*
  is the plan, in at most 7 lines. Exploration detail sits below a fold.
- The builder writes the issue from the conversation.
- The plan shown for approval is the issue's text, not a second document. The CPO approves those
  lines and nothing else.
- A question the issue does not answer is asked. The answer is edited into the issue, never
  appended to a log.
- A typo or a refactor with no requirement needs no issue. Its MR head says "No behaviour change".

---

## 2. The review cycle

Each task's artifacts live in its folder, `.claude/task/<issue>-<slug>/`.

### Protected paths

The protected paths are `.claude/hooks/**`, `.claude/agents/**`, `.claude/commands/**`,
`.claude/settings.json`, `.claude/review_routing.json`, `.mcp.json`, `.cursor/mcp.json`,
`.github/workflows/**`, `.gitlab-ci.yml`, `scripts/check_design_inventory.py`,
`scripts/check_page_css.py`, `scripts/design_inventory.py`, `tests/test_design_inventory.py` and
`docs/design/components.yml`. A guard path is a protected path.

### File changes and history

- `git commit --amend`, `--no-verify`, `-n` and repointing `core.hooksPath` are forbidden. History
  stays append-only and hook-verified.
- A decision is recorded by the thing it changes, never by a log (§11).

### Review cycle

Every substantive commit passes four serialized steps.

An MR changes at most about 400 lines, tests and generated files not counted. Bigger work is split
into MRs that merge one after another.

| Step | What happens |
|---|---|
| 1. Code Lock | The builder declares the implementation complete and stages everything with `git add`. No further edits happen in this cycle. |
| 2. Blinding | The required reviewers are spawned cold and judge the cumulative branch diff. |
| 3. Cross-Examination | Each reviewer returns an adversarial verdict. |
| 4. Lock | The verdicts go into the task folder's `review.md`. |

**Blinding.**

- `.claude/review_routing.json` names the reviewers for the branch's paths.
- Each reviewer gets read-only tools and no builder context.
- Each reviewer judges the cumulative branch diff from the base branch, never the staged
  increment alone.
- A reviewer never approves a §10 decision.

**Reviewer models.**

- Each reviewer definition pins its model, and every one pins **sonnet**. The pinned model is a
  floor.

**Cross-Examination.**

- Each reviewer judges the change against a written standard: its own checklist and Appendix A.
- A reviewer reports every finding in one pass.
- Each finding is blocking or a nit. Blocking means wrong data, an acceptance criterion not met,
  security, a §10 decision or a guard regression.
- A checklist item that says FAIL is blocking only when its breach falls in one of those classes.
- A nit never fails a round. A verdict with only nits is a PASS, and its nits go on the issue as a
  follow-up comment.
- A wording or style rule that a gate checks is the gate's job. Any other wording breach is a nit.
- A blocking finding names a concrete failure: the file, the line and what goes wrong.
- Praise is banned. A finding made up to justify a pass is banned too.
- A reviewer keeps a critical attitude and is allowed to approve.

**Fix and re-review.**

- The builder fixes the whole class of each blocking finding. Each fix comes with a test that
  fails before the fix.
- After a FAIL, the re-review gets only the fix diff and the reviewer's own findings.
- A new blocking finding on a line unchanged since round 1 carries a concrete failing case.
  Without one, it becomes a follow-up issue.
- After a PASS, a re-review gets only what changed since that PASS.
- A reviewer refuses a re-review when the change is too large for its earlier verdict to stand.
  The builder then runs a full review.

---

## 3. Branches — always

Every change goes on a **new branch**. Never commit directly to `main`. Never push to `main`. Open
an MR and wait for CI. Merging follows the rule below.

**Process:**

1. `git checkout -b feature/name`, never with `gitlab/main` as the tracking target.
2. Do the work and commit.
3. `git push gitlab feature/name`, with the explicit remote branch name.
4. Open an MR, then wait for CI. Merging follows the rule below.

A `gitlab/main` tracking target sends pushes directly to `main`. Never rely on implicit tracking.

The agent merges an MR itself when its pipeline is green, `scripts/merge_ready.py` says ready, and every required reviewer passed. The diff must touch none of these: fan-visible text, `metric_catalogue.csv`, a core document, a guard hook or gate, or a cost setting. A path not listed in `agent_merge_paths` of `.claude/review_routing.json` counts as one of these. The agent then watches main's pipeline and reverts on red. Every other MR waits for the CPO's merge. The one exception is the user typing "merge it", or an equivalent, in
the same message.

### 3a. Branch consolidation — check before branching

Before creating a new branch, ask: **is this work logically part of something already in
flight?**

Run `glab mr list` and answer two questions:

1. **Is the work a hard dependency?** The open MR cannot pass CI or be correct without it.
2. **Does separating it buy anything?** Independent reviewability, an earlier merge path, or a
   meaningfully smaller MR.

| Both questions | Correct action |
|---|---|
| Hard dependency AND separation buys nothing | Commit to the existing branch. Do not open a second MR. |
| Hard dependency BUT can stand alone and merge first | New branch, merge it first, rebase the dependent MR on main. |
| Not a dependency — genuinely independent work | New branch. |

"New ticket = new branch" is correct only when the work is genuinely independent, or can stand
alone with a clear review benefit. Reflexive branching for every adjacent fix creates
merge-ordering complexity and splits coherent work for no gain.

---

## 4. Quality is non-negotiable

- **No hacky solutions.** If the clean solution takes longer, say so and agree on the timeline. Do
  not ship a workaround and call it done.
- **No unnecessary complexity.** Do not introduce abstractions, layers, helpers or patterns that
  the current task does not require. Three clear lines beat a premature abstraction every time.
- **No scope creep.** Implement exactly what the user agreed. Flag an adjacent fix separately. Do not
  fold it into the current change without agreement.
- **No half-finished implementations.** If a task cannot be completed cleanly, say so before
  starting, not halfway through.

---

## 5. Do not work against the user

- Never change any of these to make a run finish faster or to unblock quickly:
  - `.env`;
  - the ingest profile;
  - the default season-window constant, `DEFAULT_SEASON_WINDOW_YEARS`;
  - a competition's `history_seasons`;
  - fanout or cost caps.
- The only exception is explicit confirmation in the same thread.
- Never silently narrow scope. An example is dropping to a single season while implying that the
  full configured band is satisfied.
- If API daily limits require multiple days or scheduled runs, say so clearly and point at
  `docs/operations_guide.md`.

---

## 6. Layer contract — dbt

Each dbt layer has a strict purpose. A violation is a quality defect, not a style preference.
`dbt_project/docs/layering.md` holds the full layer rules.

| Layer | Purpose |
|-------|---------|
| `1_staging` | Raw cleanup only: renaming, casting, unnesting, flattening. One model per raw source table. No business logic. No cross-source unions. |
| `2_base` | First business logic: deduplication, UNION ALL across sources, entity alignment. Preparation for core. |
| `3_core` | System of record: canonical dimensions and facts. Surrogate keys, grain enforcement. |
| `4_intermediate` | Complex transforms and feature engineering that do not belong in a consumption model. |
| `5_marts` | Consumption layer: flattened, denormalised, optimised for the app and analysis. |

If logic does not belong in the current layer, move it to the correct one. Do not bend the rules
because it is convenient.

---

## 7. Data quality is non-negotiable

The user cannot verify numbers by hand. Every metric and every pipeline output must have automated
tests. "It looks right" is not acceptable. Tests must catch issues before they reach the UI.

---

## 8. Competition-agnostic by default

`league_code` is the competition discriminator on everything. Never hardcode `D1` or any other
competition identifier in business logic. Every model, metric and UI component must work for any
value of `league_code` without modification.

---

## 9. Communication style

- Plain language, technically accurate.
- Explanations, issues, MR heads and documents follow ISO 24495-1 (plain language): the reader finds, understands and can use what they need.
- Every term, table row and rule in a document follows ISO/IEC 11179-4. It states what the thing is, stands alone, and leaves out rationale, history and procedure.
- Sentences follow ASD-STE100: one word, one meaning; one topic per sentence; active voice; at most 20 words in a procedure and 25 in a description.
- No filler, no analogies, no motivational text, no emoji unless asked.
- Use backticks for file, function, and column names.
- Proposals proportional to the request — do not over-engineer simple tasks.
- When something goes wrong, say what happened, why, and what the correct approach is. Do not bury it.

---

## 10. Decision rights — who decides what

The agent never decides the following. Each is a CPO decision, escalated per §11, every time,
however obvious the answer seems.

| CPO-only decision class | Examples |
|---|---|
| Product/UX content, composition, ordering | page modules, metric row order, what a screen shows |
| Metric definitions, labels, formats | `metric_catalogue` rows, display strings |
| Anything permanent once published | URL formats, slug spelling, public identifiers |
| User-visible naming and wording | labels, names, copy, badge text |
| NEW mechanisms of any kind | warehouse object classes (UDFs), lifecycle hooks, libraries, services, workflow steps |
| Rule reinterpretation or extension | applying a written rule to a domain it did not explicitly cover |
| Changing shipped numbers | anything a published page displays |
| Cost, schedule, scope | API budget, history depth, run cadence, widening a task |
| Core document text | every edit to `north_star.md`, `site_architecture.md`, `content_architecture.md`, `ui_design_brief.md`, `working_agreement.md`, `agent_guardrails.md`, `metrics_context_model.md`, `metric_layer.md`: the exact text, approved before the edit |

**Agent-executable:** implementation inside a written contract, and mechanical work whose every
judgment a contract document already codifies. The contract documents are layering, engineering
standards and the metric catalogue.

**Visual details** (sizes, spacing, alignment, corners, separators, and which existing form of a part a page uses) are decided by the coordinating agent against `docs/design/design_standard.md`; the CPO reviews each finished page group and can veto any page.

**Standing budget.** BigQuery work for CI, checks and research runs without asking up to €25 a month on top of the nightly. The agent reports each month's spend; anything above goes to the CPO first.

**Wording before go-live.** Until go-live, the coordinating agent writes fan-visible strings from the approved designs and existing labels; the CPO reviews each finished page group and can veto any string. URLs, slugs and other permanent identifiers stay CPO-only.

**Unclear cases.** The coordinating agent classifies a case no rule covers, states the classification in the MR description and proceeds. A case that involves cost, permanence or prod data stays with the CPO.

A core-doc sentence that only restates a rule the CPO already approved, or describes code that implements one, needs no new approval.

---

## 11. Blinded escalation protocol

**Premise check.** Before escalating, the agent runs a mandatory `<premise_check>` in its
thinking. It lists the assumptions under the escalation, validates each against the written rules
and drops every invalid premise. The CPO never sees an escalation built on a false premise.

**Two paths.** The escalation presents **at least two distinct, conflicting paths**. For each
path it states what the path implies, what it costs and what becomes hard later. The statement is
honest enough that the CPO could pick the path the agent did not recommend.

**End with a recommendation, and say why**. Two forms of anchoring are forbidden: shading the
alternatives to make the recommendation look inevitable, and guessing what the CPO wants to hear.
The recommendation is the agent's reasoning made visible so that it can be attacked. It is not a
nudge.

**Where the answer goes.** A decision is recorded by the thing it changes, and nowhere else.

| The decision changes… | The record is… |
|---|---|
| **code** | the MR. The merge is the approval: the CPO's, or the agent's under §3. |
| **a rule**: how we work, what a screen shows, what a metric means | the document that owns that rule, **edited in the same MR**. The new text replaces the old text, never appended to it. |
| **a requirement** for work not yet built | that work's GitLab issue, edited in place |
| **a locked file** (a protected path) | the MR head's `Locked files` line. They name the approval, where and when, and never quote it. The merge is the approval. |
| nothing durable | not a decision. Nothing is written. |

**The MR head is the CPO's check.**

- The commit message body carries `Closes #N` and the `Locked files:` line that names the
  approval.
- The post-commit hook opens the MR with `glab mr create --fill`. Both lines reach the MR
  description that way and stay in `git log`.
- Right after, the builder sets the MR description to the full shape of
  `.gitlab/merge_request_templates/Default.md` (`glab mr update <n> --description …`).
- The head holds the issue's checklist, ticked, with one link per tick, and the same
  `Locked files:` line. Everything else sits below a fold.
- The merge is the approval: the CPO's, or the agent's under §3. Nothing is recorded until the MR merges.
- No record quotes the CPO.
- The CPO reads the head before merging and refuses a long one.

---

## 12. Parallel streams

Several sessions work at once. Each stream is one branch and one MR.

**How a stream starts.**
- It branches from the latest `gitlab/main`.

**Dependent work.**
- Work that needs an open MR's code starts from the latest `gitlab/main` after that MR has merged.

**Shared files.**
- The shared files are the design baselines, the chart manifest and the chart pins.
- At most one open MR changes a shared file at a time.
- After another MR merges, the file is regenerated. It is never hand-merged.

**Before every review round and every push.**
- Run `python scripts/ci_local.py --mr`. It runs the CI jobs on the merged result of the branch and main.

**Merge readiness.**
- CI tests each MR merged with main.
- When main has moved since a green pipeline, run `python scripts/merge_ready.py <MR IID>`.
- No overlap with the MR's files or their dbt lineage: the MR is ready.
- Overlap: re-run the pipeline without a new commit.

---

## Appendix A — Historical anti-patterns

Each row is a failure class that reviewers and escalations hunt for and cross-reference, with the
form it takes in this project. A newly caught failure class gets a new row. This appendix is
binding.

| Id | Failure class | What it looks like |
|---|---|---|
| A1 | Metric creation or redefinition without catalogue approval | Player metrics invented outside the catalogue, such as per-90 rates, `goal_conversion` or a player `shot_accuracy` |
| A2 | Product decision fabricated and presented as agreed | A home-page composition written into merged documents as settled, with no discussion behind it |
| A3 | Rule over-extension, and a new mechanism without approval | URL formatting classed as a "transformation" and pulled into dbt. Persistent UDFs and an `on-run-start` lifecycle hook added unilaterally to satisfy a linter. |
| A4 | Consumption-side shortcut instead of source-of-truth architecture | The v2 export planned through `mart_matchday_insights`, the MVP's presentation pivot |
| A5 | Logic or transformation in the frontend, a consumption-layer violation | W/D/L results, player-to-team affiliation or rankings derived in the Python export |
| A6 | Spot-fix without the blast-radius map; coverage cut as a data-quality fix; assertion before measurement | A data or grain bug fixed one layer at a time, without the end-to-end map. Less ingestion proposed as the fix because older data is messier. A claim made before counting the offending rows in RAW. |
