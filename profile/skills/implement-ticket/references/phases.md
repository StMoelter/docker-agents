# Phase instructions

These phases use personal role agents. The analyst refines requirements,
the planner prepares the plan, the initial developer implements it, the
reviewer roles review the diff at each gate, the verifier evaluates each
finding and the correction developer implements confirmed findings. The CI
failure analyst is used only for failed validation.

| Role | Purpose |
| --- | --- |
| `requirements_analyst` | Refine requirements before implementation. |
| `technical_planner` | Prepare the implementation or correction plan. |
| `software_developer` | Implement and test the initial plan in the worktree. |
| `code_reviewer` | Perform the first independent review of the complete ticket diff. |
| `review_verifier` | Verify reported findings or recheck a correction at its new HEAD. |
| `software_developer_correction` | Implement and test approved corrections and register updates. |
| `code_reviewer_second` | Review round 2 when allowed by the table below. |
| `code_reviewer_final` | Review round 3 when allowed by the table below. |
| `ci_failure_analyst` | Diagnose failed required CI jobs. |

Each harness provides these role agents under the same names with its own
model, reasoning effort and tool permissions. Resolve roles through the
[harness adapters](harnesses.md); never choose models ad hoc. When the
dispatch tool has no agent type parameter, read the matching harness agent
definition and include its role instructions in the handoff. A task name
alone does not select an agent. Report any unavailable model or effort
to the owner.

For each role start a fresh subagent with a unique task name.
Never reuse the prior phase's agent. Wait for its result before progressing.
Pass only the role, objective, ticket ID, approved scope, relevant inputs and
absolute paths. Specify the working directory explicitly in every dispatch.
Agents share disk and may start in the original checkout. Require them to read
the original local rules (ignored in worktrees), applicable AGENTS.md files,
relevant docs and ADRs. Resolve skill paths from the current catalog.
No nested delegation, external writes, branch changes or unrelated edits.
Only the developer may edit tracked files and commit. Other agents return
their results directly. The coordinator persists the handoffs.
Require each result to identify ticket, role, input SHA, resulting SHA,
outcome (complete or blocked), evidence, artifacts and open questions.
For reviews require round, base, HEAD, verdict and an explicit findings list.
Assign stable IDs R<round>-<number> with severity, location, impact, evidence
and requested change. Carry IDs through verification, plan, commit and recheck.
An incomplete, stale or ambiguous response is never a clean result.
If a role lacks evidence or needs a decision, collect its precise question,
ask the owner in German and wait. Resume with the verified answer.
Never simulate an independent review when fresh contexts are unavailable.

## Refinement in Backlog

Use a fresh analyst to apply $refinement checks in read-only mode. Supply
the complete issue, discussion, attachments, relations and linked material
or authorize read access. Inspect current origin/development after fetch,
excluding unrelated local edits. Check actual behavior, acceptance and QA
scenarios, boundaries, dependencies and unresolved product decisions.
For Pflegepraxis override the German template and direct writes. Return
an English proposal following docs/issue-template.md, its OpenSpec guidance
and review checklist. Preserve decisions, facts and references. Use
wiki/glossary.md. No changes to related tickets. Raise accepted ADR conflicts
and ask before drafting a significant new decision.

Classify UX impact in the issue before planning. For user-facing changes,
read docs/ux/README.md and applicable patterns, cite their canonical paths
in the issue and plan, and map states to automated and manual checks.
Resolve missing guidance and deviations with the owner per AGENTS.md.
Reassess impact on scope changes. Require developers to supply actual
observations with steps, expected and actual outcomes, and automated
results per criterion. Reviewers must check these and report missing
evidence as blocking. Record no-impact decisions explicitly.

Only when actionable, verify the original issue has not changed, apply
necessary title/description edits, resolve the Model label below, read back
and move to Todo. If blocked,
leave requirements and status untouched. Never rewrite a started ticket.

## Model label and follow-ups

Honor the single Linear Model label. If missing, add only the matching
group member and verify it without replacing unrelated labels. Use high
for major architecture decisions involving infrastructure, persistence or
system boundaries, medium for bounded architecture decisions within those
boundaries, low otherwise (including routine implementation, docs and tests).
Resolve conflicting or unknown labels before proceeding. The label controls
the full review limit only. Store it and the limit in state.md before planning.

Only the coordinator creates authorized follow-ups. For each, check the
run log and search Linear for duplicates first. Resolve the appropriate Epic
through the originating ticket's ancestry and verify scope. Ask if ambiguous.
Follow the repository issue template and checklist. Create in CRE Backlog
with the Epic as parent, exactly one independently classified Model label
and a related link to the originating ticket. Preserve other required links.
Read back and verify all fields, record the ID and URL, and reconcile partial
writes by ID before retrying. Never create a ticket merely to bypass a blocker.

