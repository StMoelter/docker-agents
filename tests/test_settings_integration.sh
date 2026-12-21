#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
workspace="$(mktemp -d '/tmp/dcodex-settings.XXXXXX')"
workspace="$(cd "$workspace" && pwd -P)"
project="dcodex-settings-test-$$"
export AGENT_HOST_HOME="$workspace/home" AGENT_WORKDIR="$workspace/project"
export AGENT_UID="$(id -u)" AGENT_GID="$(id -g)"
endpoint="${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"
case "$endpoint" in unix://*) export AGENT_DOCKER_SOCKET="${endpoint#unix://}" ;; *) exit 1 ;; esac
export TERM=xterm-256color COLORTERM= TERM_PROGRAM=Apple_Terminal TERM_PROGRAM_VERSION=455.1
mkdir -p "$AGENT_WORKDIR" "$AGENT_HOST_HOME/.codex" "$AGENT_HOST_HOME/.agents"   "$AGENT_HOST_HOME/.config/opencode" "$AGENT_HOST_HOME/.local/share/opencode"   "$AGENT_HOST_HOME/.local/state/opencode" "$AGENT_HOST_HOME/.local/share/docker-agents/private"
native="$AGENT_HOST_HOME/.codex"
python3 - "$native" "$source_directory/tests/fixtures/codex.toml" <<'FIXTURES'
import json, sqlite3, sys
from contextlib import closing
from pathlib import Path
native, fixture = map(Path, sys.argv[1:])
marketplace = native / '.tmp/bundled-marketplaces/openai-bundled'
marketplace.mkdir(parents=True)
(marketplace / 'marker').write_text('Shared marketplace marker')
config = [f'sqlite_home = {json.dumps(str(native))}',
          f'log_dir = {json.dumps(str(native / "log"))}',
          '[features]', 'memories = true', '[memories]', 'version = "v1"',
          'use_memories = true', 'generate_memories = true', '[analytics]', 'enabled = false',
          '[marketplaces.openai-bundled]', 'source_type = "local"', f'source = {json.dumps(str(marketplace))}',
          '[plugins."shared-test-plugin@openai-bundled"]', 'enabled = true']
(native / 'config.toml').write_text('\n'.join(config) + '\n' + fixture.read_text())
with closing(sqlite3.connect(native / 'state_5.sqlite')) as connection:
    connection.execute('CREATE TABLE native_fixture (value TEXT)')
    connection.execute('INSERT INTO native_fixture VALUES (?)', ('native database marker',))
    connection.commit()
session = native / 'sessions/2026/12/01/rollout-2026-12-01T10-00-00-01950000-0000-7000-8000-000000000002.jsonl'
session.parent.mkdir(parents=True)
session.write_text(json.dumps({'timestamp': '2026-12-01T10:00:00Z', 'type': 'session_meta',
    'payload': {'id': '01950000-0000-7000-8000-000000000002', 'timestamp': '2026-12-01T10:00:00Z',
                'cwd': str(native), 'originator': 'codex_cli_rs', 'cli_version': '0.171.0',
                'source': 'cli', 'model_provider': 'openai'}}) + '\n')
