import assert from 'node:assert/strict';
import {mkdir, mkdtemp, readFile, writeFile, stat, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {test} from 'node:test';
import {createConfigurations, writeConfigurations} from '../mcp/configuration.mjs';

function sourceConfiguration() {
  return {
    model: 'existing-model',
    projects: {'/project': {trust_level: 'trusted'}},
    plugins: {'browser@openai-bundled': {enabled: true}, 'pdf@example': {enabled: true}},
    mcp_servers: {
      'chrome-devtools': {command: 'npx', args: ['chrome-devtools-mcp@latest']},
      stitch: {command: 'npx', args: ['-y', '@_davideast/stitch-mcp', 'proxy'], env: {STITCH_API_KEY: 'fixture-stitch'}},
      context7: {command: 'npx', args: ['-y', '@upstash/context7-mcp', '--api-key', 'fixture-context7']},
      gitlab: {command: 'npx', args: ['-y', '@zereight/mcp-gitlab'], env: {GITLAB_PERSONAL_ACCESS_TOKEN: 'fixture-gitlab'}},
      linear: {url: 'https://mcp.linear.app/mcp'},
      node_repl: {command: '/Applications/ChatGPT.app/node_repl'},
    },
  };
}

test('configuration module can be imported by a stdin script without running its CLI', () => {
  const result = spawnSync(process.execPath, ['--input-type=module', '-'], {
    input: `import ${JSON.stringify(new URL('../mcp/configuration.mjs', import.meta.url).href)}; console.log('import-ok');`,
    encoding: 'utf8',
  });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout.trim(), 'import-ok');
});

test('both agents receive the five servers with installed commands and original credentials', () => {
  const input = sourceConfiguration();
  const original = structuredClone(input);
  const output = createConfigurations(input, {model: 'native-opencode', mcp: {linear: {type: 'remote', oauth: {clientId: 'fixture-client'}}}});
  const names = ['chrome-devtools', 'context7', 'gitlab', 'linear', 'stitch'];
  assert.deepEqual(Object.keys(output.codex.mcp_servers).sort(), names);
  assert.deepEqual(Object.keys(output.opencode.mcp).sort(), names);
  assert.deepEqual(input, original);
  assert.equal(output.codex.model, 'existing-model');
  assert.equal(output.opencode.model, 'native-opencode');
  assert.equal(output.codex.mcp_oauth_credentials_store, 'file');
  assert.equal(output.codex.cli_auth_credentials_store, 'file');
  assert.equal(output.codex.plugins['browser@openai-bundled'].enabled, false);
  assert.equal(output.codex.plugins['pdf@example'].enabled, true);
  assert.deepEqual(output.codex.projects, original.projects);
  for (const name of names.filter(name => name !== 'linear')) {
    const server = output.codex.mcp_servers[name];
    assert.match(server.command, /^\/opt\/docker-agents\/mcp\/node_modules\/\.bin\//);
    assert.equal(server.enabled, true);
    assert.deepEqual(output.opencode.mcp[name].command, [server.command, ...server.args]);
    assert.deepEqual(output.opencode.mcp[name].environment, server.env ?? {});
    assert.equal(output.opencode.mcp[name].enabled, true);
  }
  assert.deepEqual(output.codex.mcp_servers.context7.args, ['--api-key', 'fixture-context7']);
  assert.deepEqual(output.codex.mcp_servers.stitch.args, ['proxy']);
  assert.equal(output.opencode.mcp.gitlab.environment.GITLAB_PERSONAL_ACCESS_TOKEN, 'fixture-gitlab');
  assert.equal(output.opencode.mcp.linear.url, 'https://mcp.linear.app/mcp');
  assert.equal(output.opencode.mcp.linear.oauth.clientId, 'fixture-client');
});

test('Chromium runs headless with a separate profile per server', () => {
  const output = createConfigurations(sourceConfiguration(), {});
  const args = output.codex.mcp_servers['chrome-devtools'].args;
  assert.ok(args.includes('--headless'));
  assert.ok(args.includes('--isolated'));
  assert.ok(args.includes('--executablePath=/usr/bin/chromium'));
  assert.ok(args.includes('--chromeArg=--no-sandbox'));
  assert.ok(args.includes('--no-usage-statistics'));
});

test('writes private configurations, parses JSONC, preserves native sources and refreshes snapshots', async () => {
  const root = await mkdtemp(join(tmpdir(), 'mcp-configuration-'));
  try {
    const codexPath = join(root, 'config.toml');
    const opencodePath = join(root, 'opencode.jsonc');
    const outputDirectory = join(root, 'private');
    const {stringify, parse} = await import('../mcp/node_modules/smol-toml/dist/index.js');
    const source = stringify(sourceConfiguration());
    await writeFile(codexPath, source);
    await writeFile(opencodePath, '{ // comment\n "model": "keep",\n}');
    await writeConfigurations({codexPath, opencodePath, outputDirectory});
    assert.equal((await stat(outputDirectory)).mode & 0o777, 0o700);
    for (const name of ['codex.toml', 'opencode.json']) {
      assert.equal((await stat(join(outputDirectory, name))).mode & 0o777, 0o600);
    }
    assert.equal(await readFile(codexPath, 'utf8'), source);
    assert.equal(await readFile(opencodePath, 'utf8'), '{ // comment\n "model": "keep",\n}');
    assert.equal(JSON.parse(await readFile(join(outputDirectory, 'opencode.json'))).model, 'keep');
    await writeFile(codexPath, source.replace('fixture-gitlab', 'changed-gitlab'));
    await writeConfigurations({codexPath, opencodePath, outputDirectory});
    const generated = parse(await readFile(join(outputDirectory, 'codex.toml'), 'utf8'));
    assert.equal(generated.mcp_servers.gitlab.env.GITLAB_PERSONAL_ACCESS_TOKEN, 'changed-gitlab');
  } finally {
    await rm(root, {recursive: true, force: true});
  }
});

test('invalid input fails without printing secrets or replacing an existing configuration', async () => {
  const root = await mkdtemp(join(tmpdir(), 'mcp-invalid-'));
  try {
    const codexPath = join(root, 'config.toml');
    const opencodePath = join(root, 'opencode.jsonc');
    await writeFile(codexPath, 'secret="fixture-private-value"\ninvalid=[\n');
    await writeFile(opencodePath, '{}');
    await mkdir(join(root, 'private'));
    await writeFile(join(root, 'private', 'codex.toml'), 'unchanged');
    const result = spawnSync(process.execPath, ['mcp/configuration.mjs', codexPath, opencodePath, join(root, 'private')],
      {cwd: new URL('..', import.meta.url), encoding: 'utf8'});
    assert.equal(result.status, 1);
    assert.ok(result.stderr.includes('MCP-Konfiguration'));
    assert.ok(!result.stderr.includes('fixture-private-value'));
    assert.equal(await readFile(join(root, 'private', 'codex.toml'), 'utf8'), 'unchanged');
  } finally {
    await rm(root, {recursive: true, force: true});
  }
});
