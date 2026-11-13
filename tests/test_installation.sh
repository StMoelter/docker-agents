#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
docker run --rm --network none --entrypoint bash \
  -e HOME=/tmp/install-home -e TEST_UID="$(id -u)" -e TEST_GID="$(id -g)" \
  --mount "type=bind,source=$source_directory,target=/source,readonly" "$image" -c '
set -euo pipefail
mkdir -p "$HOME/.codex" "$HOME/.config/opencode" /tmp/test-bin
cp /source/tests/fixtures/codex.toml "$HOME/.codex/config.toml"
cp /source/tests/fixtures/opencode.jsonc "$HOME/.config/opencode/opencode.jsonc"
cp "$HOME/.codex/config.toml" /tmp/original-codex.toml
cp "$HOME/.config/opencode/opencode.jsonc" /tmp/original-opencode.jsonc
cat > /tmp/test-bin/docker <<'"'"'STUB'"'"'
#!/bin/bash
set -euo pipefail
[ "$1:$2" = run:--rm ]
exec node /opt/docker-agents/mcp/configuration.mjs "$HOME/.codex/config.toml" "$HOME/.config/opencode/opencode.jsonc" "$HOME/.local/share/docker-agents/private"
STUB
chmod +x /tmp/test-bin/docker
for name in dcodex docode; do
  ln -s "$HOME/.local/share/docker-agents/agent-wrapper" "/usr/local/bin/$name"
done
chown -R "$TEST_UID:$TEST_GID" "$HOME"
export PATH="/tmp/test-bin:$PATH"
setpriv --reuid="$TEST_UID" --regid="$TEST_GID" --clear-groups /source/install.sh
setpriv --reuid="$TEST_UID" --regid="$TEST_GID" --clear-groups /source/install.sh
target="$HOME/.local/share/docker-agents"
for file in README.md docs/mcp.md docs/verification.md docs/architecture.md tests/test_installation.sh; do
  test -f "$target/$file" || { printf "Installierte Datei fehlt: %s\n" "$file" >&2; exit 1; }
  cmp "/source/$file" "$target/$file"
done
for file in agent-wrapper entrypoint.sh install.sh; do test -x "$target/$file"; done
test ! -e "$target/AGENTS.md"
test ! -e "$target/.git"
test "$(stat -c %a "$target/private")" = 700
test "$(stat -c %a "$target/private/codex.toml")" = 600
test "$(stat -c %a "$target/private/opencode.json")" = 600
cmp /tmp/original-codex.toml "$HOME/.codex/config.toml"
cmp /tmp/original-opencode.jsonc "$HOME/.config/opencode/opencode.jsonc"
printf "Installer zweimal isoliert geprüft; Quelldokumente, Dateirechte und private Testkonfigurationen korrekt.\n"
'
