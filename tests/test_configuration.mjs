import test from 'node:test';
import assert from 'node:assert/strict';
import {configuration} from '../mcp/configuration.mjs';

test('empty configuration', () => {
  assert.deepEqual(Object.keys(configuration('STITCH_API_KEY=').mcp), ['chrome-devtools']);
});
test('all services, literal values and key rotation', () => {
  const {mcp} = configuration(`CONTEXT7_API_KEY='fixture $HOME #1'
STITCH_API_KEY=sample
GITLAB_PERSONAL_ACCESS_TOKEN=fixture
LINEAR_API_KEY=sample`);
  assert.equal(Object.keys(mcp).length, 5);
  assert.equal(mcp.context7.environment.CONTEXT7_API_KEY, 'fixture $HOME #1');
  assert.equal(mcp.gitlab.environment.GITLAB_API_URL, 'https://gitlab.com/api/v4');
  assert.equal(mcp.linear.headers.Authorization, 'Bearer sample');
  assert.equal(mcp.stitch.environment.STITCH_API_KEY, 'sample');
  assert.equal(configuration('STITCH_API_KEY=new').mcp.stitch.environment.STITCH_API_KEY, 'new');
});
test('reject insecure endpoints', () => {
  assert.throws(() => configuration('GITLAB_PERSONAL_ACCESS_TOKEN=fixture\nGITLAB_API_URL=http://example.invalid'));
});
