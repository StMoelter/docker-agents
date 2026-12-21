import assert from 'node:assert/strict';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {join} from 'node:path';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {parse} from '../mcp/node_modules/smol-toml/dist/index.js';

const codexHome = process.env.CODEX_HOME;
const sharedHome = process.env.AGENT_CODEX_SHARED_HOME;
const path = join(codexHome, 'config.toml');
const before = parse(await readFile(join(sharedHome, 'config.toml'), 'utf8'));
const readOnly = process.argv[2] === 'read';
const threadId = '01950000-0000-7000-8000-000000000001';
const savedResponse = 'Synthetic Docker conversation response';
if (!readOnly) {
  const timestamp = '2026-12-01T10:00:00Z';
  const sessionDir = join(codexHome, 'sessions/2026/12/01');
  const events = [
    ['session_meta', {id: threadId, timestamp, cwd: process.cwd(), originator: 'codex_cli_rs', cli_version: '0.171.0', source: 'cli', model_provider: 'openai'}],
    ['event_msg', {type: 'task_started', turn_id: 'turn-1', model_context_window: 10000}],
    ['event_msg', {type: 'user_message', message: 'Synthetic Docker conversation input', images: [], local_images: [], text_elements: []}],
    ['response_item', {type: 'message', role: 'user', content: [{type: 'input_text', text: 'Synthetic Docker conversation input'}]}],
    ['response_item', {type: 'message', role: 'assistant', content: [{type: 'output_text', text: savedResponse}]}],
    ['event_msg', {type: 'agent_message', message: savedResponse}],
    ['event_msg', {type: 'task_complete', turn_id: 'turn-1', last_agent_message: savedResponse}],
  ];
  await mkdir(sessionDir, {recursive: true});
  await writeFile(join(sessionDir, `rollout-2026-12-01T10-00-00-${threadId}.jsonl`),
    events.map(([type, payload]) => JSON.stringify({timestamp, type, payload}) + '\n').join(''), {flag: 'wx'});
}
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
  await request('initialize', {clientInfo: {name: 'dcodex-settings-test', version: '1.0.0'}, capabilities: {experimentalApi: true}});
  server.stdin.write(JSON.stringify({method: 'initialized'}) + '\n');
  const effective = await request('config/read', {includeLayers: false});
  assert.equal(effective.config.mcp_servers.context7.command, '/opt/docker-agents/mcp/node_modules/.bin/context7-mcp');
  assert.equal(effective.config.cli_auth_credentials_store, 'file');
  assert.equal(effective.config.sqlite_home, join(codexHome, 'sqlite'));
  assert.equal(effective.config.log_dir, join(codexHome, 'log'));
  assert.equal(effective.config.memories.generate_memories, false);
  assert.equal(effective.config.memories.use_memories, true);
  const marketplace = effective.config.marketplaces['openai-bundled'].source;
  assert.equal(marketplace, join(codexHome, '.tmp/bundled-marketplaces/openai-bundled'));
  assert.equal(effective.config.plugins['shared-test-plugin@openai-bundled'].enabled, true);
  assert.equal(await readFile(join(marketplace, 'marker'), 'utf8'), 'Shared marketplace marker');
  const threads = await request('thread/list', {});
  assert.deepEqual(threads.data.map(thread => thread.id), [threadId]);
  if (readOnly) {
    assert.equal(effective.config.tui.theme, 'github-light');
    assert.equal(effective.config.tui.animations, false);
    assert.equal(before.mcp_servers.context7.command, 'npx');
    const resumed = await request('thread/resume', {threadId, excludeTurns: false});
    assert.ok(JSON.stringify(resumed.thread.turns).includes(savedResponse));
    const skills = await request('skills/list', {cwds: [process.cwd()]});
    assert.ok(skills.data.some(entry => entry.skills.some(skill => skill.name === 'shared-test-skill')));
    const memory = await request('thread/memory/read', {threadId});
    assert.ok(memory.summary.includes('Shared memory marker'));
    console.log('Codex lädt die Docker-Sitzung, die gemeinsamen Einstellungen, den Skill und die Memory-Zusammenfassung im neuen Container.');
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
