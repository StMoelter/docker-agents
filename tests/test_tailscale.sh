#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DOCODE_ENV=/tmp/fake.env AGENT_WORKDIR=/tmp/project AGENT_UID=1000 AGENT_GID=1000
DOCODE_PROJECT="$(uuidgen | tr -d - | cut -c1-24 | tr A-F a-f)"
export AGENT_DOCKER_SOCKET=/tmp/fake.sock DOCODE_PROJECT
export DOCODE_SIDECAR="smoke-$DOCODE_PROJECT"
workspace="$(mktemp -d)"
cat > "$workspace/offline.yaml" <<'YAML'
services:
  tailscale:
    network_mode: none
  agent:
    entrypoint: ["bash", "-ec"]
    volumes: !reset []

YAML
compose() {
  docker compose --env-file /dev/null -p "$DOCODE_SIDECAR" -f compose.yaml -f compose.tailscale.yaml -f "$workspace/offline.yaml" "$@"
}
cleanup() {
  docker rm -f "$DOCODE_SIDECAR" >/dev/null
  compose down --volumes
  rm -f "$workspace/offline.yaml"
  rmdir "$workspace"
}
trap cleanup EXIT
id="$(compose run --rm --no-deps -d --name "$DOCODE_SIDECAR" --label "smoke=$DOCODE_PROJECT" tailscale)"
test "$(docker inspect -f '{{len .Mounts}} {{.HostConfig.LogConfig.Type}}' "$id")" = '1 none'
test "$(docker ps -aq --no-trunc --filter "label=smoke=$DOCODE_PROJECT")" = "$id"
docker exec "$id" sh -ec 'for i in 1 2 3 4 5; do
  if tailscale --socket=/tmp/tailscaled.sock status --json 2>/dev/null | grep -q NeedsLogin; then exit 0; fi
  sleep 1
done
exit 1'
docker exec "$id" touch /var/lib/tailscale/test-marker
if compose run --rm --no-deps -d --name "$DOCODE_SIDECAR" tailscale >/dev/null 2>&1; then exit 1; fi
docker rm -f "$id" >/dev/null
id="$(compose run --rm --no-deps -d --name "$DOCODE_SIDECAR" tailscale)"
docker exec "$id" test -f /var/lib/tailscale/test-marker
namespace="$(docker exec "$id" readlink /proc/self/ns/net)"
compose run --rm --no-deps -T -e EXPECTED="$namespace" agent '
export HOME=/tmp/offline
test "$(readlink /proc/self/ns/net)" = "$EXPECTED"
opencode service set hostname 127.0.0.1
opencode service set port 4096
opencode pair --url https://example.invalid >/dev/null 2>&1
test "$(opencode service get remote)" = false
curl -s -o /dev/null http://127.0.0.1:4096
'
