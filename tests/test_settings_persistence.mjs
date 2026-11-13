import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {parse} from '../mcp/node_modules/smol-toml/dist/index.js';

const path = join(process.env.CODEX_HOME, 'config.toml');
const before = parse(await readFile(path, 'utf8'));
const readOnly = process.argv[2] === 'read';
const server = spawn('agent-entrypoint', ['codex', 'app-server'], {stdio: ['pipe', 'pipe', 'pipe']});
let diagnostics = '';
server.stderr.on('data', chunk => { diagnostics += chunk; });
const pending = new Map();
const output = createInterface({input: server.stdout});
output.on('line', line => {
  const response = JSON.parse(line);
  if (response.id !== undefined && pending.has(response.id)) {
    pending.get(response.id)(response);
    pending.delete(response.id);
  }
});
let nextId = 0;
async function request(method, params) {
  const id = ++nextId;
  const answer = new Promise(resolve => pending.set(id, resolve));
  server.stdin.write(JSON.stringify({id, method, params}) + '\n');
  const response = await answer;
  assert.equal(response.error, undefined, JSON.stringify(response.error));
  return response.result;
}
const timeout = setTimeout(() => {
  console.error('Zeitlimit beim Konfigurations-Schreibtest überschritten.');
  server.kill('SIGKILL');
  process.exitCode = 1;
}, 20000);
try {
  await request('initialize', {clientInfo: {name: 'dcodex-settings-test', version: '1.0.0'}});
  server.stdin.write(JSON.stringify({method: 'initialized'}) + '\n');
  const effective = await request('config/read', {includeLayers: false});
  assert.equal(effective.config.mcp_servers.context7.command, '/opt/docker-agents/mcp/node_modules/.bin/context7-mcp');
  assert.equal(effective.config.cli_auth_credentials_store, 'file');
  if (readOnly) {
    assert.equal(effective.config.tui.theme, 'github-light');
    assert.equal(effective.config.tui.animations, false);
    assert.equal(before.mcp_servers.context7.command, 'npx');
    console.log('Codex lädt Theme und Animationseinstellung im neuen Container.');
  } else {
    for (const [keyPath, value] of [['tui.theme', 'github-light'], ['tui.animations', false]]) {
      await request('config/value/write', {keyPath, value, mergeStrategy: 'upsert', filePath: path});
    }
    const after = parse(await readFile(path, 'utf8'));
    assert.equal(after.tui.theme, 'github-light');
    assert.equal(after.tui.animations, false);
    assert.deepEqual(after.mcp_servers, before.mcp_servers);
    assert.ok(!diagnostics.includes('failed to persist config'));
    console.log('Codex speichert Theme und Animationen über seine öffentliche Konfigurationsschnittstelle.');
  }
} finally {
  clearTimeout(timeout);
  output.close();
  const exited = once(server, 'exit');
  server.stdin.end();
  server.kill('SIGTERM');
  const force = setTimeout(() => server.kill('SIGKILL'), 5000);
  await exited;
  clearTimeout(force);
  server.stdout.destroy();
  server.stderr.destroy();
}
