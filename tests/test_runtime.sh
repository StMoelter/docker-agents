#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
image=docker-agents-opencode:standalone
name="docode-test-$(uuidgen)"
temp="$(mktemp -d)"
cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker volume rm "$name" "$name-b" >/dev/null
  rm -rf "$temp"
}
trap cleanup EXIT
touch "$temp/socket"
printf 'CONTEXT7_API_KEY=offline-fixture\n' > "$temp/keys"
chmod 644 "$temp/keys"
docker run --rm --network none --entrypoint node -v "$PWD/mcp/configuration.mjs:/src/mcp/configuration.mjs:ro" -v "$PWD/tests/test_configuration.mjs:/src/tests/test_configuration.mjs:ro" "$image" --test /src/tests/test_configuration.mjs
docker volume create "$name" >/dev/null
docker volume create "$name-b" >/dev/null
run=(docker run --network none --init --log-driver none -e HOME=/opt/docode -e AGENT_UID=1000 -e AGENT_GID=1000
  -v "$PWD/tests/check_storage.mjs:/check.mjs:ro" -v "$temp/socket:/var/run/docker.sock" -v "$temp/keys:/run/mcp.env:ro")
"${run[@]}" --rm -v "$name:/opt/docode" "$image" bash -ec '
test "$(id -u)" = 1000
test "$(stat -c %a "$OPENCODE_CONFIG")" = 600
grep -q offline-fixture "$OPENCODE_CONFIG"
! env | grep -q offline-fixture
! command -v codex
opencode --version
echo marker > "$HOME/marker"
opencode --standalone session list >/dev/null
node --no-warnings /check.mjs seed
echo "{}" > "$HOME/state/model.json"
'
echo '' > "$temp/keys"
"${run[@]}" --rm -v "$name-b:/opt/docode" "$image" bash -ec 'test ! -e "$HOME/marker"; opencode --standalone session list >/dev/null; node --no-warnings /check.mjs empty'
"${run[@]}" --rm -v "$name:/opt/docode" "$image" bash -ec '
test -f "$HOME/marker"
test "$(cat "$HOME/state/model.json")" = "{}"
node --no-warnings /check.mjs verify
test -s "$HOME/.local/share/opencode/opencode.db"
! grep -q offline-fixture "$OPENCODE_CONFIG"
'
"${run[@]}" -d --name "$name" -v "$name:/opt/docode" -e DOCODE_URL=https://example.invalid "$image" mobile >/dev/null
for i in {1..30}; do
  if docker exec "$name" curl -s -o /dev/null http://127.0.0.1:4096; then break; fi
  sleep 1
done
docker exec "$name" curl -s -o /dev/null http://127.0.0.1:4096
# HTTP antwortet bereits während der Kopplung. Erst der Node-Wächter beendet den Start.
docker exec "$name" bash -ec '
for i in {1..30}; do
  children=( $(cat /proc/1/task/1/children) )
  if [ "$(cat /proc/${children[0]}/comm)" = node ]; then exit 0; fi
  sleep 1
done
exit 1'
docker kill --signal INT "$name" >/dev/null
for i in {1..15}; do
  if [ "$(docker inspect -f '{{.State.Running}}' "$name")" = false ]; then break; fi
  sleep 1
done
test "$(docker inspect -f '{{.State.ExitCode}}' "$name")" = 130
