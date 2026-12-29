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
  chown "$AGENT_UID:$AGENT_GID" "$HOME"
  chmod 700 "$HOME"
  exec setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID" --groups="$socket_group" "$0" "$@"
fi
runtime="$(mktemp -d)"
export XDG_CONFIG_HOME="$runtime/config" XDG_STATE_HOME="$runtime/state"
export OPENCODE_CONFIG="$runtime/mcp.json"
mkdir -p "$XDG_CONFIG_HOME/opencode" "$XDG_STATE_HOME/opencode" "$HOME/state"
profile=/opt/docker-agents/profile
for item in skills agents AGENTS.md; do
  ln -s "$profile/$item" "$XDG_CONFIG_HOME/opencode/$item"
done
if [ ! -e "$HOME/state/model.json" ]; then
  cp -n "$profile/default-model.json" "$HOME/state/model.json"
  chmod 600 "$HOME/state/model.json"
fi
ln -s "$HOME/state/model.json" "$XDG_STATE_HOME/opencode/model.json"
node /opt/docker-agents/mcp/configuration.mjs
case "${1:-}" in
  mobile)
    opencode service set hostname 127.0.0.1
    opencode service set port 4096
    opencode pair --url "$DOCODE_URL" 2>&1
    echo "QR-Code mit OpenCode Mobile scannen. Mit Strg+C beenden."
    exec node - <<'NODE'
const fs = require('node:fs');
function check() {
  try {
    const {pid} = JSON.parse(fs.readFileSync(process.env.XDG_STATE_HOME + '/opencode/service.json'));
    if (!Number.isSafeInteger(pid) || pid <= 1 || pid === process.pid) throw new Error();
    process.kill(pid, 0);
  } catch {
    console.error('OpenCode-Dienst ist nicht verfügbar.');
    process.exit(1);
  }
}
check();
setInterval(check, 1000);
NODE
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
