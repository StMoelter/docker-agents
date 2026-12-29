#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
name="docode-test-$(uuidgen)"
cleanup() {
  docker rm -f "$name" >/dev/null 2>&1 || true
  rm -rf "$temp"
}
trap cleanup EXIT
touch "$temp/socket"
echo GITLAB_PERSONAL_ACCESS_TOKEN=offline-fixture > "$temp/keys"
chmod 644 "$temp/keys"
run=(docker run --network none --init --log-driver none -e HOME=/opt/docode --tmpfs /opt/docode
  -e AGENT_UID=1000 -e AGENT_GID=1000 -w /tmp/project
  -v "$PWD/tests/check_profile.mjs:/check.mjs:ro" -v "$temp/socket:/var/run/docker.sock" -v "$temp/keys:/run/mcp.env:ro")
image=docker-agents-opencode:standalone
"${run[@]}" --rm "$image" bash -ec '
cmp "$HOME/state/model.json" /opt/docker-agents/profile/default-model.json
opencode service start >/dev/null 2>&1
node /check.mjs local
'
"${run[@]}" -d --name "$name" -e DOCODE_URL=https://example.invalid "$image" mobile >/dev/null
docker exec --user 1000:1000 "$name" bash -ec '
for i in {1..30}; do
  if curl -s -o /dev/null http://127.0.0.1:4096; then break; fi
  sleep 1
done
files=(/tmp/tmp.*/state/opencode/service.json)
test "${#files[@]}" = 1 && test -r "${files[0]}"
runtime="${files[0]%/state/opencode/service.json}"
export XDG_CONFIG_HOME="$runtime/config" XDG_STATE_HOME="$runtime/state" OPENCODE_CONFIG="$runtime/mcp.json"
node /check.mjs mobile
'
