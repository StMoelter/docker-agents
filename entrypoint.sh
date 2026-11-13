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
  for directory in /opt/agent-state/docker /opt/agent-state/npm "$HOME/.cache/opencode" "$HOME/.config/opencode/node_modules" "$CODEX_HOME/tmp" "$CODEX_HOME/.tmp" "$CODEX_HOME/ipc"; do
    mkdir -p "$directory"
    chown "$AGENT_UID:$AGENT_GID" "$directory"
  done
  exec setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID" --groups="$socket_group" "$0" "$@"
fi
case "${1:-}" in
  codex)
    shift
    arguments_file="$(mktemp)"
    trap 'rm -f "$arguments_file"' EXIT
    node /opt/docker-agents/mcp/codex-overrides.mjs "$CODEX_HOME/config.toml" > "$arguments_file"
    configuration_arguments=()
    while IFS= read -r -d '' argument; do configuration_arguments+=("$argument"); done < "$arguments_file"
    rm -f "$arguments_file"
    trap - EXIT
    exec codex --no-daemon --no-alt-screen --dangerously-bypass-approvals-and-sandbox -c 'check_for_update_on_startup=false' "${configuration_arguments[@]}" "$@"
    ;;
  opencode)
    shift
    auto=true
    option_value=false
    position=0
    insertion=0
    for argument in "$@"; do
      position=$((position + 1))
      if "$option_value"; then option_value=false; continue; fi
      case "$argument" in
        --) break ;;
        --log-level|--port|--hostname|--mdns-domain|--cors|-m|--model|-s|--session|--prompt|--agent|--replay-limit) option_value=true ;;
        -*) ;;
        *)
          case "$argument" in
            run) insertion=$position ;;
            completion|acp|mcp|attach|debug|providers|auth|agent|upgrade|uninstall|serve|web|models|stats|export|import|github|pr|session|plugin|plug|db|help) auto=false ;;
          esac
          break
          ;;
      esac
    done
    if "$auto"; then
      if [ "$insertion" = 0 ]; then exec opencode --auto "$@"; fi
      exec opencode "${@:1:insertion}" --auto "${@:insertion+1}"
    fi
    exec opencode "$@"
    ;;
  *) exec "$@" ;;
esac
