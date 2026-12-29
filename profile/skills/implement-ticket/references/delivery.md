# Delivery

Use GitLab MCP for stmoelter%2Fpflegepraxis. Discover merge_requests and
pipelines toolsets as needed. Check actual availability and permissions.
See the [GitLab access check](gitlab-access.md) for verified endpoints and limits.
If a tool is unavailable, use the authorized GitLab API with the configured
PAT where securely available, or an already authenticated GitLab UI
when available within the same authorization. Otherwise report the precise
missing action and link, save progress and wait. Never bypass approvals,
change credentials or weaken CI. Do not test permissions with dummy writes.

## Publish and validate

1. Confirm a clean worktree, current reviewed HEAD and expected remote
   tip (absent on first push, otherwise last verified publication).
   Require the sole effective push URL to be https://gitlab.com/stmoelter/pflegepraxis.git.
   Use the configured MCP PAT credential helper with GIT_TERMINAL_PROMPT=0.
   Never fall back to SSH or embed credentials in URLs.
   Push only that reviewed SHA to refs/heads/<ticket-branch> on origin
   without force. Verify remote SHA. Move Review to Pipeline once.
2. Find the exact source project, branch and target development MR.
   Reuse a single matching open MR. If none exists and no conflicting or
   closed MR exists, create one with English summary, ticket link, test
   evidence and source removal on merge. Record IID and URL. Avoid
   automatic issue closure before merge verification.
   On creation and every republication, update and verify the MR description
   for the reviewed SHA. For UX changes include canonical pattern paths,
   criterion-level automated results, actual manual steps and observations,
   and Linear owner decisions for deviations (rule, criterion, scope, reason,
   date). Missing or stale evidence blocks merge. For no impact record the
   classification. Preserve unrelated MR content.
3. Read the actual CI configuration. Locate the MR event pipeline for
   this MR and SHA. Wait for creation. Locate the blocking manual validate
   trigger among bridge jobs. Play it once if manual. Never substitute
   a standalone branch pipeline. Reuse an existing running or successful
   validation. Follow the mirrored child and required jobs to completion.
   Poll with backoff from 15 to 60 seconds. After 30 minutes without
   observable progress pause with links and resume instructions.
4. On failure inspect failed required jobs and minimal redacted excerpts.
   Send these, revision and requirements to a fresh read-only
   `ci_failure_analyst` subagent. For a confirmed in-scope defect, record the
   CI diagnosis as a confirmed review finding with a unique CI ID,
   use the planner and correction developer as in Correct, then always
   use Targeted recheck from [phases](phases.md#independent-review-and-corrections).
   Keep CI attempts separate from full review rounds. On clearance republish
   to the same MR and validate the new SHA. Pause on recheck blockers.
   Record root cause and attempted remedy. Stop after three unsuccessful
   corrections for the same cause, or earlier if no viable new approach
   remains. Pause for infrastructure, access, unrelated failures or scope
   changes. Never blindly retry, ignore scans or expose secrets.

## Merge and cleanup

Re-read ticket, MR, approval state, discussions, remote branch, target and
latest MR validation immediately before merge. Require unchanged scope,
verified UX evidence or confirmed no impact, no open blockers, correct source
and target, reviewed SHA equal to local,
remote, MR and validated SHA, successful parent and child with required
checks passed, required approvals and a mergeable MR. Missing, stale,
manual, skipped, canceled or failed validation cannot authorize merge.
Reassess changed diff base or conflicts through planning and review.
Use a merge operation guarded by the expected SHA. If unavailable, pause.
Supply a compliant merge commit subject including (CRE-N), also for squash
if required. Request removal of the source branch.

Verify GitLab reports merged into development for that revision. Fetch
origin/development and confirm the resulting merge, squash or fast-forward
commit is contained. Only then move Pipeline to Done. Never repeat a merge
because a later action failed.

Fast-forward local development only if safe. For a clean checked-out
development use git merge --ff-only origin/development there. For an
unused branch verify ancestry and use git update-ref with its expected
old SHA. Leave divergent, busy or dirty checkouts untouched and report.
Remove only the recorded clean ticket worktree with unchanged reviewed tip
using git worktree remove without force. Recheck that the local ticket
branch still points to the reviewed SHA and is unused by any worktree.
Require `git merge-base --is-ancestor <reviewed-sha> development` to
succeed independently of upstream tracking before git branch -d.
Retain a squash-merged tip that fails this test and explain why.
If safe deletion fails, retain and explain. Confirm remote removal. If
still present delete only the same verified ticket tip with an atomic
expected-SHA guard or leave it for manual cleanup. List other local
feature/* tips contained in origin/development without deleting them.

## Recovery

Reconcile saved intent with live issue, ownership, dependencies, worktree
status, commits, remote refs, MR state and current validation before acting.
Never trust state alone or repeat an uncertain write without checking.
If merged, verify integration and finish outstanding status or cleanup only,
even if the source ref is gone. Respect Done, canceled and duplicate states.
Otherwise continue the earliest incomplete step. Reuse verified plans,
commits, reviews, matching MR and CI results. Inspect partial developer
work against the plan before resuming. Preserve unknown edits. Replan
when inputs changed, re-review changed revisions and never count obsolete
CI success. Pause on conflicting ownership, missing evidence that cannot
be reconstructed, or ambiguous branches. Never claim a replacement ticket.

Recover the pending review step from the recorded round, SHA and findings.
Verify the live Model label against the saved limit and reconcile changes
with the owner before continuing. For legacy runs reconstruct missing fields
from verified reviews and the live label, resolving a missing label per
phases.md. Never discard completed rounds or repeat a verified correction.
If an earlier run already reached the cap with a pending fix, use a targeted
recheck after the fix. Pause on inconsistent evidence or unplanned edits.