## Planning and execution

Fetch origin/development. From that exact revision create a dedicated
worktree outside the original checkout under the run directory (worktree/)
with branch feature/cre-<number>-<short-english-slug>. Check local and
remote collisions first. Record base and branch. Never stash, switch or
reset unrelated work. Move Todo to In Progress.

1. Planner uses superpowers:writing-plans. Return a complete task sequence
   with affected files, test cases, checks and documentation mapped to
   the verified requirements and current revision. Save as plan-N.md in
   the run directory instead of committing a plan. Proceed automatically.
2. Developer uses superpowers:executing-plans for inline execution within
   the designated worktree. Give the plan, requirements, expected HEAD
   and run directory for the ledger. Override its setup, independent review,
   finishing and cleanup steps. Those belong to the coordinator. Require
   behavior specifications, regression tests, before/after checks for
   refactors, and updated affected documentation. Use focused Docker
   development checks before CI, reuse relevant successful CI evidence,
   preserve 100% line and branch coverage requirements. Use isolated
   Compose project names and original env file by path when required.
   Never print secrets. Verify ticket and commit only scoped changes
   using <scope>: <imperative summary> (CRE-N). Report commits, checks,
   results, deviations and remaining risks.
3. Verify clean worktree, nonempty scoped diff, commits, relevant evidence
   and unchanged requirements. Move In Progress to Review.

## Independent review and corrections

| Model | Full review limit | Round 1 | Round 2 | Round 3 |
| --- | --- | --- | --- | --- |
| low | 1 | code_reviewer | — | — |
| medium | 2 | code_reviewer | code_reviewer_second | — |
| high | 3 | code_reviewer | code_reviewer_second | code_reviewer_final |

For a new review start at round 1. On resume use the recorded pending step. Use superpowers:requesting-code-review and its
code-reviewer.md template. In each round give the named fresh reviewer
the complete diff from the merge-base with origin/development through
HEAD, exact SHAs, verified requirements, plan, test and UX evidence,
change summary and prior corrections. Check scope, correctness, regressions,
tests, documentation and prior fixes. Preserve all findings.

Follow the first matching transition for the completed step. Publish means
record the clean reviewed SHA and base, then follow delivery.md immediately.
Never publish with unresolved blockers, incomplete checks or stale evidence.

| Completed step | Condition | Next step |
| --- | --- | --- |
| Full review | Clean verdict and zero findings | Publish |
| Full review | Any findings | Verify findings |
| Verify findings | Unclear or missing evidence | Pause |
| Verify findings | All rebutted | Publish |
| Verify findings | Only deferred Minor items remain | Register |
| Verify findings | Fixes required | Correct |
| Register | Verified register-only commit | Publish |
| Correct | Round below limit | Next full review |
| Correct | Round at limit | Targeted recheck |
| Targeted recheck | Passed | Publish |
| Targeted recheck | Open or new blocker | Pause |

- Verify findings: send every ID with the full diff and requirements to
  a fresh review_verifier using superpowers:receiving-code-review. Require
  severity, evidence, confirmed/rebutted/unclear and action per ID.
  Critical and Important require correction or evidenced rebuttal.
- Register: software_developer_correction commits every deferred confirmed
  Minor to wiki/tech-debt/README.md with ticket, revision, affected files,
  problem, reason and follow-up. Exclude resolved and rebutted items.
  Coordinator verifies exact entries and that only these entries changed.
  Keep both original review SHA and checked register SHA. With mixed
  findings include entries in the correction and follow Correct instead.
- Correct: dispatch a fresh technical_planner and software_developer_correction
  for verified fixes. Require scoped commits, tests and checks as for initial
  development. Confirm the diff against the prior reviewed input. All changes
  to ticket deliverables including docs, tests and CI require review.
  Increment round only for the next full review. Never consume a round
  for verification, a register entry or a retried incomplete dispatch.
- Targeted recheck: a fresh review_verifier inspects the exact correction
  diff, original findings, tests, UX evidence and regression risks. Require
  a result per ID and explicit clearance of the new HEAD. Pause on
  incomplete evidence or any unresolved required correction. Record new Minor
  findings through Register if deferred. No further full review at the cap.
- Pause: preserve evidence and ask the owner in German. Never silently
  accept an unresolved issue. Keep Review locally and Pipeline during CI.

Persist label, limit, current round, completed rounds with reviewer/base/HEAD,
pending step, every finding and disposition, correction SHAs, recheck outcome,
UX evidence and separate CI attempts by cause in state.md after each step.
Any HEAD change invalidates CI and publication clearance until the new SHA
passes its applicable review or register check. Preserve prior evidence.
