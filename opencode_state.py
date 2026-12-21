"""Privates Docker-Volume vorbereiten. Nur Modellkatalog und Anmeldungen übertragen."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def shared_data(home):
    source = home / '.local/share/opencode/opencode.db'
    with closing(sqlite3.connect(source.as_uri() + '?mode=ro', uri=True)) as db:
        db.execute('BEGIN')
        credentials = db.execute(
            'SELECT id,integration_id,label,value,connector_id,method_id,active,time_created,time_updated '
            'FROM credential').fetchall()
        catalog = db.execute(
            "SELECT key,value,time_created,time_updated FROM kv WHERE key GLOB 'models-dev:*:catalog*'").fetchall()
    return dict(credentials=credentials, catalog=catalog)


def prepare(home, project):
    base = home / '.local/share/docker-agents'
    volume = 'docker-agents_opencode-' + hashlib.sha256(os.fsencode(project.resolve())).hexdigest()[:24]
    data = shared_data(home)
    config = base / 'private/opencode.json'
    data['native'] = (home / '.config/opencode/opencode.jsonc').read_text()
    data['mcp'] = json.loads(config.read_text())['mcp']
    with tempfile.TemporaryDirectory(dir=config.parent) as directory:
        subprocess.run([
            'docker', 'run', '--rm', '-i', '--network', 'none', '--entrypoint', 'node',
            '-v', volume + ':/data', '-v', str(base / 'opencode_state.cjs') + ':/prepare.cjs:ro',
            '-v', directory + ':/output', 'docker-agents:local', '--no-warnings', '/prepare.cjs',
            str(os.getuid()), str(os.getgid())],
            input=json.dumps(data).encode(), check=True, stdout=subprocess.DEVNULL, timeout=60)
        generated = Path(directory) / 'opencode.json'
        if generated.read_bytes() != config.read_bytes():
            generated.replace(config)
    return volume


if __name__ == '__main__':
    try:
        print(prepare(Path.home(), Path.cwd()))
    except (OSError, sqlite3.Error, ValueError, KeyError, subprocess.SubprocessError):
        sys.exit('Docker-OpenCode konnte Modellkonfiguration und Anmeldungen nicht übernehmen. Native OpenCode-2-Daten und Docker prüfen.')
