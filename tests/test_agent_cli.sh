#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
docker run --rm --network none --user "$(id -u):$(id -g)" --entrypoint bash \
  -e HOME=/tmp/cli-home -e CODEX_HOME=/tmp/cli-home/.codex \
  -e XDG_CONFIG_HOME=/tmp/cli-home/.config -e XDG_DATA_HOME=/tmp/cli-home/.local/share \
  -e XDG_STATE_HOME=/tmp/cli-home/.local/state -e XDG_CACHE_HOME=/tmp/cli-home/.cache \
  -e OPENCODE_DISABLE_AUTOUPDATE=true \
  --mount "type=bind,source=$source_directory/tests/fixtures,target=/input,readonly" "$image" -c '
set -euo pipefail
mkdir -p "$CODEX_HOME" "$XDG_CONFIG_HOME/opencode" /tmp/project
cd /tmp/project
node /opt/docker-agents/mcp/configuration.mjs /input/codex.toml /input/opencode.jsonc "$HOME/generated"
cp /input/codex.toml "$CODEX_HOME/config.toml"
cp "$HOME/generated/opencode.json" "$XDG_CONFIG_HOME/opencode/opencode.jsonc"
agent-entrypoint codex --version
agent-entrypoint opencode --version
for command in run mini; do
  agent-entrypoint opencode "$command" --help > /tmp/command-help
  if [ "$command" = run ]; then grep -q -- --auto /tmp/command-help; fi
  grep -q -- --standalone /tmp/command-help
done
test "$(agent-entrypoint opencode debug paths db)" = "$XDG_DATA_HOME/opencode/opencode.db"
agent-entrypoint opencode service status > /tmp/service-status
timeout 45 agent-entrypoint opencode session list --format json > /tmp/sessions.json
node -e '\''const fs = require("node:fs"); const assert = require("node:assert/strict"); assert.deepEqual(JSON.parse(fs.readFileSync("/tmp/sessions.json", "utf8")), []);'\''
agent-entrypoint opencode service status > /tmp/service-status-after
cmp /tmp/service-status /tmp/service-status-after
printf "Agenten-CLI, OpenCode-2-Testdatenbank und privater Server ohne Netzwerk geprüft.\n"
'
