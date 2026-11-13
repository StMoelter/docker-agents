import {readFile} from 'node:fs/promises';
import {Client} from '../mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js';
import {StdioClientTransport} from '../mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js';
import {StreamableHTTPClientTransport} from '../mcp/node_modules/@modelcontextprotocol/sdk/dist/esm/client/streamableHttp.js';
import {parse} from '../mcp/node_modules/smol-toml/dist/index.js';
import {join} from 'node:path';

const configuration = parse(await readFile(process.argv[2], 'utf8'));
const names = process.argv.slice(3);
let failed = false;
for (const name of names.length ? names : Object.keys(configuration.mcp_servers)) {
  const server = configuration.mcp_servers[name];
  const client = new Client({name: 'docker-agents-check', version: '1.0.0'});
  try {
    const options = {};
    if (!server.command && process.env.MCP_CHECK_CODEX_HOME) {
      const credentials = JSON.parse(await readFile(join(process.env.MCP_CHECK_CODEX_HOME, '.credentials.json'), 'utf8'));
      const credential = Object.values(credentials).find(entry => entry.server_name === name && entry.server_url === server.url);
      if (!credential?.access_token) throw new Error('missing OAuth credential');
      options.requestInit = {headers: {Authorization: `Bearer ${credential.access_token}`}};
    }
    if (!server.command && process.env.MCP_CHECK_OPENCODE_DATA_HOME) {
      const credentials = JSON.parse(await readFile(join(process.env.MCP_CHECK_OPENCODE_DATA_HOME, 'mcp-auth.json'), 'utf8'));
      const credential = credentials[name];
      if (!credential?.tokens?.accessToken || credential.serverUrl !== server.url) throw new Error('missing OAuth credential');
      options.requestInit = {headers: {Authorization: `Bearer ${credential.tokens.accessToken}`}};
    }
    const transport = server.command
      ? new StdioClientTransport({command: server.command, args: server.args, env: {...process.env, ...server.env}, stderr: 'pipe'})
      : new StreamableHTTPClientTransport(new URL(server.url), options);
    await client.connect(transport, {timeout: 30000});
    const {tools} = await client.listTools({}, {timeout: 30000});
    if (!tools.length) throw new Error('empty tools');
    console.log(`${name}: verbunden, ${tools.length} Werkzeuge`);
    if (name === 'chrome-devtools') {
      const result = await client.callTool({name: 'list_pages', arguments: {}}, undefined, {timeout: 30000});
      if (result.isError) throw new Error('browser failed');
      console.log('chrome-devtools: eigener Browser gestartet');
    }
    if (process.env.MCP_CHECK_READ === 'true' && name === 'gitlab') {
      const result = await client.callTool({name: 'list_projects', arguments: {per_page: 1, owned: true}}, undefined, {timeout: 30000});
      if (result.isError) throw new Error('GitLab read failed');
      console.log('gitlab: lesender Anbieteraufruf erfolgreich');
    }
    if (process.env.MCP_CHECK_READ === 'true' && name === 'stitch') {
      const result = await client.callTool({name: 'list_projects', arguments: {}}, undefined, {timeout: 30000});
      if (result.isError) throw new Error('Stitch read failed');
      console.log('stitch: lesender Anbieteraufruf erfolgreich');
    }
    if (process.env.MCP_CHECK_READ === 'true' && name === 'linear') {
      const result = await client.callTool({name: 'list_teams', arguments: {limit: 1}}, undefined, {timeout: 30000});
      if (result.isError) throw new Error('Linear read failed');
      console.log('linear: lesender Anbieteraufruf erfolgreich');
    }
    if (process.env.MCP_CHECK_CONTEXT7_READ === 'true' && name === 'context7') {
      const result = await client.callTool({name: 'resolve-library-id', arguments: {libraryName: 'Node.js', query: 'Node.js documentation'}}, undefined, {timeout: 30000});
      if (result.isError || !result.content?.some(item => item.text?.includes('Available Libraries'))) throw new Error('Context7 read failed');
      console.log('context7: lesender Anbieteraufruf erfolgreich');
    }
  } catch {
    failed = true;
    console.error(`${name}: Verbindung oder Prüfaufruf fehlgeschlagen; Anmeldung und Erreichbarkeit prüfen.`);
  } finally {
    await client.close();
  }
}
process.exitCode = failed ? 1 : 0;
