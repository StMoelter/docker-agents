import {readFile} from 'node:fs/promises';
import {realpathSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {parse, stringify} from 'smol-toml';
import {createConfigurations} from './configuration.mjs';

export function createCodexOverrides(source) {
  const {codex} = createConfigurations(source, {});
  const argumentsList = [];
  function add(path, value) {
    if (path.some(segment => segment.includes('.'))) {
      throw new Error('Konfigurationsname enthält einen nicht unterstützten Punkt.');
    }
    const serialized = stringify({value}).trimEnd().slice('value = '.length);
    argumentsList.push('-c', `${path.join('.')}=${serialized}`);
  }
  for (const [name, server] of Object.entries(codex.mcp_servers)) {
    for (const key of ['command', 'args', 'enabled']) {
      if (server[key] !== undefined) add(['mcp_servers', name, key], server[key]);
    }
  }
  for (const name of Object.keys(source.mcp_servers ?? {})) {
    if (!codex.mcp_servers[name]) add(['mcp_servers', name, 'enabled'], false);
  }
  for (const [name, plugin] of Object.entries(codex.plugins ?? {})) {
    if (plugin.enabled !== source.plugins[name].enabled) add(['plugins', name, 'enabled'], plugin.enabled);
  }
  add(['cli_auth_credentials_store'], 'file');
  add(['mcp_oauth_credentials_store'], 'file');
  return argumentsList;
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const source = parse(await readFile(process.argv[2], 'utf8'));
    const argumentsList = createCodexOverrides(source);
    process.stdout.write(`${argumentsList.join('\0')}\0`);
  } catch {
    console.error('Codex-Konfiguration konnte nicht geladen werden. Quelldatei und MCP-Definitionen prüfen.');
    process.exitCode = 1;
  }
}
