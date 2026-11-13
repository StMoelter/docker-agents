#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
configuration_directory="${2:-$HOME/.local/share/docker-agents/private}"
for file in "$configuration_directory/codex.toml" "$HOME/.codex/.credentials.json" "$HOME/.local/share/opencode/mcp-auth.json"; do
  [ -r "$file" ] || { printf 'Konfiguration oder Anmeldung fehlt: %s\n' "$file" >&2; exit 1; }
done
check() {
  local agent="$1"
  shift
  local credential_mount credential_environment
  if [ "$agent" = codex ]; then
    credential_mount="type=bind,source=$HOME/.codex/.credentials.json,target=/auth/codex/.credentials.json,readonly"
    credential_environment=MCP_CHECK_CODEX_HOME=/auth/codex
  else
    credential_mount="type=bind,source=$HOME/.local/share/opencode/mcp-auth.json,target=/auth/opencode/mcp-auth.json,readonly"
    credential_environment=MCP_CHECK_OPENCODE_DATA_HOME=/auth/opencode
  fi
  docker run --rm --entrypoint bash -e HOME=/tmp/agent-home -e CODEX_HOME=/tmp/agent-home/.codex \
    -e AGENT_UID="$(id -u)" -e AGENT_GID="$(id -g)" -e MCP_CHECK_READ=true \
    -e "MCP_CHECK_CONTEXT7_READ=${MCP_CHECK_CONTEXT7_READ:-false}" -e "$credential_environment" \
    --mount "type=bind,source=$source_directory/tests,target=/opt/docker-agents/tests,readonly" \
    --mount "type=bind,source=$configuration_directory,target=/fixture,readonly" \
    --mount "$credential_mount" "$image" -c '
touch /var/run/docker.sock
exec agent-entrypoint node /opt/docker-agents/tests/test_mcp_runtime.mjs /fixture/codex.toml "$@"
' bash "$@"
}
check codex chrome-devtools stitch context7 gitlab linear
check codex linear
check opencode linear
check opencode linear
printf 'Linear-Anmeldung aus beiden Speichern in jeweils zwei neuen Containern wiederverwendet.\n'
if [ "${MCP_CHECK_CONTEXT7_READ:-false}" != true ]; then
  printf 'Context7: Werkzeugliste geprüft; Anbieterprüfung nicht angefordert.\n'
fi
