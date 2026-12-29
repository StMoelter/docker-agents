#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
export HOME="$temp/home" PATH="$temp/bin:$PATH" DOCKER_HOST=unix:///tmp/fake.sock
mkdir -p "$HOME" "$temp/bin" "$temp/source" "$temp/project a" "$temp/project-b"
cp agent-wrapper install.sh compose*.yaml "$temp/source/"
cp .env.example "$temp/source/.env"
cat > "$temp/bin/docker" <<'STUB'
#!/bin/bash
set -eu
if [ "$1" = build ]; then exit 0; fi
test "$1" = compose
test "$2" = --env-file && test "$3" = /dev/null
test "$DOCODE_ENV" = "$(cd "$HOME/../source" && pwd -P)/.env"
test "$AGENT_WORKDIR" = "$(pwd -P)"
test "${!#}" = 'two words'
echo "$DOCODE_PROJECT"
STUB
chmod +x "$temp/bin/docker"
"$temp/source/install.sh" >/dev/null
"$temp/source/install.sh" >/dev/null
installed="$HOME/.local/share/docode-standalone/agent-wrapper"
ln "$installed" "$temp/old"
echo '# update' >> "$temp/source/agent-wrapper"
mv "$temp/bin/docker" "$temp/bin/docker.saved"
printf '#!/bin/bash\nexit 1\n' > "$temp/bin/docker"
chmod +x "$temp/bin/docker"
"$temp/source/install.sh" --wrapper-only >/dev/null
mv "$temp/bin/docker.saved" "$temp/bin/docker"
cmp "$temp/old" agent-wrapper
cmp "$installed" "$temp/source/agent-wrapper"
cd "$temp/project a"
echo 'COMPOSE_FILE=missing' > .env
wrapper="$HOME/.local/bin/docode"
first="$("$wrapper" run 'two words')"
test "${#first}" = 24
test "$first" = "$("$wrapper" run 'two words')"
if "$wrapper" --tailscale </dev/null 2>/dev/null; then exit 1; fi
cd "$temp/project-b"
test "$first" != "$("$wrapper" run 'two words')"
