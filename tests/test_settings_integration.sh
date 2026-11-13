#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
workspace="$(mktemp -d '/tmp/dcodex-settings.XXXXXX')"
export AGENT_HOST_HOME="$workspace/home" AGENT_WORKDIR="$workspace/project"
export AGENT_UID="$(id -u)" AGENT_GID="$(id -g)"
endpoint="${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"
case "$endpoint" in unix://*) export AGENT_DOCKER_SOCKET="${endpoint#unix://}" ;; *) exit 1 ;; esac
export TERM=xterm-256color COLORTERM= TERM_PROGRAM=Apple_Terminal TERM_PROGRAM_VERSION=455.1
mkdir -p "$AGENT_WORKDIR" "$AGENT_HOST_HOME/.codex" "$AGENT_HOST_HOME/.agents"   "$AGENT_HOST_HOME/.config/opencode" "$AGENT_HOST_HOME/.local/share/opencode"   "$AGENT_HOST_HOME/.local/state/opencode" "$AGENT_HOST_HOME/.local/share/docker-agents/private"
cp "$source_directory/tests/fixtures/codex.toml" "$AGENT_HOST_HOME/.codex/config.toml"
printf '{}\n' > "$AGENT_HOST_HOME/.local/share/docker-agents/private/opencode.json"
printf 'services:\n  agent:\n    image: %s\n    network_mode: none\n' "$image" > "$workspace/image.yaml"
run() {
  docker compose --env-file /dev/null -f "$source_directory/compose.yaml" -f "$workspace/image.yaml"     -p dcodex-settings-test run --rm --no-deps -T     -v "$source_directory/tests:/opt/docker-agents/tests:ro" agent "$@"
}
run node /opt/docker-agents/tests/test_settings_persistence.mjs write
run node /opt/docker-agents/tests/test_settings_persistence.mjs read
python3 - "$AGENT_HOST_HOME/.codex/config.toml" <<'CHECK'
import sys,tomllib
from pathlib import Path
config=tomllib.loads(Path(sys.argv[1]).read_text())
assert config['tui']['theme']=='github-light'
assert config['tui']['animations'] is False
assert config['mcp_servers']['context7']['command']=='npx'
print('Mac liest dieselben gespeicherten Einstellungen; native MCP-Befehle bleiben erhalten.')
CHECK
printf 'TEST_DIRECTORY: %s\n' "$workspace"
