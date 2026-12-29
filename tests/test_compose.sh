#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
export REAL_DOCKER="$(command -v docker)" DOCKER_CONFIG="${DOCKER_CONFIG:-$HOME/.docker}"
export HOME="$temp/home" PATH="$temp/bin:$PATH"
mkdir -p "$HOME" "$temp/bin" "$temp/project a" "$temp/source"
cp .env.example "$temp/source/.env"
cp install.sh agent-wrapper compose*.yaml "$temp/source/"
touch "$temp/socket"
cat > "$temp/offline.yaml" <<'YAML'
services:
  agent:
    network_mode: none
YAML
cat > "$temp/bin/docker" <<'STUB'
#!/bin/bash
set -eu
if [ "$1" = build ]; then exit 0; fi
if [ "$1" = compose ]; then
  export AGENT_DOCKER_SOCKET="$HOME/../socket"
  test "$8" = run
  exec "$REAL_DOCKER" "${@:1:7}" -f "$HOME/../offline.yaml" "${@:8}"
fi
exec "$REAL_DOCKER" "$@"
STUB
chmod +x "$temp/bin/docker"
project="$(cd "$temp/project a" && pwd -P)"
hash="$(printf %s "$project" | shasum -a 256 | cut -c1-24)"
cleanup() {
  "$REAL_DOCKER" volume rm "docode-standalone_home-$hash" >/dev/null 2>&1 || true
  rm -rf "$temp"
}
trap cleanup EXIT
"$temp/source/install.sh" >/dev/null
cd "$project"
echo 'COMPOSE_FILE=missing' > .env
"$HOME/.local/bin/docode" --version | grep -F '2.6.4'
"$HOME/.local/bin/docode" session list >/dev/null
