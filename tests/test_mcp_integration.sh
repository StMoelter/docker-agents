#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
workspace="$(mktemp -d '/tmp/docker-agents mcp.XXXXXX')"
umask 077
mkdir -p "$workspace/private"
docker run --rm --network none --user "$(id -u):$(id -g)" --entrypoint node \
  --mount "type=bind,source=$source_directory/tests/fixtures,target=/input,readonly" \
  --mount "type=bind,source=$workspace/private,target=/output" "$image" \
  /opt/docker-agents/mcp/configuration.mjs /input/codex.toml /input/opencode.jsonc /output
docker run --rm --network none --entrypoint node \
  --mount "type=bind,source=$source_directory/tests,target=/opt/docker-agents/tests,readonly" \
  "$image" --test /opt/docker-agents/tests/test_mcp_configuration.mjs /opt/docker-agents/tests/test_codex_overrides.mjs
docker run --rm --network none --entrypoint /opt/docker-agents/mcp/node_modules/.bin/stitch-mcp "$image" proxy --help >/dev/null
check_browser() {
  docker run --rm --network none --entrypoint bash \
    -e HOME=/tmp/agent-home -e CODEX_HOME=/tmp/agent-home/.codex \
    -e AGENT_UID="$(id -u)" -e AGENT_GID="$(id -g)" \
    --mount "type=bind,source=$source_directory/tests,target=/opt/docker-agents/tests,readonly" \
    --mount "type=bind,source=$workspace/private,target=/fixture,readonly" "$image" -c '
touch /var/run/docker.sock
exec agent-entrypoint node /opt/docker-agents/tests/test_mcp_runtime.mjs /fixture/codex.toml chrome-devtools context7 gitlab
'
}
check_browser &
first=$!
check_browser &
second=$!
wait "$first"
wait "$second"
printf 'Offline-Serverstarts und zwei getrennte Browser erfolgreich.\n'
printf 'TEST_DIRECTORY: %s\n' "$workspace"
