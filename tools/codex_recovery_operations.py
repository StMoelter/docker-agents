"""Vorbereiten, explizites Übernehmen und konservatives Zurücknehmen."""

from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import tempfile
import uuid

from codex_recovery_guard import assert_idle
from codex_recovery_io import (DATABASES, FILES, SUFFIXES, RecoveryError, durable_copy,
                               file_record, inventory, private_directory, read_json,
                               same_payload, snapshot, sync_directory, verify_backup, write_json)
from codex_recovery_sqlite import audit, repair_database


def validate_records(records):
    if not isinstance(records, dict) or not set(DATABASES) <= records.keys() <= set(FILES):
        raise RecoveryError('Ungültige Dateiliste im Sicherungsmanifest.')
    for record in records.values():
        if not isinstance(record, dict) or set(record) != {'sha256', 'size', 'mode', 'uid', 'gid'}:
            raise RecoveryError('Ungültiger Dateinachweis im Sicherungsmanifest.')
        hashed = record['sha256']
        if (not isinstance(hashed, str) or len(hashed) != 64
                or any(char not in '0123456789abcdef' for char in hashed)
                or any(type(record[key]) is not int or record[key] < 0
                       for key in ('size', 'mode', 'uid', 'gid'))
                or record['uid'] != os.getuid() or record['mode'] > 0o777):
            raise RecoveryError('Ungültige Prüfsumme oder Dateirechte im Sicherungsmanifest.')


def load_run(home, run):
    if run.is_symlink() or not run.is_dir():
        raise RecoveryError('Wiederherstellungsverzeichnis fehlt oder ist eine Verknüpfung.')
    run = run.resolve()
    if run.stat().st_uid != os.getuid() or run.stat().st_mode & 0o077:
        raise RecoveryError('Wiederherstellungsverzeichnis muss privat sein und dem Benutzer gehören.')
    if any(path.is_symlink() for path in run.rglob('*')):
        raise RecoveryError('Verknüpfungen in der Wiederherstellungsablage sind nicht erlaubt.')
    manifest = read_json(run / 'manifest.json')
    if manifest.get('format') != 1 or manifest.get('source_home') != str(home.resolve()):
        raise RecoveryError('Sicherung gehört nicht zu diesem Codex-Verzeichnis.')
    validate_records(manifest.get('files'))
    verify_backup(run / 'original', manifest['files'])
    journal = read_json(run / 'journal.json')
    if journal.get('format') != 1:
        raise RecoveryError('Unbekanntes Ablaufprotokoll.')
    return run, manifest, journal


def prepare(home, backup_root, tools):
    home = home.resolve()
    assert_idle(home, tools)
    private_directory(backup_root)
    for previous in backup_root.glob('codex-db-*'):
        if (previous / 'journal.json').is_file():
            journal = read_json(previous / 'journal.json')
            manifest = read_json(previous / 'manifest.json')
            if (manifest.get('source_home') == str(home)
                    and journal.get('state') in ('applying', 'rolling_back')):
                raise RecoveryError('Unterbrochener Austausch vorhanden; zuerst dessen rollback ausführen.')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run = Path(tempfile.mkdtemp(prefix='codex-db-' + stamp + '-', dir=backup_root)).resolve()
    records = inventory(home)
    manifest = {'format': 1, 'source_home': str(home), 'files': records,
                'created_at': stamp, 'python_version': platform.python_version(),
                'sqlite_version': tools['sqlite_version']}
    write_json(run / 'manifest.json', manifest)
    write_json(run / 'journal.json', {'format': 1, 'state': 'preparing'})
    snapshot(home, run / 'original', records)
    assert_idle(home, tools)
    report = {'format': 1, 'status': 'blocked', 'databases': {}}
    for name in DATABASES:
        report['databases'][name] = repair_database(run / 'original', run / 'work',
                                                   run / 'candidates', name, tools['sqlite3'])
        if report['databases'][name]['status'] == 'repaired':
            report['databases'][name]['candidate'] = file_record(run / 'candidates' / name)
    assert_idle(home, tools)
    if inventory(home) != records:
        raise RecoveryError('Originale haben sich verändert; Vorbereitung ist nicht übernehmbar.')
    if all(result['status'] in ('unchanged', 'repaired') for result in report['databases'].values()):
        report['status'] = 'ready'
    write_json(run / 'report.json', report)
    write_json(run / 'journal.json', {'format': 1, 'state': 'prepared'})
    return run


