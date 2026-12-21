#!/bin/bash
set -euo pipefail
[ "$(id -u)" != 0 ] || { printf 'Ohne sudo als Operator installieren.\n' >&2; exit 1; }
source_directory="$(cd "$(dirname "$0")" && pwd -P)"
target="$HOME/.local/share/docker-agents"
(
  umask 077
  ssh_directory="$target/private/ssh"
  key="$ssh_directory/id_ed25519"
  fail() { printf 'docker-agents: %s\n' "$1" >&2; exit 1; }
  [ ! -L "$target/private" ] && [ ! -L "$ssh_directory" ] \
    || fail 'Private Ablage und SSH-Verzeichnis dürfen keine symbolischen Verknüpfungen sein.'
  mkdir -p "$ssh_directory"
  chmod 700 "$target/private" "$ssh_directory"
  staging="$(mktemp -d "$ssh_directory/.key.XXXXXX")"
  trap 'rm -f "$staging/id_ed25519" "$staging/id_ed25519.pub"; rmdir "$staging"' EXIT
  if { [ -e "$key.pub" ] || [ -L "$key.pub" ]; } && [ ! -f "$key" ]; then
    fail 'Zum vorhandenen öffentlichen SSH-Schlüssel fehlt der private Schlüssel.'
  fi
  if [ ! -e "$key" ] && [ ! -L "$key" ]; then
    ssh-keygen -q -t ed25519 -N '' -C docker-agents -f "$staging/id_ed25519" </dev/null 2>/dev/null \
      || fail 'SSH-Schlüsselpaar konnte nicht erzeugt werden.'
    # Ein Hardlink veröffentlicht den fertigen Schlüssel ohne Überschreiben.
    ln "$staging/id_ed25519" "$key" 2>/dev/null || [ -f "$key" ] \
      || fail 'Privater SSH-Schlüssel konnte nicht gespeichert werden.'
  fi
  [ -f "$key" ] && [ ! -L "$key" ] || fail 'Privater SSH-Schlüssel ist keine reguläre Datei.'
  public_key="$(ssh-keygen -y -P '' -f "$key" </dev/null 2>/dev/null)" \
    || fail 'Privater SSH-Schlüssel ist ohne Passphrase nicht lesbar.'
  read -r algorithm public_value _ <<< "$public_key"
  [ "$algorithm" = ssh-ed25519 ] || fail 'Privater SSH-Schlüssel muss vom Typ Ed25519 sein.'
  if [ ! -e "$key.pub" ] && [ ! -L "$key.pub" ]; then
    printf '%s\n' "$public_key" > "$staging/id_ed25519.pub"
    ln "$staging/id_ed25519.pub" "$key.pub" 2>/dev/null || [ -f "$key.pub" ] \
      || fail 'Öffentlicher SSH-Schlüssel konnte nicht gespeichert werden.'
  fi
  [ -f "$key.pub" ] && [ ! -L "$key.pub" ] \
    && [ "$(awk 'NF {print $1, $2}' "$key.pub")" = "$algorithm $public_value" ] \
    || fail 'Öffentlicher und privater Schlüssel bilden kein gültiges SSH-Schlüsselpaar.'
  chmod 600 "$key"
)
mkdir -p "$target/tests/fixtures" "$target/mcp" "$target/docs" "$target/updates"
for file in tests/test_opencode_state.sh opencode_state.py opencode_state.cjs updates/storage.py updates/session_backup.py updates/refresh.py updates/register.py Dockerfile compose.yaml compose.tailscale.yaml tailscale_sidecar.py tests/test_remote.py tests/test_tailscale.py tests/test_tailscale.sh entrypoint.sh agent-wrapper .dockerignore LICENSE README.md docs/mcp.md docs/verification.md docs/architecture.md docs/recovery.md install.sh mcp/package.json mcp/package-lock.json mcp/configuration.mjs mcp/codex-overrides.mjs tests/test_installation.sh tests/test_agent_cli.sh tests/test_wrapper.py tests/test_terminal_settings.py tests/test_codex_overrides.mjs tests/test_settings_persistence.mjs tests/test_settings_integration.sh tests/test_integration.sh tests/test_mcp_configuration.mjs tests/test_mcp_runtime.mjs tests/test_mcp_integration.sh tests/test_mcp_live.sh tests/fixtures/codex.toml tests/fixtures/opencode.jsonc; do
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
docker run --rm --network none --user "$(id -u):$(id -g)" --entrypoint node \
  --mount "type=bind,source=$HOME/.codex/config.toml,target=/input/codex.toml,readonly" \
  --mount "type=bind,source=$HOME/.config/opencode/opencode.jsonc,target=/input/opencode.jsonc,readonly" \
  --mount "type=bind,source=$target/private,target=/output" \
  docker-agents:local /opt/docker-agents/mcp/configuration.mjs /input/codex.toml /input/opencode.jsonc /output
if [ "$(uname -s)" = Darwin ]; then /usr/bin/python3 -B "$target/updates/register.py"; fi
printf 'Installiert: %s\n' "$target"
