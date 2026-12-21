#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
export SMOKE_IMAGE="${1:-docker-agents:local}"
export AGENT_UID="$(id -u)" AGENT_GID="$(id -g)"
if [ -n "${DOCKER_HOST:-}" ]; then
  endpoint="$DOCKER_HOST"
elif [ -n "${DOCKER_CONTEXT:-}" ]; then
  endpoint="$(docker context inspect "$DOCKER_CONTEXT" --format '{{.Endpoints.docker.Host}}')"
else
  endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
fi
case "$endpoint" in unix://*) export AGENT_DOCKER_SOCKET="${endpoint#unix://}" ;; *) exit 1 ;; esac
docker run --rm --network none --entrypoint bash \
  -e HOME=/tmp/agent-home -e CODEX_HOME=/tmp/agent-home/.codex \
  -e AGENT_UID=1000 -e AGENT_GID=20 "$SMOKE_IMAGE" -c '
set -euo pipefail
mkdir -p "$HOME/preserved/nested"
touch "$HOME/preserved/nested/file" /var/run/docker.sock
chown -R 1000:1000 "$HOME"
agent-entrypoint bash -c '\''[ "$(id -u):$(id -g)" = 1000:20 ]'\''
for path in "$HOME" "$HOME/preserved" "$HOME/preserved/nested" "$HOME/preserved/nested/file"; do
  actual="$(stat -c %u:%g "$path")"
  [ "$actual" = 1000:1000 ] || { printf "Dateibesitz verändert: %s %s\\n" "$path" "$actual" >&2; exit 1; }
done
printf "existing-home-ownership: unchanged\\n"
'
for identity in 501:20 1000:1000 1000:20 1501:1501; do
  docker run --rm --mount "type=bind,source=$AGENT_DOCKER_SOCKET,target=/var/run/docker.sock" \
    -e HOME=/tmp/agent-home -e CODEX_HOME=/tmp/agent-home/.codex \
    -e AGENT_UID="${identity%:*}" -e AGENT_GID="${identity#*:}" "$SMOKE_IMAGE" bash -c '
set -euo pipefail
[ "$(id -u)" = "$AGENT_UID" ]
[ "$(id -g)" = "$AGENT_GID" ]
account="$(getent passwd "$AGENT_UID")"
IFS=: read -r name password uid gid description directory shell <<< "$account"
[ "$gid" = "$AGENT_GID" ]
[ "$directory" = "$HOME" ]
ssh -T -F /dev/null -G example.invalid >/dev/null
printf "identity-ok: %s:%s %s\\n" "$uid" "$gid" "$directory"
'
done
workspace="$(mktemp -d '/tmp/docker-agents ü test.XXXXXX')"
workspace="$(cd "$workspace" && pwd -P)"
export AGENT_HOST_HOME="$workspace/home" AGENT_WORKDIR="$workspace/project"
export SMOKE_PROJECT="docker-agents-smoke-$$"
outer_project="$SMOKE_PROJECT-agent"
mkdir -p "$AGENT_WORKDIR" "$AGENT_HOST_HOME/.codex" "$AGENT_HOST_HOME/.agents" \
  "$AGENT_HOST_HOME/.config/opencode" "$AGENT_HOST_HOME/.local/share/opencode" \
  "$AGENT_HOST_HOME/.local/state/opencode" "$AGENT_HOST_HOME/.local/share/docker-agents/private/ssh"
printf '{}\n' > "$AGENT_HOST_HOME/.config/opencode/opencode.jsonc"
printf '{}\n' > "$AGENT_HOST_HOME/.local/share/docker-agents/private/opencode.json"
printf 'services:\n  agent:\n    image: %s\n    network_mode: none\n' "$SMOKE_IMAGE" > "$workspace/image.yaml"
compose() {
  docker compose --env-file /dev/null -f "$source_directory/compose.yaml" -f "$workspace/image.yaml" -p "$outer_project" "$@"
}
cleanup() {
  status=$?
  compose down --volumes >/dev/null || status=1
  rm -rf "$workspace"
  exit "$status"
}
trap cleanup EXIT
printf 'mount-ok\n' > "$AGENT_WORKDIR/marker"
cat > "$AGENT_WORKDIR/compose.yaml" <<'YAML'
services:
  check:
    image: ${SMOKE_IMAGE:?}
    entrypoint: /bin/sh
    command: ["-c", "test \"$$(cat /probe)\" = mount-ok"]
    network_mode: none
    volumes:
      - ./marker:/probe:ro
YAML
compose run --rm --no-deps -T -e SMOKE_PROJECT -e SMOKE_IMAGE agent bash -c '
set -euo pipefail
printf "identity: "; id
printf "working-directory: "; pwd
[ "$(id -u)" = "$AGENT_UID" ]
printf "docker: "; docker version --format "{{.Client.Version}} / {{.Server.Version}}"
docker compose version
docker buildx version
node --version
[ "$(cat marker)" = mount-ok ]
printf "write-ok\n" > created-in-container
trap '\''docker compose -p "$SMOKE_PROJECT" down --remove-orphans'\'' EXIT
docker compose -p "$SMOKE_PROJECT" up --abort-on-container-exit --exit-code-from check
docker compose -p "$SMOKE_PROJECT" down --remove-orphans
trap - EXIT
docker inspect "$HOSTNAME" --format "agent-alive: {{.State.Running}}"
agent-entrypoint opencode session list --format json > /tmp/opencode-sessions.json
node -e '\''require("node:assert/strict").deepEqual(require("/tmp/opencode-sessions.json"), []);'\''
'
[ "$(cat "$AGENT_WORKDIR/created-in-container")" = write-ok ]
printf 'HOST_FILE: '; stat -f '%u:%g %Sp' "$AGENT_WORKDIR/created-in-container"
