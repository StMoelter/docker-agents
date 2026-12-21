#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
image="${1:-docker-agents:local}"
docker run --rm --network none --entrypoint bash \
  -e HOME=/tmp/install-home -e TEST_UID=1000 -e TEST_GID=1000 \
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
if [ -n "${SSH_TEST_CAPTURE:-}" ]; then
  # Die parallele SSH-Prüfung endet vor der MCP-Erzeugung.
  exec ssh-keygen -y -P "" -f "$HOME/.local/share/docker-agents/private/ssh/id_ed25519" > "$SSH_TEST_CAPTURE"
fi
exec node /opt/docker-agents/mcp/configuration.mjs "$HOME/.codex/config.toml" "$HOME/.config/opencode/opencode.jsonc" "$HOME/.local/share/docker-agents/private"
STUB
chmod +x /tmp/test-bin/docker
for name in dcodex docode; do
  ln -s "$HOME/.local/share/docker-agents/agent-wrapper" "/usr/local/bin/$name"
done
chown -R "$TEST_UID:$TEST_GID" "$HOME"
export PATH="/tmp/test-bin:$PATH"
install_as_operator() {
  setpriv --reuid="$TEST_UID" --regid="$TEST_GID" --clear-groups /source/install.sh
}
install_as_operator
target="$HOME/.local/share/docker-agents"
test -f "$target/tailscale_sidecar.py"
test -f "$target/compose.tailscale.yaml"
key="$target/private/ssh/id_ed25519"
test -f "$key" || { printf "Der Installer hat keinen SSH-Schlüssel erzeugt.\n" >&2; exit 1; }
test "$(stat -c %a "${key%/*}")" = 700
test "$(stat -c %a "$key")" = 600
test "$(stat -c %u:%g "$key")" = "$TEST_UID:$TEST_GID"
ssh-keygen -y -P "" -f "$key" > /tmp/initial-public-key
grep -q "^ssh-ed25519 " /tmp/initial-public-key
cmp -s /tmp/initial-public-key "$key.pub"
chmod 400 "$key"
install_as_operator
test "$(stat -c %a "$key")" = 600 || { printf "Der private SSH-Schlüssel hat nach der Neuinstallation nicht Modus 0600.\n" >&2; exit 1; }
cmp -s /tmp/initial-public-key "$key.pub"
rm "$key.pub"
install_as_operator
cmp -s /tmp/initial-public-key "$key.pub"
ssh-keygen -y -P "" -f "$key" > /tmp/current-public-key
cmp -s /tmp/initial-public-key /tmp/current-public-key
mv "$key" "$key.saved"
printf "invalid SSH test key\n" > /tmp/invalid-key
install -m 600 -o "$TEST_UID" -g "$TEST_GID" /tmp/invalid-key "$key"
if install_as_operator > /tmp/install-error 2>&1; then
  printf "Der Installer akzeptiert eine ungültige private Schlüsseldatei.\n" >&2
  exit 1
fi
grep -q "Privater SSH-Schlüssel ist ohne Passphrase nicht lesbar" /tmp/install-error
cmp -s /tmp/invalid-key "$key"
cmp -s /tmp/initial-public-key "$key.pub"
mv "$key.saved" "$key"
ssh-keygen -q -t ed25519 -N "" -C docker-agents-test -f /tmp/other-key
cp /tmp/other-key.pub "$key.pub"
chown "$TEST_UID:$TEST_GID" "$key.pub"
if install_as_operator > /tmp/install-error 2>&1; then
  printf "Der Installer akzeptiert ein widersprüchliches SSH-Schlüsselpaar.\n" >&2
  exit 1
fi
grep -q "SSH-Schlüsselpaar" /tmp/install-error
cmp -s /tmp/other-key.pub "$key.pub"
ssh-keygen -y -P "" -f "$key" > /tmp/current-public-key
cmp -s /tmp/initial-public-key /tmp/current-public-key
rm "$key"
if install_as_operator > /tmp/install-error 2>&1; then
  printf "Der Installer akzeptiert einen öffentlichen Schlüssel ohne Gegenstück.\n" >&2
  exit 1
fi
grep -q "fehlt der private Schlüssel" /tmp/install-error
test ! -e "$key"
cmp -s /tmp/other-key.pub "$key.pub"
rm "$key.pub"
SSH_TEST_CAPTURE="$HOME/first-install.pub" install_as_operator &
first_install=$!
SSH_TEST_CAPTURE="$HOME/second-install.pub" install_as_operator &
second_install=$!
wait "$first_install"
wait "$second_install"
ssh-keygen -y -P "" -f "$key" > /tmp/current-public-key
cmp -s /tmp/current-public-key "$key.pub"
cmp -s "$HOME/first-install.pub" "$key.pub"
cmp -s "$HOME/second-install.pub" "$key.pub"
mkdir -m 755 "$HOME/.ssh"
chown "$TEST_UID:$TEST_GID" "$HOME/.ssh"
mv "${key%/*}" "$target/private/ssh.saved"
ln -s "$HOME/.ssh" "${key%/*}"
if install_as_operator > /tmp/install-error 2>&1; then
  printf "Der Installer akzeptiert eine symbolisch verknüpfte SSH-Ablage.\n" >&2
  exit 1
fi
grep -q "symbolischen Verknüpfungen" /tmp/install-error
test "$(stat -c %a "$HOME/.ssh")" = 755
test ! -e "$HOME/.ssh/id_ed25519"
rm "${key%/*}"
mv "$target/private/ssh.saved" "${key%/*}"
for file in LICENSE README.md docs/mcp.md docs/verification.md docs/architecture.md docs/recovery.md tests/test_installation.sh; do
  test -f "$target/$file" || { printf "Installierte Datei fehlt: %s\n" "$file" >&2; exit 1; }
  cmp "/source/$file" "$target/$file"
done
for file in agent-wrapper entrypoint.sh install.sh; do test -x "$target/$file"; done
test ! -e "$target/AGENTS.md"
test ! -e "$target/.git"
test ! -e "$target/tools"
test "$(stat -c %a "$target/private")" = 700
test "$(stat -c %a "$target/private/codex.toml")" = 600
test "$(stat -c %a "$target/private/opencode.json")" = 600
cmp /tmp/original-codex.toml "$HOME/.codex/config.toml"
cmp /tmp/original-opencode.jsonc "$HOME/.config/opencode/opencode.jsonc"
printf "Installer isoliert geprüft; SSH-Schlüsselpaar, Quelldokumente, Dateirechte und private Testkonfigurationen korrekt.\n"
'
