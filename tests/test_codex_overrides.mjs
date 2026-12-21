import assert from 'node:assert/strict';
import {readFile, mkdtemp, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {test} from 'node:test';
import {parse} from '../mcp/node_modules/smol-toml/dist/index.js';

const script = new URL('../mcp/codex-overrides.mjs', import.meta.url);
const fixture = new URL('fixtures/codex.toml', import.meta.url);

test('runtime overrides preserve shared preferences and disable unsupported native servers', async () => {
  const root = await mkdtemp(join(tmpdir(), 'codex-overrides-'));
  try {
    const path = join(root, 'config.toml');
    const content = 'model = "fixture-model"\n' + await readFile(fixture, 'utf8') + `
[mcp_servers.node_repl]
command = "/Applications/ChatGPT.app/node_repl"
[mcp_servers.other]
command = "not-installed"
[plugins."browser@openai-bundled"]
enabled = true
[plugins."pdf@example"]
enabled = true
[marketplaces.openai-bundled]
source_type = "local"
source = "/mock/macos/.codex/.tmp/bundled-marketplaces/openai-bundled"
[marketplaces.example]
source_type = "local"
source = "/mock/macos/.codex/custom-catalog"
[tui]
theme = "github-light"
`;
    await writeFile(path, content);
    const result = spawnSync(process.execPath, [script.pathname, path], {
      encoding: 'utf8', env: {...process.env, AGENT_CODEX_SHARED_HOME: '/mock/macos/.codex', CODEX_HOME: '/mock/docker'},
    });
    assert.equal(result.status, 0, result.stderr);
    const args = result.stdout.split('\0').filter(Boolean);
    const overrides = {};
    for (let index = 0; index < args.length; index += 2) {
      assert.equal(args[index], '-c');
      const assignment = args[index + 1];
      const separator = assignment.indexOf('=');
      overrides[assignment.slice(0, separator)] = parse(`value = ${assignment.slice(separator + 1)}`).value;
    }
    assert.equal(overrides['mcp_servers.node_repl.enabled'], false);
    assert.equal(overrides['mcp_servers.other.enabled'], false);
    assert.equal(overrides['plugins.browser@openai-bundled.enabled'], false);
    assert.equal(overrides['plugins.pdf@example.enabled'], undefined);
    assert.equal(overrides['marketplaces.openai-bundled.source'], '/mock/docker/.tmp/bundled-marketplaces/openai-bundled');
    assert.equal(overrides['marketplaces.example.source'], undefined);
    assert.equal(overrides['mcp_servers.context7.command'], '/opt/docker-agents/mcp/node_modules/.bin/context7-mcp');
    assert.deepEqual(overrides['mcp_servers.context7.args'], ['--api-key', 'fixture-key']);
    assert.ok(overrides['mcp_servers.chrome-devtools.args'].includes('--executablePath=/usr/bin/chromium'));
    assert.equal(overrides['cli_auth_credentials_store'], 'file');
    assert.equal(overrides['mcp_oauth_credentials_store'], 'file');
    assert.ok(!Object.keys(overrides).some(key => key.startsWith('tui') || key.startsWith('model')));
    assert.equal(await readFile(path, 'utf8'), content);
    await writeFile(path, content.replaceAll('fixture-key', 'changed-key'));
    const updated = spawnSync(process.execPath, [script.pathname, path], {encoding: 'utf8'});
    assert.equal(updated.status, 0, updated.stderr);
    assert.ok(updated.stdout.includes('changed-key'));
  } finally {
    await rm(root, {recursive: true, force: true});
  }
});

test('invalid configuration fails without exposing source contents or partial overrides', async () => {
  const root = await mkdtemp(join(tmpdir(), 'codex-invalid-'));
  try {
    const path = join(root, 'config.toml');
    await writeFile(path, 'secret="fixture-private-value"\ninvalid=[\n');
    const result = spawnSync(process.execPath, [script.pathname, path], {encoding: 'utf8'});
    assert.equal(result.status, 1);
    assert.equal(result.stdout, '');
    assert.ok(result.stderr.includes('Codex-Konfiguration'));
    assert.ok(!result.stderr.includes('fixture-private-value'));
  } finally {
    await rm(root, {recursive: true, force: true});
  }
});
