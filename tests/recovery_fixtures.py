import os
from pathlib import Path
import sqlite3
import subprocess
import sys

SOURCE = Path(__file__).resolve().parents[1]
TOOLS = SOURCE / 'tools'
sys.path.insert(0, str(TOOLS))
DATABASES = ('state_5.sqlite', 'thread_history_1.sqlite')


def database(path):
    with sqlite3.connect(path) as db:
        db.executescript('''
            PRAGMA foreign_keys=ON;
            CREATE TABLE _sqlx_migrations(version INTEGER PRIMARY KEY, checksum BLOB);
            INSERT INTO _sqlx_migrations VALUES(1, X'0102');
            CREATE TABLE threads(id TEXT PRIMARY KEY, payload TEXT, value BLOB);
            CREATE INDEX idx_payload ON threads(payload);
            CREATE TABLE items(thread_id TEXT REFERENCES threads(id), value);
            INSERT INTO threads VALUES('one', 'private-test-message', X'0001');
            INSERT INTO threads VALUES('two', 'second', NULL);
            INSERT INTO items VALUES('one', 1);
            INSERT INTO items VALUES('one', 1);
            INSERT INTO items VALUES('two', 1.0);
            INSERT INTO items VALUES('two', NULL);
        ''')


def corrupt(path, name):
    with sqlite3.connect(path) as db:
        page = db.execute('SELECT rootpage FROM sqlite_master WHERE name=?', (name,)).fetchone()[0]
        size = db.execute('PRAGMA page_size').fetchone()[0]
    with path.open('r+b') as stream:
        stream.seek((page - 1) * size)
        if name == 'idx_payload':
            stream.seek(3, 1)
            cells = int.from_bytes(stream.read(2), 'big')
            stream.seek(-2, 1)
            stream.write((cells - 1).to_bytes(2, 'big'))
        else:
            stream.write(b'\x00')


def wal_database(path):
    code = '''import os, sqlite3, sys
db=sqlite3.connect(sys.argv[1])
db.execute('PRAGMA journal_mode=WAL')
db.execute('PRAGMA wal_autocheckpoint=0')
db.execute('CREATE TABLE messages(id INTEGER PRIMARY KEY, value TEXT)')
db.execute("INSERT INTO messages VALUES(1, 'wal-only-message')")
db.commit()
os._exit(0)
'''
    subprocess.run([sys.executable, '-B', '-c', code, str(path)], check=True)


def home(root):
    target = root / 'codex'
    target.mkdir()
    for name in DATABASES:
        database(target / name)
    return target


def inventory(root):
    return {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}
