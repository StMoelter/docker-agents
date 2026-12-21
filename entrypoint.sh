#!/bin/bash
set -euo pipefail
[ "${AGENT_UID:-}" != 0 ] || { printf 'docker-agents: Start als root ist nicht unterstützt. Ohne sudo als Operator starten.\n' >&2; exit 1; }
if [ "$(id -u)" = 0 ]; then
  if ! getent group "$AGENT_GID" >/dev/null; then
    groupadd --gid "$AGENT_GID" "agent-$AGENT_GID"
  fi
  if account="$(getent passwd "$AGENT_UID")"; then
    username="${account%%:*}"
    # Ein root-eigenes Zwischenziel verhindert rekursive Gruppenänderungen durch usermod.
    usermod --gid "$AGENT_GID" --home / "$username"
    usermod --home "$HOME" "$username"
  else
    useradd --no-log-init --no-create-home --key UID_MIN=1 --uid "$AGENT_UID" --gid "$AGENT_GID" --home-dir "$HOME" --shell /bin/bash "agent-$AGENT_UID"
  fi
  socket_group="$(stat -c %g /var/run/docker.sock)"
  for directory in /opt/agent-state/docker /opt/agent-state/npm "$HOME/.cache/opencode" "$HOME/.config/opencode/node_modules"; do
    mkdir -p "$directory"
    chown "$AGENT_UID:$AGENT_GID" "$directory"
  done
  if [ -n "${AGENT_CODEX_SHARED_HOME:-}" ]; then
    chown "$AGENT_UID:$AGENT_GID" "$CODEX_HOME"
    chmod 700 "$CODEX_HOME"
  fi
  exec setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID" --groups="$socket_group" "$0" "$@"
fi
case "${1:-}" in
  codex)
    shift
    startup_arguments=(-c 'check_for_update_on_startup=false')
    if [ -n "${AGENT_CODEX_SHARED_HOME:-}" ]; then
      shared="$AGENT_CODEX_SHARED_HOME"
      for directory in agents skills rules plugins mcp-oauth-locks; do
        mkdir -p -- "$shared/$directory"
      done
      for path in "$shared"/{config.toml,auth.json,auth.lock,auth.json.lock,agents,skills,rules,plugins,themes,memories,memories_v2,memories_extensions,mcp-oauth-locks,AGENTS.md,AGENTS.override.md,instructions.md} "$shared/"*.config.toml; do
        name="${path##*/}"
        case "$name" in
          config.toml|auth.json|auth.lock|auth.json.lock|memories|memories_v2|memories_extensions) ;;
          *) [ -e "$path" ] || continue ;;
        esac
        target="$CODEX_HOME/$name"
        if [ ! -e "$target" ] && [ ! -L "$target" ]; then
          ln -sn -- "$path" "$target" 2>/dev/null || [ -L "$target" ]
        fi
        if [ "$(readlink "$target")" != "$path" ]; then
          printf 'docker-agents: Gemeinsamer Codex-Pfad ist bereits anderweitig belegt: %s\n' "$name" >&2
          exit 1
        fi
      done
      startup_arguments+=(-c "sqlite_home=\"$CODEX_SQLITE_HOME\"" -c "log_dir=\"$CODEX_HOME/log\"" -c 'memories.generate_memories=false')
    fi
    arguments_file="$(mktemp)"
    trap 'rm -f "$arguments_file"' EXIT
    node /opt/docker-agents/mcp/codex-overrides.mjs "$CODEX_HOME/config.toml" > "$arguments_file"
    configuration_arguments=()
    while IFS= read -r -d '' argument; do configuration_arguments+=("$argument"); done < "$arguments_file"
    rm -f "$arguments_file"
    trap - EXIT
    exec codex --no-daemon --no-alt-screen --dangerously-bypass-approvals-and-sandbox "${startup_arguments[@]}" "${configuration_arguments[@]}" "$@"
    ;;
  opencode)
    shift
    auto=true
    private_server=true
    command_found=false
    option_value=false
    position=0
    insertion=0
    for argument in "$@"; do
      position=$((position + 1))
      if "$option_value"; then option_value=false; continue; fi
      case "$argument" in --server|--server=*) private_server=false ;; esac
      case "$argument" in
        --) break ;;
        --log-level|--server|--port|--hostname|--mdns-domain|--cors|-m|--model|-s|--session|--prompt|--agent|--replay-limit|--format|--file|-f|--title|--max-count|-n) option_value=true ;;
        -*) ;;
        *)
          if "$command_found"; then continue; fi
          command_found=true
          case "$argument" in
            run) insertion=$position ;;
            mini|completion|acp|mcp|attach|debug|providers|auth|agent|upgrade|update|uninstall|serve|web|models|stats|export|import|github|pr|session|plugin|plug|db|help|api|service|reload|machine|pair) auto=false ;;
          esac
          case "$argument" in
            upgrade|update|uninstall|acp|serve|service|pair|completion|help) private_server=false ;;
            debug)
              case "${@:position+1:1}" in agents|config) ;; *) private_server=false ;; esac
              ;;
            mcp|plugin|plug|session)
              case "${@:position+1:1}" in ''|-*) private_server=false ;; esac
              ;;
          esac
          ;;
      esac
    done
    if "$private_server"; then
      set -- --standalone "$@"
      if [ "$insertion" != 0 ]; then insertion=$((insertion + 1)); fi
    fi
    if "$auto"; then
      if [ "$insertion" = 0 ]; then exec opencode --auto "$@"; fi
      exec opencode "${@:1:insertion}" --auto "${@:insertion+1}"
    fi
    exec opencode "$@"
    ;;
  *) exec "$@" ;;
esac
