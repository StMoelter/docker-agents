---
name: goal-to-linear-backlog
description: Turn a product, feature, or technical goal into an implementation-ready Linear backlog. Use when Codex must inspect an existing codebase without changing it, clarify material scope questions, break work into value-oriented stories, check for duplicate Linear issues, and create a small, well-specified backlog.
---

# Goal To Linear Backlog

Create a delivery-ready Linear backlog from the stated goal. Do not implement or modify product code during this workflow.

## Workflow

1. Read the repository's `AGENTS.md` first, then relevant README files, architecture documentation, source code, and tests. Do not change any repository files.
2. Establish the current functional scope, technical constraints, domain boundaries, existing integrations, tests, and similar implementations. Cite concrete files or components in the proposed tickets.
3. Ask at most five grouped clarification questions, and only if unanswered information materially changes scope, architecture, delivery order, or ticket slicing. Otherwise state assumptions and proceed.
4. Use `$epic-breakdown-advisor` to decompose the goal vertically into independently valuable, deliverable slices. Avoid phase-only breakdowns unless a prerequisite has no smaller valuable slice.
5. Use `$user-story-mapping-workshop` only if the work is a complex end-to-end workflow or spans multiple releases. Do not use it for a simple, bounded feature.
6. Use `$user-story` to develop every proposed ticket. Keep each ticket small enough to implement, review, and validate independently.
7. Mark technical preparation, database migrations, and research spikes as distinct tickets. A spike must name its question, timebox or decision boundary, and expected output.
8. Before creating issues, use the available Linear skill or Linear integration to search the target team/project for existing or substantially duplicate tickets. Reuse, update, or link existing issues where appropriate; do not create duplicates.
9. If the resulting backlog has at most ten new tickets, create them directly through the Linear skill/integration. If it has more than ten, present the planned epic and ticket structure, including dependencies, and request approval before creating anything.
10. If no usable Linear integration, team, or project can be determined, do not claim issues were created. Return the prepared issue drafts and name the exact missing input or capability.

## Ticket Standard

Write every ticket in English unless the target Linear workspace convention demonstrably requires another language. Include all of the following:

- **Title:** precise, outcome-focused title.
- **Goal and value:** the problem solved and expected user or operational benefit.
- **Technical context:** relevant architecture, constraints, and established patterns.
- **Scope:** concrete included work.
- **Out of scope:** explicit exclusions that prevent scope creep.
- **Acceptance criteria:** deterministic, testable conditions; use Given/When/Then when useful.
- **Dependencies:** prerequisite tickets, external decisions, or `None`.
- **Relevant files or components:** verified paths, modules, services, or `To be determined during implementation` only when discovery cannot identify them.
- **Required tests:** exact unit, integration, contract, migration, or end-to-end coverage expected.

Do not invent code, APIs, integrations, file paths, or Linear metadata. Preserve the repository's documented architectural boundaries and test conventions. Describe migrations and backward-compatibility needs explicitly when applicable.

## Issue Creation And Final Output

Create explicit dependency relationships in Linear when supported. For each created issue, retain the Linear identifier and title. Finish with a concise list in this form:

| ID | Title | Dependencies |
| --- | --- | --- |
| `TEAM-123` | Example issue title | `TEAM-120`; None |

Also state whether the issues were created, whether existing issues were reused, and any material assumptions or unresolved risks.
