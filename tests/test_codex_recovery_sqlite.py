from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

from recovery_fixtures import TOOLS, corrupt, database, inventory, wal_database


class RecoverySQLiteTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue((TOOLS / 'codex_recovery_sqlite.py').is_file(), 'SQLite recovery is missing')
        from codex_recovery_sqlite import audit, repair_database
        self.audit = audit
        self.repair_database = repair_database
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.original = self.root / 'original'
        self.original.mkdir()
        self.work = self.root / 'work'
        self.candidates = self.root / 'candidates'
        self.name = 'state_5.sqlite'
        self.path = self.original / self.name
        self.sqlite = '/usr/bin/sqlite3' if Path('/usr/bin/sqlite3').exists() else shutil.which('sqlite3')

    def repair(self):
        return self.repair_database(self.original, self.work, self.candidates, self.name, self.sqlite)

    def test_healthy_database_is_not_replaced(self):
        database(self.path)
        before = inventory(self.original)
        result = self.repair()
        self.assertEqual(result['status'], 'unchanged')
        self.assertEqual(inventory(self.original), before)
        self.assertFalse((self.candidates / self.name).exists())

    def test_corrupt_index_is_rebuilt_without_changing_records_or_schema(self):
        database(self.path)
        expected = self.audit(self.path)['fingerprint']
        corrupt(self.path, 'idx_payload')
        before = inventory(self.original)
        result = self.repair()
        self.assertEqual(result['status'], 'repaired')
        self.assertEqual(result['method'], 'reindex')
        after = self.audit(self.candidates / self.name)
        self.assertTrue(after['healthy'])
        self.assertEqual(after['fingerprint'], expected)
        self.assertEqual(inventory(self.original), before)

    def test_unreadable_table_blocks_replacement(self):
        database(self.path)
        corrupt(self.path, 'threads')
        before = inventory(self.original)
        result = self.repair()
        self.assertEqual(result['status'], 'blocked')
        self.assertIsNone(result['before']['fingerprint'])
        self.assertEqual(inventory(self.original), before)

    def test_recover_can_replace_an_unreadable_index_when_all_rows_are_readable(self):
        database(self.path)
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE INDEX idx_structural ON threads(payload)')
        expected = self.audit(self.path)['fingerprint']
        corrupt(self.path, 'idx_structural')
        result = self.repair()
        self.assertEqual(result['status'], 'repaired')
        self.assertEqual(result['method'], 'recover')
        self.assertEqual(self.audit(self.candidates / self.name)['fingerprint'], expected)

    def test_wal_records_are_included_without_changing_snapshot(self):
        wal_database(self.path)
        before = inventory(self.original)
        result = self.repair()
        self.assertEqual(result['status'], 'unchanged')
        self.assertEqual(result['before']['tables']['messages']['rows'], 1)
        self.assertEqual(inventory(self.original), before)

    def test_fingerprint_detects_types_duplicates_and_migration_changes(self):
        database(self.path)
        initial = self.audit(self.path)['fingerprint']
        with sqlite3.connect(self.path) as db:
            db.execute('DELETE FROM items WHERE rowid=(SELECT min(rowid) FROM items)')
        self.assertNotEqual(self.audit(self.path)['fingerprint'], initial)
        previous = self.audit(self.path)['fingerprint']
        with sqlite3.connect(self.path) as db:
            db.execute('UPDATE _sqlx_migrations SET checksum=X\'0304\'')
        self.assertNotEqual(self.audit(self.path)['fingerprint'], previous)
        previous = self.audit(self.path)['fingerprint']
        with sqlite3.connect(self.path) as db:
            db.execute('UPDATE items SET value=1.0 WHERE typeof(value)=\'integer\'')
        self.assertNotEqual(self.audit(self.path)['fingerprint'], previous)

    def test_foreign_key_violation_is_not_approved(self):
        database(self.path)
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO items VALUES('missing', 'orphan')")
        result = self.repair()
        self.assertEqual(result['status'], 'blocked')
        self.assertFalse(result['before']['healthy'])

    def test_report_contains_no_message_text(self):
        import json
        database(self.path)
        corrupt(self.path, 'threads')
        result = self.repair()
        self.assertNotIn('private-test-message', json.dumps(result))


if __name__ == '__main__':
    unittest.main()
