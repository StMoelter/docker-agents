// Der Hilfscontainer hat weder Netzwerk noch Zugriff auf die native Datenbank.
const fs = require('node:fs');
const {execFileSync} = require('node:child_process');
const {DatabaseSync} = require('node:sqlite');
const {parse} = require('/opt/docker-agents/mcp/node_modules/jsonc-parser');

function prepare() {
  const [uid, gid] = process.argv.slice(2).map(Number);
  if (!uid) throw Error();
  fs.chownSync('/data', uid, gid);
  process.setgroups([]);
  process.setgid(gid);
  process.setuid(uid);
  process.umask(0o077);
  fs.chmodSync('/data', 0o700);
  const {native, mcp, credentials, catalog} = JSON.parse(fs.readFileSync(0, 'utf8'));
  const errors = [];
  const config = parse(native, errors, {allowTrailingComma: true});
  if (errors.length || !config || typeof config !== 'object' || Array.isArray(config)) throw Error();
  fs.writeFileSync('/output/opencode.json', JSON.stringify({...config, mcp}, null, 2) + '\n', {flag: 'wx'});

  fs.mkdirSync('/data/state/opencode', {recursive: true});
  const file = '/data/opencode/opencode.db';
  if (!fs.existsSync(file)) {
    execFileSync('opencode', ['--standalone', 'session', 'list', '--format', 'json'], {
      env: {...process.env, HOME: '/tmp', XDG_DATA_HOME: '/data', OPENCODE_DISABLE_AUTOUPDATE: 'true'},
      cwd: '/tmp', stdio: 'ignore', timeout: 45000,
    });
  }
  const db = new DatabaseSync(file);
  try {
    db.exec('PRAGMA busy_timeout=5000; BEGIN IMMEDIATE');
    const ids = credentials.map(row => row[0]);
    const key = 'docker-agents:shared-credentials';
    const previous = db.prepare('SELECT value FROM kv WHERE key=?').get(key);
    const remove = db.prepare('DELETE FROM credential WHERE id=?');
    for (const id of JSON.parse(previous?.value ?? '[]')) {
      if (!ids.includes(id)) remove.run(id);
    }
    if (previous?.value !== JSON.stringify(ids)) {
      db.prepare('INSERT OR REPLACE INTO kv(key,value,time_created,time_updated) VALUES (?,?,?,?)')
        .run(key, JSON.stringify(ids), Date.now(), Date.now());
    }
    const save = db.prepare(`INSERT INTO credential
      (id,integration_id,label,value,connector_id,method_id,active,time_created,time_updated)
      VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
      integration_id=excluded.integration_id,label=excluded.label,value=excluded.value,
      connector_id=excluded.connector_id,method_id=excluded.method_id,active=excluded.active,
      time_updated=excluded.time_updated WHERE excluded.time_updated>credential.time_updated`);
    for (const row of credentials) save.run(...row);
    const cache = db.prepare(`INSERT INTO kv(key,value,time_created,time_updated) VALUES (?,?,?,?)
      ON CONFLICT(key) DO UPDATE SET value=excluded.value,time_updated=excluded.time_updated
      WHERE excluded.time_updated>kv.time_updated`);
    for (const row of catalog) cache.run(...row);
    db.exec('COMMIT');
  } finally {
    db.close();
  }
}

try {
  prepare();
} catch {
  console.error('OpenCode-Volume oder Modellkonfiguration konnte nicht vorbereitet werden.');
  process.exitCode = 1;
}
