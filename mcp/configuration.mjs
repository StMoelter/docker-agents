import {readFileSync, writeFileSync} from 'node:fs';
import {parseEnv} from 'node:util';
import {pathToFileURL} from 'node:url';

const bin = '/opt/docker-agents/mcp/node_modules/.bin/';
const local = (name, args, environment = {}) => ({
  type: 'local', command: [bin + name, ...args], environment, enabled: true,
});

export function configuration(source) {
  const values = parseEnv(source);
  const mcp = {
    'chrome-devtools': local('chrome-devtools-mcp', [
      '--headless', '--isolated', '--executablePath=/usr/bin/chromium',
      '--chromeArg=--no-sandbox', '--no-usage-statistics',
    ]),
  };
  const {STITCH_API_KEY, CONTEXT7_API_KEY, GITLAB_PERSONAL_ACCESS_TOKEN,
    GITLAB_API_URL, LINEAR_API_KEY} = values;
  if (STITCH_API_KEY) mcp.stitch = local('stitch-mcp', ['proxy'], {STITCH_API_KEY});
  if (CONTEXT7_API_KEY) mcp.context7 = local('context7-mcp', [], {CONTEXT7_API_KEY});
  if (GITLAB_PERSONAL_ACCESS_TOKEN) {
    const url = new URL(GITLAB_API_URL || 'https://gitlab.com/api/v4');
    if (url.protocol !== 'https:' || url.username || url.password) throw new Error();
    mcp.gitlab = local('mcp-gitlab', [], {GITLAB_PERSONAL_ACCESS_TOKEN, GITLAB_API_URL: url.href});
  }
  if (LINEAR_API_KEY) mcp.linear = {
    type: 'remote', url: 'https://mcp.linear.app/mcp', enabled: true, oauth: false,
    headers: {Authorization: 'Bearer ' + LINEAR_API_KEY},
  };
  return {mcp};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const config = configuration(readFileSync('/run/mcp.env', 'utf8'));
    writeFileSync(process.env.OPENCODE_CONFIG, JSON.stringify(config), {mode: 0o600, flag: 'wx'});
  } catch {
    console.error('MCP-Konfiguration fehlgeschlagen. .env und GitLab-URL prüfen.');
    process.exitCode = 1;
  }
}
