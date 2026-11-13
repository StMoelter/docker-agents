import {chmod, mkdir, readFile, rename, writeFile} from 'node:fs/promises';
import {realpathSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parse as parseToml, stringify} from 'smol-toml';
import {parse as parseJsonc} from 'jsonc-parser';

const executableDirectory = '/opt/docker-agents/mcp/node_modules/.bin';
const localServers = {
  'chrome-devtools': {package: 'chrome-devtools-mcp', executable: 'chrome-devtools-mcp'},
  stitch: {package: '@_davideast/stitch-mcp', executable: 'stitch-mcp'},
  context7: {package: '@upstash/context7-mcp', executable: 'context7-mcp'},
  gitlab: {package: '@zereight/mcp-gitlab', executable: 'mcp-gitlab'},
};
const macPlugins = ['browser', 'codex-app-tools', 'unified-computer-use', 'code-review'];

export function createConfigurations(codexSource, opencodeSource) {
  const codex = structuredClone(codexSource);
  const opencode = structuredClone(opencodeSource);
  const servers = {};
  const openCodeServers = {};
  for (const [name, definition] of Object.entries(localServers)) {
    const source = codexSource.mcp_servers?.[name];
    const packageIndex = source?.args?.findIndex(argument =>
      argument === definition.package || argument.startsWith(`${definition.package}@`));
    if (source?.command !== 'npx' || packageIndex === undefined || packageIndex < 0) {
      throw new Error(`Serverdefinition prüfen: ${name}`);
    }
    const args = name === 'chrome-devtools'
      ? ['--headless', '--isolated', '--executablePath=/usr/bin/chromium', '--chromeArg=--no-sandbox', '--no-usage-statistics']
      : source.args.slice(packageIndex + 1);
    const server = {...source, command: `${executableDirectory}/${definition.executable}`, args, enabled: true};
    servers[name] = server;
    const environment = {...(source.env ?? {})};
    for (const name of source.env_vars ?? []) environment[name] = `{env:${name}}`;
    openCodeServers[name] = {type: 'local', command: [server.command, ...args], environment, enabled: true};
  }
  const linear = codexSource.mcp_servers?.linear;
  if (!linear?.url) throw new Error('Serverdefinition prüfen: linear');
  servers.linear = {...linear, enabled: true};
  openCodeServers.linear = {...(opencodeSource.mcp?.linear ?? {}), type: 'remote', url: linear.url, enabled: true};
  codex.mcp_servers = servers;
  codex.mcp_oauth_credentials_store = 'file';
  codex.cli_auth_credentials_store = 'file';
  for (const [name, configuration] of Object.entries(codex.plugins ?? {})) {
    if (macPlugins.includes(name.split('@')[0])) configuration.enabled = false;
  }
  opencode.mcp = openCodeServers;
  return {codex, opencode};
}

export async function writeConfigurations({codexPath, opencodePath, outputDirectory}) {
  const codex = parseToml(await readFile(codexPath, 'utf8'));
  const errors = [];
  const opencode = parseJsonc(await readFile(opencodePath, 'utf8'), errors, {allowTrailingComma: true});
  if (errors.length || !opencode || typeof opencode !== 'object' || Array.isArray(opencode)) {
    throw new Error('OpenCode-Konfiguration prüfen.');
  }
  const configurations = createConfigurations(codex, opencode);
  await mkdir(outputDirectory, {recursive: true, mode: 0o700});
  await chmod(outputDirectory, 0o700);
  for (const [name, content] of [
    ['codex.toml', stringify(configurations.codex)],
    ['opencode.json', `${JSON.stringify(configurations.opencode, null, 2)}\n`],
  ]) {
    const destination = join(outputDirectory, name);
    const temporary = `${destination}.tmp`;
    await writeFile(temporary, content, {mode: 0o600});
    await chmod(temporary, 0o600);
    await rename(temporary, destination);
  }
}

if (process.argv[1] && process.argv[1] !== '-' && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [codexPath, opencodePath, outputDirectory] = process.argv.slice(2);
  try {
    await writeConfigurations({codexPath, opencodePath, outputDirectory});
    console.log('Private MCP-Konfigurationen für Codex und OpenCode erstellt.');
  } catch {
    console.error('MCP-Konfiguration konnte nicht erstellt werden. Quelldateien und Serverdefinitionen prüfen.');
    process.exitCode = 1;
  }
}
