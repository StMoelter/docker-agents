import assert from 'node:assert/strict';
import {execFileSync, spawnSync} from 'node:child_process';
import {readFileSync, readdirSync, statSync} from 'node:fs';

const profile = '/opt/docker-agents/profile';
const config = process.env.XDG_CONFIG_HOME + '/opencode';
const read = file => readFileSync(file, 'utf8');
assert.equal(read(config + '/AGENTS.md'), read(profile + '/AGENTS.md'));
assert.equal(statSync(config + '/skills').mode & 0o222, 0);
const agents = JSON.parse(execFileSync('opencode', ['debug', 'agents']));
const definitions = readdirSync(profile + '/agents');
assert.equal(definitions.length, 10);
for (const file of definitions) {
  const source = read(profile + '/agents/' + file);
  const agent = agents.find(a => a.id === file.slice(0, -3));
  assert.ok(agent, file);
  assert.equal(agent.mode, source.match(/^mode: (.+)$/m)[1]);
  const {providerID, id, variant} = agent.model;
  assert.equal(providerID + '/' + id + (variant ? '#' + variant : ''), source.match(/^model: "(.+)"$/m)[1]);
}

const expected = [
  'archify', 'goal-to-linear-backlog', 'implement-ticket', 'refinement', 'typesafe-ai',
  'executing-plans', 'finishing-a-development-branch', 'receiving-code-review',
  'requesting-code-review', 'subagent-driven-development', 'systematic-debugging',
  'test-driven-development', 'using-git-worktrees', 'verification-before-completion',
  'writing-plans', 'writing-skills',
];
let skills;
for (let attempt = 0; attempt < 10; attempt++) {
  skills = JSON.parse(execFileSync('opencode', ['api', 'skill.list'])).data;
  if (expected.every(name => skills.some(s => s.name === name))) break;
  await new Promise(resolve => setTimeout(resolve, 300));
}
for (const name of expected) assert.ok(skills.some(s => s.name === name), name);
console.log(process.argv[2], expected.length, definitions.length);

if (process.argv[2] === 'local') {
  const helper = profile + '/skills/implement-ticket/scripts/git-credential-pflegepraxis';
  const request = 'protocol=https\nhost=gitlab.com\npath=stmoelter/pflegepraxis.git\n\n';
  function query(input, action = 'get') {
    const result = spawnSync(helper, [action], {input, encoding: 'utf8'});
    assert.equal(result.status, 0);
    return result.stdout;
  }
  assert.ok(query(request) === 'username=oauth2\npassword=offline-fixture\n\n');
  for (const value of ['https', 'gitlab.com', 'pflegepraxis.git']) {
    assert.ok(!query(request.replace(value, 'other')));
  }
  assert.ok(!query(request, 'store'));
  assert.ok(!query(request, 'erase'));
}
