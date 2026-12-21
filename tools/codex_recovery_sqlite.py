"""SQLite-Prüfungen und Reparatur ausschließlich privater Arbeitskopien."""

from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess

SUFFIXES = ('', '-wal', '-shm', '-journal')


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def row_digest(row):
    values = []
    for value in row:
        if value is None:
            values.append(['null'])
        elif isinstance(value, bytes):
            values.append(['blob', value.hex()])
        elif isinstance(value, float):
            values.append(['real', struct.pack('>d', value).hex()])
        elif isinstance(value, int):
            values.append(['integer', str(value)])
        else:
            values.append(['text', value])
    return digest(values)


def identifier(name):
    return '"' + name.replace('"', '""') + '"'


def connect(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=rw', uri=True)
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA cell_size_check=ON')
    return db


def audit(path):
    result = {'healthy': False, 'fingerprint': None, 'tables': {},
              'integrity_ok': False, 'foreign_keys_ok': False, 'readable': False}
    try:
        db = connect(path)
    except sqlite3.Error:
        return result
    try:
        try:
            result['integrity_ok'] = list(db.execute('PRAGMA integrity_check')) == [('ok',)]
        except sqlite3.Error:
            pass
        try:
            result['foreign_keys_ok'] = not list(db.execute('PRAGMA foreign_key_check'))
        except sqlite3.Error:
            pass
        schema = list(db.execute('SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name'))
        result['schema_digest'] = digest(schema)
        result['user_version'] = db.execute('PRAGMA user_version').fetchone()[0]
        result['application_id'] = db.execute('PRAGMA application_id').fetchone()[0]
        for kind, name, _, sql in schema:
            if kind != 'table':
                continue
            if sql and 'CREATE VIRTUAL TABLE' in sql.upper():
                return result
            table = identifier(name)
            columns = {row[1].lower() for row in db.execute(f'PRAGMA table_xinfo({table})')}
            without_rowid = next(row[4] for row in db.execute('PRAGMA table_list')
                                 if row[0] == 'main' and row[1] == name)
            rowid = next((key for key in ('_rowid_', 'rowid', 'oid') if key not in columns), None)
            if not without_rowid and rowid is None:
                return result
            selection = '*' if without_rowid else rowid + ',*'
            hashes = Counter(row_digest(row) for row in db.execute(
                f'SELECT {selection} FROM {table} NOT INDEXED'))
            result['tables'][name] = {'rows': sum(hashes.values()),
                                     'digest': digest(sorted(hashes.items()))}
        result['readable'] = True
        result['fingerprint'] = digest([result['schema_digest'], result['user_version'],
                                        result['application_id'], result['tables']])
        result['healthy'] = result['integrity_ok'] and result['foreign_keys_ok']
    except (sqlite3.Error, StopIteration):
        pass
    finally:
        db.close()
    return result


def copy_database(original, destination, name):
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    for suffix in SUFFIXES:
        source = original / (name + suffix)
        if source.exists():
            target = destination / source.name
            shutil.copyfile(source, target)
            target.chmod(0o600)
    return destination / name


def reindex(path):
    try:
        db = connect(path)
        try:
            db.execute('REINDEX')
            db.commit()
        finally:
            db.close()
        return True
    except sqlite3.Error:
        return False


def recover(source, target, sqlite_binary, directory):
    """SQL-Ausgabe und Werkzeugfehler enthalten möglicherweise private Inhalte."""
    with (directory / 'recovery.sql').open('xb') as sql, (directory / 'sqlite.log').open('xb') as log:
        os.chmod(sql.name, 0o600)
        os.chmod(log.name, 0o600)
        command = [sqlite_binary, '-init', '/dev/null', '-batch', '-bail']
        output = subprocess.run(command + [str(source), '.recover --ignore-freelist'],
                                stdout=sql, stderr=log, cwd=directory)
        if output.returncode:
            return False
        sql.flush()
        target.touch(mode=0o600, exist_ok=False)
        with Path(sql.name).open('rb') as stream:
            output = subprocess.run(command + [str(target)], stdin=stream,
                                    stdout=log, stderr=log, cwd=directory)
        return output.returncode == 0


def standalone(source, target):
    target.touch(mode=0o600, exist_ok=False)
    db = connect(source)
    output = sqlite3.connect(target)
    try:
        db.backup(output)
    finally:
        output.close()
        db.close()


def repair_database(original, work, candidates, name, sqlite_binary):
    work.mkdir(mode=0o700, parents=True, exist_ok=True)
    candidates.mkdir(mode=0o700, parents=True, exist_ok=True)
    source = copy_database(original, work / (name + '-reindex'), name)
    before = audit(source)
    result = {'status': 'blocked', 'method': 'none', 'before': before}
    if before['healthy']:
        result['status'] = 'unchanged'
        return result
    result['method'] = 'reindex'
    reindex(source)
    after = audit(source)
    if not after['healthy']:
        source = copy_database(original, work / (name + '-recover'), name)
        rescued = source.parent / 'rescued.sqlite'
        result['method'] = 'recover'
        if not recover(source, rescued, sqlite_binary, source.parent):
            result['reason'] = 'recovery_failed'
            return result
        source = rescued
        after = audit(source)
    result['after'] = after
    if not before['readable']:
        result['reason'] = 'source_unreadable'
    elif not after['healthy']:
        result['reason'] = 'candidate_invalid'
    elif before['fingerprint'] != after['fingerprint']:
        result['reason'] = 'content_mismatch'
    else:
        target = candidates / name
        standalone(source, target)
        final = audit(target)
        if final['healthy'] and final['fingerprint'] == before['fingerprint']:
            result['status'] = 'repaired'
        else:
            result['reason'] = 'candidate_invalid'
    return result
