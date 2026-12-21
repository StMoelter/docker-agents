"""Konservative Zugriffsprüfung; beendet selbst keine Programme."""

import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess

from codex_recovery_io import FILES, RecoveryError


def run(args):
    try:
        env = dict(os.environ)
        if '--host' in args:
            env.pop('DOCKER_CONTEXT', None)
            env.pop('DOCKER_HOST', None)
        return subprocess.run(args, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired):
        raise RecoveryError('Werkzeugaufruf fehlgeschlagen oder Zeitlimit erreicht.') from None


def discover_tools():
    if sqlite3.sqlite_version_info < (3, 37):
        raise RecoveryError('Python benötigt SQLite ab Version 3.37.')
    result = {}
    for name in ('ps', 'lsof', 'docker'):
        executable = shutil.which(name)
        if not executable:
            raise RecoveryError('Benötigtes Werkzeug fehlt: ' + name)
        result[name] = executable
    sqlite = '/usr/bin/sqlite3'
    if not Path(sqlite).is_file():
        sqlite = shutil.which('sqlite3')
    if not sqlite:
        raise RecoveryError('Benötigtes Werkzeug fehlt: sqlite3')
    result['sqlite3'] = sqlite
    command = [sqlite, '-batch', '-init', '/dev/null', ':memory:']
    version = run(command + ['SELECT sqlite_version();'])
    help_result = run(command + ['.help recover'])
    if version.returncode or version.stderr or help_result.returncode or '.recover' not in help_result.stdout:
        raise RecoveryError('SQLite-Werkzeug ist nicht für die Wiederherstellung verfügbar.')
    result['sqlite_version'] = version.stdout.strip()
    return result


def checked(args):
    result = run(args)
    if result.returncode or result.stderr:
        raise RecoveryError('Zugriffsprüfung fehlgeschlagen; keine sichere Freigabe möglich.')
    return result.stdout


def assert_idle(home, tools):
    home = home.resolve()
    processes = checked([tools['ps'], '-axo', 'pid=,comm='])
    if not processes.strip():
        raise RecoveryError('Prozessliste ist leer; Zugriffe sind nicht prüfbar.')
    for line in processes.splitlines():
        fields = line.strip().split(None, 1)
        if len(fields) != 2 or not fields[0].isdigit():
            raise RecoveryError('Prozessliste ist nicht zuverlässig auswertbar.')
        name = Path(fields[1]).name.lower()
        if name == 'codex' or name.startswith('codex-'):
            raise RecoveryError('Codex läuft noch. Alle zugreifenden Codex-Programme geordnet beenden.')
    files = [str(home / name) for name in FILES if os.path.lexists(home / name)]
    if files:
        opened = run([tools['lsof'], '-n', '-P', '-F', 'pfn', '--'] + files)
        if opened.returncode != 1 or opened.stdout or opened.stderr:
            raise RecoveryError('Datenbankdateien sind geöffnet oder ihre Zugriffe nicht sicher prüfbar.')
    endpoint = os.environ.get('DOCKER_HOST', '').strip()
    if not endpoint:
        args = [tools['docker'], 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}']
        context = os.environ.get('DOCKER_CONTEXT', '').strip()
        endpoint = checked(args + ([context] if context else [])).strip()
    if not endpoint.startswith('unix:///'):
        raise RecoveryError('Docker muss über einen lokalen Unix-Socket geprüft werden.')
    docker = [tools['docker'], '--host', endpoint]
    ids = checked(docker + ['ps', '-q']).split()
    if not ids:
        return
    mounts = checked(docker + ['inspect', '--format', '{{json .Mounts}}'] + ids).splitlines()
    if len(mounts) != len(ids):
        raise RecoveryError('Docker-Container konnten nicht vollständig geprüft werden.')
    try:
        for line in mounts:
            entries = json.loads(line)
            if not isinstance(entries, list):
                raise ValueError
            for mount in entries:
                if mount.get('Type') != 'bind':
                    continue
                source = Path(mount['Source']).resolve()
                if source == home or source in home.parents or home in source.parents:
                    raise RecoveryError('Ein Docker-Container bindet das Codex-Verzeichnis ein.')
    except (KeyError, TypeError, ValueError):
        raise RecoveryError('Docker-Mounts sind nicht zuverlässig auswertbar.') from None
