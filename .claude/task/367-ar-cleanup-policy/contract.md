# Task contract — the repo describes the live Artifact Registry cleanup policy

objective: >
  Make the policy file and the runbook describe the cleanup policy that the repository
  cloud-run-source-deploy has. Docs and config only. No Google Cloud change.

refs: >
  #367. The brief of the coordinating session, 29 Nov 2026.

scope_paths:
  - .claude/task/367-ar-cleanup-policy/
  - deploy/site/cleanup-policy.json
  - deploy/nightly/cleanup-policy.json
  - deploy/nightly/README.md
  - tests/test_no_decision_history_in_docs.py
  - tests/test_sentence_length_in_docs.py

depends_on:
  - none: no merge request is open

shared_files:
  - none: no design baseline changes

approved_design:
  - none: no page output changes

decisions_taken: >
  The cleanup policy is applied on cloud-run-source-deploy for every package (approved in chat,
  2026-11-29). The authority for what the text says is the live repository, read with
  `gcloud artifacts repositories describe` and `list-cleanup-policies` on 29 Nov 2026: three
  policies, dry run disabled. keep-latest-five-per-package keeps 5 versions of every package.
  keep-images-a-job-pins keeps tags that start with `pinned-`. delete-older-images deletes any
  image older than 604800s, which is 7 days. Also read live: the job fdp-freshness runs a digest
  of the fdp-nightly package, and that digest has the tag pinned-fdp-freshness.
  The policy file moves to deploy/nightly/, because the policy covers every package, next to
  alert-policy.json and the runbook. Its content is the live JSON.
  The runbook section is no longer part of the fdp-site section, for the same reason. It holds the
  policy, the apply command and the pinned- rule, with the command that sets the tag. The
  fdp-freshness deploy step points at the rule, because a repointed sentinel needs the tag.
  RECURRING COST: this diff starts none and changes no cloud setting. The live policy it describes
  lowers image storage cost. Merging it matches `.site_image_paths` (deploy/site/*), as any edit of
  a file under deploy/site/ does, so main's pipeline runs build:site-image once. deploy:site-image
  then fails while the Cloud Run job fdp-site does not exist.
  No new mechanism, no new test and no protected path.
  The two doc pin tests are in scope only to lower a count this change reduces.

decisions_reserved:
  - >
    none: no product, metric, naming or cost question is open. Questions go to the coordinating
    session.

done_when:
  - >
    The policies in deploy/nightly/cleanup-policy.json equal the live ones, with 7d equal to
    604800s.
  - >
    git grep finds no text outside .claude/task/ that names deploy/site/cleanup-policy.json or
    describes a policy for the fdp-site package only.
  - python scripts/ci_local.py --mr passes
  - the merge request pipeline is green

amendments: (none)
