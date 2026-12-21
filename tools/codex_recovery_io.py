"""Private Sicherungen, Prüfsummen und dauerhafte Dateischreibvorgänge."""

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile

DATABASES = ('state_5.sqlite', 'thread_history_1.sqlite')
SUFFIXES = ('', '-wal', '-shm', '-journal')
FILES = tuple(name + suffix for name in DATABASES for suffix in SUFFIXES)


class RecoveryError(Exception):
    """Ausschließlich feste, für die Terminalausgabe geeignete Meldungen."""


def private_directory(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or not path.is_dir() or path.stat().st_uid != os.getuid():
        raise RecoveryError('Ablage ist kein eigenes reguläres Verzeichnis.')


def sync_directory(path):
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def file_record(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid() or before.st_nlink != 1:
        raise RecoveryError('Datei ist nicht regulär, nicht eindeutig oder gehört einem anderen Benutzer.')
    hashed = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            hashed.update(chunk)
    after = path.lstat()
    stable = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns',
              'st_mode', 'st_uid', 'st_gid', 'st_nlink')
    if any(getattr(before, key) != getattr(after, key) for key in stable):
        raise RecoveryError('Datei wurde während der Prüfung verändert.')
    return {'sha256': hashed.hexdigest(), 'size': before.st_size,
            'mode': stat.S_IMODE(before.st_mode), 'uid': before.st_uid, 'gid': before.st_gid}


def inventory(directory):
    if directory.is_symlink() or not directory.is_dir():
        raise RecoveryError('Codex-Verzeichnis fehlt oder ist eine Verknüpfung.')
    for pattern in ('state_*.sqlite', 'thread_history_*.sqlite'):
        if any(path.name not in DATABASES for path in directory.glob(pattern)):
            raise RecoveryError('Nicht unterstützte Datenbankversion vorhanden.')
    result = {name: file_record(directory / name) for name in FILES
              if os.path.lexists(directory / name)}
    if not all(name in result for name in DATABASES):
        raise RecoveryError('Mindestens eine der beiden erwarteten Datenbanken fehlt.')
    return result


def same_payload(first, second):
    return all(first[key] == second[key] for key in ('sha256', 'size'))


def durable_copy(source, target, metadata=None):
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as output, source.open('rb') as stream:
        shutil.copyfileobj(stream, output)
        if metadata:
            os.fchown(output.fileno(), metadata['uid'], metadata['gid'])
            os.fchmod(output.fileno(), metadata['mode'])
        output.flush()
        os.fsync(output.fileno())


def verify_backup(directory, records):
    actual = inventory(directory)
    if actual.keys() != records.keys() or any(not same_payload(actual[name], records[name])
                                             for name in records):
        raise RecoveryError('Sicherung stimmt nicht mit den gespeicherten Prüfsummen überein.')


def snapshot(source, target, records):
    if inventory(source) != records:
        raise RecoveryError('Quelldateien wurden verändert; neue Vorbereitung erforderlich.')
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name in records:
        durable_copy(source / name, target / name)
    sync_directory(target)
    verify_backup(target, records)
    if inventory(source) != records:
        raise RecoveryError('Quelldateien wurden während der Sicherung verändert.')


def write_json(path, value):
    descriptor, temporary = tempfile.mkstemp(prefix='.write-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=True, sort_keys=True, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def read_json(path):
    file_record(path)
    with path.open(encoding='utf-8') as stream:
        return json.load(stream)


@contextmanager
def maintenance_lock(root, home):
    private_directory(root)
    name = hashlib.sha256(str(home).encode()).hexdigest()[:24]
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    descriptor = os.open(root / ('.recovery-' + name + '.lock'), flags, 0o600)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RecoveryError('Eine andere Wiederherstellung läuft bereits.') from None
        yield
    finally:
        os.close(descriptor)
