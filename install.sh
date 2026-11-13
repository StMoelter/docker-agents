#!/bin/bash
set -euo pipefail
[ "$(id -u)" != 0 ] || { printf 'Ohne sudo als Operator installieren.\n' >&2; exit 1; }
source_directory="$(cd "$(dirname "$0")" && pwd -P)"
target="$HOME/.local/share/docker-agents"
mkdir -p "$target/tests/fixtures" "$target/mcp" "$target/docs"
for file in Dockerfile compose.yaml entrypoint.sh agent-wrapper .dockerignore README.md docs/mcp.md docs/verification.md docs/architecture.md install.sh mcp/package.json mcp/package-lock.json mcp/configuration.mjs mcp/codex-overrides.mjs tests/test_installation.sh tests/test_wrapper.py tests/test_terminal_settings.py tests/test_codex_overrides.mjs tests/test_settings_persistence.mjs tests/test_settings_integration.sh tests/test_integration.sh tests/test_mcp_configuration.mjs tests/test_mcp_runtime.mjs tests/test_mcp_integration.sh tests/test_mcp_live.sh tests/fixtures/codex.toml tests/fixtures/opencode.jsonc; do
  if [ "$source_directory" != "$target" ]; then cp "$source_directory/$file" "$target/$file"; fi
done
chmod +x "$target/agent-wrapper" "$target/entrypoint.sh" "$target/install.sh"
for name in dcodex docode; do
  destination="/usr/local/bin/$name"
  if [ -e "$destination" ] || [ -L "$destination" ]; then
    [ "$(readlink "$destination")" = "$target/agent-wrapper" ] || { printf 'Vorhandenen Befehl nicht überschrieben: %s\n' "$destination" >&2; exit 1; }
  else
    ln -s "$target/agent-wrapper" "$destination"
  fi
done
umask 077
mkdir -p "$target/private"
chmod 700 "$target/private"
docker run --rm --network none --user "$(id -u):$(id -g)" --entrypoint node \
  --mount "type=bind,source=$HOME/.codex/config.toml,target=/input/codex.toml,readonly" \
  --mount "type=bind,source=$HOME/.config/opencode/opencode.jsonc,target=/input/opencode.jsonc,readonly" \
  --mount "type=bind,source=$target/private,target=/output" \
  docker-agents:local /opt/docker-agents/mcp/configuration.mjs /input/codex.toml /input/opencode.jsonc /output
printf 'Installiert: %s\n' "$target"