def exchange_file(home, name, source, metadata):
    target = home / name
    if source is None:
        if os.path.lexists(target):
            target.unlink()
    else:
        temporary = home / ('.codex-recovery-' + uuid.uuid4().hex + '.tmp')
        try:
            durable_copy(source, temporary, metadata)
            if file_record(temporary) != metadata:
                raise RecoveryError('Vorbereitete Austauschdatei stimmt nicht mit dem Nachweis überein.')
            os.replace(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()
    sync_directory(home)


def approved_target(run, manifest):
    report = read_json(run / 'report.json')
    results = report.get('databases', {})
    if report.get('status') != 'ready' or set(results) != set(DATABASES):
        raise RecoveryError('Mindestens eine Datenbank ist nicht vollständig zur Übernahme freigegeben.')
    target = dict(manifest['files'])
    affected = []
    for name in DATABASES:
        result = results[name]
        if result['status'] == 'unchanged' and result['before']['healthy']:
            continue
        if result['status'] != 'repaired' or not result['before']['fingerprint']:
            raise RecoveryError('Datenbank hat keinen vollständigen Inhaltsnachweis.')
        candidate = run / 'candidates' / name
        if file_record(candidate) != result['candidate']:
            raise RecoveryError('Kandidat wurde seit der Vorbereitung verändert.')
        checked = audit(candidate)
        if not checked['healthy'] or checked['fingerprint'] != result['before']['fingerprint']:
            raise RecoveryError('Kandidat besteht die erneute Inhalts- und Integritätsprüfung nicht.')
        for suffix in SUFFIXES:
            entry = name + suffix
            if entry in target:
                affected.append(entry)
            target.pop(entry, None)
        target[name] = dict(manifest['files'][name], sha256=result['candidate']['sha256'],
                            size=result['candidate']['size'])
    return target, affected


def apply(home, run, tools):
    home = home.resolve()
    assert_idle(home, tools)
    run, manifest, journal = load_run(home, run)
    if journal['state'] == 'applied':
        if inventory(home) != journal['after']:
            raise RecoveryError('Daten wurden nach der Übernahme verändert.')
        return
    if journal['state'] != 'prepared':
        raise RecoveryError('Übernahme nicht zulässig; bei Unterbrechung zuerst rollback ausführen.')
    if inventory(home) != manifest['files']:
        raise RecoveryError('Originale wurden verändert; neue Vorbereitung erforderlich.')
    target, affected = approved_target(run, manifest)
    assert_idle(home, tools)
    if inventory(home) != manifest['files']:
        raise RecoveryError('Originale wurden vor der Übernahme verändert.')
    journal = {'format': 1, 'state': 'applying', 'before': manifest['files'],
               'after': target, 'affected': affected}
    write_json(run / 'journal.json', journal)
    current = dict(journal['before'])
    for name in affected:
        assert_idle(home, tools)
        if inventory(home) != current:
            raise RecoveryError('Dateien wurden während der Übernahme verändert; rollback prüfen.')
        metadata = target.get(name)
        exchange_file(home, name, run / 'candidates' / name if metadata else None, metadata)
        current.pop(name, None)
        if metadata:
            current[name] = metadata
    if inventory(home) != target:
        raise RecoveryError('Abschlussprüfung der Übernahme fehlgeschlagen; rollback prüfen.')
    journal['state'] = 'applied'
    write_json(run / 'journal.json', journal)


def rollback(home, run, tools):
    home = home.resolve()
    assert_idle(home, tools)
    run, manifest, journal = load_run(home, run)
    before = manifest['files']
    current = inventory(home)
    if journal['state'] == 'rolled_back' and current == before:
        return
    if journal['state'] not in ('applying', 'applied', 'rolling_back'):
        raise RecoveryError('Keine rücknehmbare Übernahme vorhanden.')
    after = journal.get('after')
    validate_records(after)
    affected = journal.get('affected')
    if (journal.get('before') != before or not isinstance(affected, list)
            or len(affected) != len(set(affected)) or not set(affected) <= set(FILES)
            or any(before.get(name) != after.get(name) and name not in affected for name in FILES)):
        raise RecoveryError('Ablaufprotokoll enthält widersprüchliche Dateinachweise.')
    for name in FILES:
        allowed = (before.get(name), after.get(name)) if name in affected else (before.get(name),)
        if current.get(name) not in allowed:
            raise RecoveryError('Neue oder unbekannte Änderungen vorhanden; Rücknahme verweigert.')
    journal['state'] = 'rolling_back'
    write_json(run / 'journal.json', journal)
    for name in affected:
        assert_idle(home, tools)
        if inventory(home) != current:
            raise RecoveryError('Dateien wurden während der Rücknahme verändert.')
        metadata = before.get(name)
        exchange_file(home, name, run / 'original' / name if metadata else None, metadata)
        current.pop(name, None)
        if metadata:
            current[name] = metadata
    if inventory(home) != before:
        raise RecoveryError('Abschlussprüfung der Rücknahme fehlgeschlagen.')
    journal['state'] = 'rolled_back'
    write_json(run / 'journal.json', journal)
