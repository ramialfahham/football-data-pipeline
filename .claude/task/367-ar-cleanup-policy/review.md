# Review — claude/367-ar-policy-docs-504b43

diff_sha256: 9644ff32f26eabd00ae28df04001f0e543a612b1c329527ef111f97269774dc7

rounds: 1

## cto-reviewer
VERDICT: PASS
risks_checked:
- The diff adds no CI step, script, service or dependency. No changed path is a guard path, so no override or impact map is needed.
- No recurring spend. `deploy/site/*` in `.site_image_paths` runs the site image pair once on merge, and the contract declares it. The nightly image paths list neither changed file.
- No credential, key or host address in an added line.
- No text outside `.claude/task/` names the old file or an fdp-site-only policy. The three policies in the JSON match the three runbook bullets.
- Not checked by this reviewer: equality with the live policy, which needs `gcloud`.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] runbook safety step: deploy/nightly/README.md:404-412 — no command reads the live policies before the apply command replaces them, so a policy that exists only live is removed
- [nit] runbook gap: deploy/nightly/README.md:421-424 — nothing says how to get `<digest>`, and the deploy command may leave the job on a tag
risks_checked:
- A second run of the apply command or the tag command leaves the same state, and a pasted `<digest>` placeholder fails before gcloud runs.
- The JSON matches the runbook bullets and the contract. The new anchor link matches its heading. No test reads the old file.
- The two doc pin counts for `deploy/nightly/README.md` stay as they are. No job, rule or hook changes.

## escalations
(none)
