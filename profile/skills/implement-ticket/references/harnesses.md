# Harness adapters

The [phase instructions](phases.md) are harness-neutral. Both harnesses
share this skill and dispatch the same role agents by name. Model,
reasoning effort and tool permissions are configured per harness in its
agent definitions, not in this skill. Report unavailable models or efforts
to the owner instead of substituting another model.

## Codex

- Coordinator: CLI profile `codex --profile implement-ticket`
  for new sessions. In an existing session keep the active parent model.
- Dispatch: spawn_agent with fork_turns="none" and a unique task name.
- Role agents: `~/.codex/agents/<role>.toml` defines model, reasoning
  effort and developer instructions per role.

## OpenCode

- Coordinator: select the `implement-ticket` primary agent for the parent
  session before starting or resuming. Never dispatch it as a child.
- Dispatch: subagent tool with the role's agent type. Child sessions start
  with fresh context (equivalent to fork_turns="none"). Wait for the
  background result before progressing.
- Role agents: `$XDG_CONFIG_HOME/opencode/agents/<role>.md` defines the model
  (including the reasoning effort variant), permissions and the role
  prompt per role. Follow the shared review table in phases.md. Only the
  two developer roles may edit tracked files and commit.

## Shared state and credentials

Both harnesses keep the run state in
`~/.codex/implement-ticket/pflegepraxis/CRE-N/` and read the GitLab PAT
in Docker through the scoped Git credential helper from `/run/mcp.env`
(see [GitLab access check](gitlab-access.md)).
