#!/bin/bash
set -euo pipefail
source_directory="$(cd "$(dirname "$0")/.." && pwd -P)"
workspace="$(mktemp -d '/tmp/docode ü.XXXXXX')"
workspace="$(cd "$workspace" && pwd -P)"
home="$workspace/home"
base="$home/.local/share/docker-agents"
project="docode-test-$$"
mkdir -p "$base/private/ssh" "$home"/{.agents,.codex,.config/opencode/skills/example,.local/state/opencode,.local/share/opencode} "$workspace"/{a,b}
cp "$source_directory"/{agent-wrapper,opencode_state.py,opencode_state.cjs} "$base/"
ln -s "$base/agent-wrapper" "$workspace/docode"
sed -e "s/^name: docker-agents/name: $project/" -e '/^  agent:$/a\
    network_mode: none\
    entrypoint: ["/bin/bash", "/probe.sh"]
' "$source_directory/compose.yaml" > "$base/compose.yaml"
printf '{"mcp":{}}\n' > "$base/private/opencode.json"
printf '{"model":"fixture/one", "mcp":{"unused":false},}\n' > "$home/.config/opencode/opencode.jsonc"
printf 'shared\n' > "$home/.config/opencode/skills/example/SKILL.md"
printf '{}\n' > "$home/.local/state/opencode/model.json"
db="$home/.local/share/opencode/opencode.db"
sqlite3 "$db" <<'SQL'
CREATE TABLE credential(id,integration_id,label,value,connector_id,method_id,active,time_created,time_updated);
INSERT INTO credential VALUES('example','fixture','fixture','{}',NULL,NULL,1,1,1);
CREATE TABLE kv(key,value,time_created,time_updated);
INSERT INTO kv VALUES('models-dev:v9:catalog','{}',1,1);
INSERT INTO kv VALUES('unrelated','{}',1,1);
CREATE TABLE session_v2(id);
INSERT INTO session_v2 VALUES('native');
SQL
export TEST_PROBE="$workspace/probe.sh"
export REAL_DOCKER="$(command -v docker)" TEST_PROJECT="$project"
export DOCKER_HOST="${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}"
export DOCKER_CONFIG="${DOCKER_CONFIG:-$HOME/.docker}"
cat > "$workspace/docker" <<'STUB'
#!/bin/bash
args=()
for arg in "$@"; do
  if [ "$arg" = docker-agents ]; then arg="$TEST_PROJECT"; fi
  args+=("$arg")
done
for index in "${!args[@]}"; do
  if [ "${args[index]}" = agent ]; then
    args=("${args[@]:0:index}" -v "$TEST_PROBE:/probe.sh:ro" "${args[@]:index}")
    break
  fi
done
exec "$REAL_DOCKER" "${args[@]}"
STUB
chmod +x "$workspace/docker"
cat > "$workspace/probe.sh" <<'PROBE'
set -eu
test "$(cat "$HOME/.config/opencode/skills/example/SKILL.md")" = shared
test "$(cat "$XDG_STATE_HOME/opencode/model.json")" = '{}'
node --no-warnings -e '
  const db = new (require("node:sqlite").DatabaseSync)(process.env.XDG_DATA_HOME+"/opencode/opencode.db");
  require("node:assert/strict").ok(db.prepare("SELECT value FROM kv WHERE key=?").get("models-dev:v9:catalog"));
'
exec agent-entrypoint "$@"
PROBE
volume() {
  printf 'docker-agents_opencode-'
  printf '%s' "$workspace/$1" | shasum -a 256 | cut -c1-24
}
cleanup() {
  for dir in a b; do docker volume rm "$(volume "$dir")" >/dev/null 2>&1 || true; done
  docker volume ls -q --filter "label=com.docker.compose.project=$project" | while read -r name; do docker volume rm "$name" >/dev/null; done
  docker network rm "${project}_default" >/dev/null 2>&1 || true
  rm -rf "$workspace"
}
trap cleanup EXIT
run() {
  (cd "$workspace/$1"; HOME="$home" PATH="$workspace:$PATH" "$workspace/docode" session list --format json) > "$workspace/list"
  grep -Eq '^\[\]$' "$workspace/list"
}
probe() {
  docker run --rm --network none -v "$(volume "$1"):/data" --entrypoint node docker-agents:local --no-warnings -e '
    const db = new (require("node:sqlite").DatabaseSync)("/data/opencode/opencode.db");
    const count = (sql) => db.prepare(sql).get().n;
    const assert = require("node:assert/strict");
    assert.equal(db.prepare("SELECT count(*) n FROM credential WHERE id=?").get("example").n,Number(process.argv[1]));
    assert.equal(db.prepare("SELECT value FROM kv WHERE key=?").get("unrelated"),undefined);

    assert.equal(count("SELECT count(*) n FROM session_v2"),0);
    const fs = require("node:fs");
    assert.equal(fs.existsSync("/data/marker"),process.argv[2]==="yes");
    fs.writeFileSync("/data/marker","ok");
  ' "$2" "$3"
}
cp "$db" "$workspace/original"
run a
cmp "$db" "$workspace/original"
probe a 1 no
grep -q 'fixture/one' "$base/private/opencode.json"
sqlite3 "$db" 'DELETE FROM credential'
printf '{"model":"fixture/two"}\n' > "$home/.config/opencode/opencode.jsonc"
run a
probe a 0 yes
grep -q 'fixture/two' "$base/private/opencode.json"
run b
probe b 0 no
test ! -e "$home/.local/state/opencode/service.json"
printf 'OpenCode-Datenbanken, Modellwechsel und Abmeldung offline geprüft.\n'