(native / 'session_index.jsonl').write_text('{"id":"01950000-0000-7000-8000-000000000002","thread_name":"Mac test session","updated_at":"2026-12-01T10:00:00Z"}\n')
skill = native / 'skills/shared-test-skill/SKILL.md'
skill.parent.mkdir(parents=True)
skill.write_text('---\nname: shared-test-skill\ndescription: Used in the Codex storage integration test.\n---\nShared skill marker\n')
(native / 'memories').mkdir()
(native / 'memories/memory_summary.md').write_text('v1\n\nShared memory marker\n')
(native / 'auth.json').write_text('{}\n')
(native / '.credentials.json').write_text('{}\n')
(native / 'auth.json').chmod(0o600)
(native / '.credentials.json').chmod(0o600)
FIXTURES
native_state() {
  (cd "$native" && find . -type f \( -name '*.sqlite*' -o -name '*.jsonl*' \) | LC_ALL=C sort | while IFS= read -r path; do shasum -a 256 "$path"; done)
}
native_state > "$workspace/native-before"
printf '{}\n' > "$AGENT_HOST_HOME/.local/share/docker-agents/private/opencode.json"
printf '{}\n' > "$AGENT_HOST_HOME/.config/opencode/opencode.jsonc"
ssh_directory="$AGENT_HOST_HOME/.local/share/docker-agents/private/ssh"
mkdir -m 700 "$ssh_directory" "$AGENT_HOST_HOME/.ssh"
ssh-keygen -q -t ed25519 -N '' -C docker-agents-test -f "$ssh_directory/id_ed25519"
printf 'services:\n  codex:\n    image: %s\n    network_mode: none\n' "$image" > "$workspace/image.yaml"
compose() {
  docker compose --env-file /dev/null -f "$source_directory/compose.yaml" -f "$workspace/image.yaml" -p "$project" "$@"
}
cleanup() {
  status=$?
  compose down --volumes >/dev/null || status=1
  rm -rf "$workspace"
  exit "$status"
}
trap cleanup EXIT
run() {
  compose run --rm --no-deps -T -v "$source_directory/tests:/opt/docker-agents/tests:ro" \
    -v "$native/.tmp/bundled-marketplaces:/opt/agent-state/codex/.tmp/bundled-marketplaces:ro" codex "$@"
}
run bash -euo pipefail -c '
  node /opt/docker-agents/tests/test_settings_persistence.mjs write
  agent-entrypoint codex migrate-rollouts --apply --json > /tmp/rollout-migration.json
  node -e '\''const result = require("/tmp/rollout-migration.json"); require("node:assert/strict").deepEqual(result.outcomes.map(entry => entry.status), ["migrated"]);'\''
  test -n "$(find "$CODEX_SQLITE_HOME" -maxdepth 1 -name "thread_history_*.sqlite" -print -quit)"
  node -e '\''const fs = require("node:fs"); const {O_NOFOLLOW, O_WRONLY, O_TRUNC} = fs.constants; const fd = fs.openSync(`${process.env.CODEX_HOME}/.credentials.json`, O_NOFOLLOW | O_WRONLY | O_TRUNC); fs.writeFileSync(fd, "{} "); fs.closeSync(fd);'\''
  test "$(id -u)" = "$AGENT_UID"
  test "$(stat -c %a "$HOME/.ssh/id_ed25519")" = 600
  ssh -G example.invalid 2>/dev/null | grep -Fx "identityfile ~/.ssh/id_ed25519" >/dev/null
  public_key="$(ssh-keygen -y -P "" -f "$HOME/.ssh/id_ed25519")"
  test "$public_key" = "$(cat "$HOME/.ssh/id_ed25519.pub")"
  printf "ssh-probe.invalid %s\n" "$public_key" >> "$HOME/.ssh/known_hosts"
'
run bash -euo pipefail -c '
  ssh-keygen -F ssh-probe.invalid -f "$HOME/.ssh/known_hosts" >/dev/null
  node /opt/docker-agents/tests/test_settings_persistence.mjs read
  test -n "$(find "$CODEX_SQLITE_HOME" -maxdepth 1 -name "state_*.sqlite" -print -quit)"
  test -n "$(find "$CODEX_HOME/log" -maxdepth 1 -name "logs_*.sqlite" -print -quit)"
  test "$(cat "$CODEX_HOME/.credentials.json")" = "{} "
'
native_state > "$workspace/native-after"
cmp "$workspace/native-before" "$workspace/native-after"
test ! -e "$native/log"
test "$(cat "$native/.credentials.json")" = '{} '
test ! -e "$AGENT_HOST_HOME/.ssh/known_hosts"
test ! -e "$AGENT_HOST_HOME/.ssh/id_ed25519"
printf 'SSH-Schlüssel und known_hosts in zwei getrennten Containern geprüft.\n'
python3 - "$AGENT_HOST_HOME/.codex/config.toml" <<'CHECK'
import sys,tomllib
from pathlib import Path
config=tomllib.loads(Path(sys.argv[1]).read_text())
assert config['tui']['theme']=='github-light'
assert config['tui']['animations'] is False
assert config['mcp_servers']['context7']['command']=='npx'
print('Mac liest dieselben gespeicherten Einstellungen; native MCP-Befehle bleiben erhalten.')
CHECK
