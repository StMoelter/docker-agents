# GitLab access check — 2026-12-18 UTC

Scope: gitlab.com/stmoelter/pflegepraxis. GitLab MCP 2.3.26 and the
locally configured fine-grained PAT via GitLab REST v4. This is a snapshot,
not a grant of authority. The token identity could not be verified.
Never store token values or job traces here.

## Verified reads

MCP authenticated and read the branch and MR list. Direct REST checks
confirmed that development was protected. No open MR was available.
For [merged MR !9](https://gitlab.com/stmoelter/pflegepraxis/-/merge_requests/9)
the following requests returned HTTP 200:

- MR details, approvals, approval state and discussions.
- Protected branch details for development.
- MR pipeline list and [parent pipeline 3215612022](https://gitlab.com/stmoelter/pflegepraxis/-/pipelines/3215612022).
- Pipeline bridges including successful validate (19099593881) and
  downstream pipeline 3215612494 for the same source revision d65ebbae.
- Child job list, secrets job 19099598211 and trace (body discarded).

## Denied reads

GitLab returned HTTP 403 with the following missing granular permissions.

| API path under /api/v4 | Permission | Impact |
| --- | --- | --- |
| GET /projects/:id | Project: Read | Cannot inspect general project settings through this endpoint. |
| GET /user | User: Read | MCP whoami is unavailable. Linear assignment uses Linear identity. |
| GET /personal_access_tokens/self | Personal Access Token: Read | Cannot verify token identity, expiry or scopes through this endpoint. |

Do not treat an optional metadata failure as a failure of all operations.
Require direct evidence for each mandatory merge condition.

## Write probes and limits

The initial probes created, changed or removed no objects. Invalid requests tested
error handling only. They do not prove write permissions.

| Probe | HTTP result |
| --- | --- |
| Create MR from invalid source | 400 invalid source |
| Merge already merged !9 with deliberately wrong SHA | 409 SHA mismatch |
| Play nonexistent job | 404 not found |
| Create or delete invalid branch ref | 400 invalid ref |

## Live verification on CRE-8

The HTTPS push of 6b36c0c8 to feature/cre-8-workspace succeeded and the
remote SHA matched. GitLab MCP created [MR !10](https://gitlab.com/stmoelter/pflegepraxis/-/merge_requests/10).
The configured PAT started the manual validate bridge through the REST
jobs play endpoint (HTTP 200). Parent 3218209695 started child 3218210438.
Both succeeded. GitLab accepted the SHA-guarded merge via REST (HTTP 200)
and removed the source branch. Merge commit 306dcfa5 was verified in
development. No additional metadata permissions were needed for this run.

## Git over HTTPS

Both fetch and push use https://gitlab.com/stmoelter/pflegepraxis.git.
For this exact repository in Docker, use the bundled [credential helper](../scripts/git-credential-pflegepraxis) per authorized HTTPS operation with `GIT_TERMINAL_PROMPT=0 git -c credential.useHttpPath=true -c credential.helper= -c credential.helper=/opt/docker-agents/profile/skills/implement-ticket/scripts/git-credential-pflegepraxis` followed by the Git subcommand. It reads the GitLab MCP token from /run/mcp.env. Never log credentials or invoke get manually. Earlier live checks above do not verify the Docker credentials.
In this session discovery reported the pipelines and merge_requests sets
active but additional tools were absent from the callable catalog.
Check the current catalog at runtime. Use authorized GitLab REST operations
only with secure credential handling, without printing tokens, placing them
in command arguments or bypassing denied permissions.
