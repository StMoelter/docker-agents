import json
import sqlite3
from unittest.mock import patch

from recovery_fixtures import DATABASES, corrupt, inventory
from recovery_workflow_case import WorkflowCase


class RecoveryOperationsTest(WorkflowCase):
    def test_prepare_preserves_sources_and_creates_ready_report(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        before = inventory(self.home)
        run = self.prepare()
        self.assertEqual(inventory(self.home), before)
        report = self.storage.read_json(run / 'report.json')
        self.assertEqual(report['status'], 'ready')
        self.assertEqual(report['databases'][DATABASES[0]]['status'], 'repaired')
        self.assertEqual(report['databases'][DATABASES[1]]['status'], 'unchanged')
        self.assertGreaterEqual(self.idle.call_count, 2)
        self.assertNotIn('private-test-message', json.dumps(report))

    def test_apply_repairs_only_damaged_database_and_rollback_restores_bytes(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        (self.home / (DATABASES[0] + '-wal')).touch()
        (self.home / (DATABASES[0] + '-shm')).touch()
        before = inventory(self.home)
        run = self.prepare()
        self.apply(run)
        self.assertNotEqual(inventory(self.home)[DATABASES[0]], before[DATABASES[0]])
        self.assertEqual(inventory(self.home)[DATABASES[1]], before[DATABASES[1]])
        self.assertFalse((self.home / (DATABASES[0] + '-wal')).exists())
        self.assertEqual(self.storage.read_json(run / 'journal.json')['state'], 'applied')
        self.rollback(run)
        self.assertEqual(inventory(self.home), before)
        self.assertEqual(self.storage.read_json(run / 'journal.json')['state'], 'rolled_back')

    def test_blocked_history_prevents_entire_exchange(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        corrupt(self.home / DATABASES[1], 'threads')
        before = inventory(self.home)
        run = self.prepare()
        self.assertEqual(self.storage.read_json(run / 'report.json')['status'], 'blocked')
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(run)
        self.assertEqual(inventory(self.home), before)

    def test_healthy_prepare_and_apply_do_not_replace_files(self):
        before = self.storage.inventory(self.home)
        inodes = {name: (self.home / name).stat().st_ino for name in DATABASES}
        run = self.prepare()
        self.apply(run)
        self.assertEqual(self.storage.inventory(self.home), before)
        self.assertEqual({name: (self.home / name).stat().st_ino for name in DATABASES}, inodes)

    def test_repeated_apply_and_rollback_are_safe(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        before = inventory(self.home)
        run = self.prepare()
        self.apply(run)
        applied = inventory(self.home)
        self.apply(run)
        self.assertEqual(inventory(self.home), applied)
        self.rollback(run)
        self.rollback(run)
        self.assertEqual(inventory(self.home), before)
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(run)

    def test_changes_after_prepare_require_new_run(self):
        run = self.prepare()
        with sqlite3.connect(self.home / DATABASES[0]) as db:
            db.execute("UPDATE threads SET payload='new message'")
        current = inventory(self.home)
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(run)
        self.assertEqual(inventory(self.home), current)

    def test_changes_after_apply_cannot_be_overwritten_by_rollback(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        run = self.prepare()
        self.apply(run)
        with sqlite3.connect(self.home / DATABASES[0]) as db:
            db.execute("UPDATE threads SET payload='new message'")
        current = inventory(self.home)
        with self.assertRaises(self.storage.RecoveryError):
            self.rollback(run)
        self.assertEqual(inventory(self.home), current)

    def test_damaged_backup_or_candidate_blocks_exchange(self):
        for directory in ('original', 'candidates'):
            with self.subTest(directory=directory):
                corrupt(self.home / DATABASES[0], 'idx_payload')
                run = self.prepare()
                before = inventory(self.home)
                (run / directory / DATABASES[0]).write_bytes(b'damaged')
                with self.assertRaises(self.storage.RecoveryError):
                    self.apply(run)
                self.assertEqual(inventory(self.home), before)

    def test_access_is_rechecked_before_exchange(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        run = self.prepare()
        before = inventory(self.home)
        self.idle.side_effect = self.storage.RecoveryError('Codex läuft noch.')
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(run)
        self.assertEqual(inventory(self.home), before)

    def test_modified_candidate_migrations_are_rejected_even_with_updated_file_hash(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        run = self.prepare()
        candidate = run / 'candidates' / DATABASES[0]
        with sqlite3.connect(candidate) as db:
            db.execute('UPDATE _sqlx_migrations SET checksum=X\'abcd\'')
        report = self.storage.read_json(run / 'report.json')
        report['databases'][DATABASES[0]]['candidate'] = self.storage.file_record(candidate)
        self.storage.write_json(run / 'report.json', report)
        before = inventory(self.home)
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(run)
        self.assertEqual(inventory(self.home), before)

    def test_interrupted_rollback_can_be_repeated_and_blocks_new_prepare(self):
        corrupt(self.home / DATABASES[0], 'idx_payload')
        (self.home / (DATABASES[0] + '-wal')).touch()
        before = inventory(self.home)
        run = self.prepare()
        self.apply(run)
        exchange = self.ops.exchange_file

        def interrupt(*args):
            exchange(*args)
            raise KeyboardInterrupt

        with patch.object(self.ops, 'exchange_file', side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.rollback(run)
        with self.assertRaises(self.storage.RecoveryError):
            self.prepare()
        self.rollback(run)
        self.assertEqual(inventory(self.home), before)

    def test_wrong_home_or_symlink_run_directory_is_rejected(self):
        run = self.prepare()
        with self.assertRaises(self.storage.RecoveryError):
            self.ops.apply(self.root, run, self.tools)
        link = self.root / 'linked-run'
        link.symlink_to(run, target_is_directory=True)
        with self.assertRaises(self.storage.RecoveryError):
            self.apply(link)

    def test_interruptions_after_each_exchange_step_can_be_rolled_back(self):
        for limit in range(1, 5):
            with self.subTest(limit=limit):
                for name in DATABASES:
                    # Recreate an index before corrupting it again after rollback.
                    with sqlite3.connect(self.home / name) as db:
                        db.execute('REINDEX')
                    corrupt(self.home / name, 'idx_payload')
                    (self.home / (name + '-wal')).touch()
                before = inventory(self.home)
                run = self.prepare()
                exchange = self.ops.exchange_file
                completed = []

                def interrupt(*args):
                    exchange(*args)
                    completed.append(1)
                    if len(completed) == limit:
                        raise KeyboardInterrupt

                with patch.object(self.ops, 'exchange_file', side_effect=interrupt):
                    with self.assertRaises(KeyboardInterrupt):
                        self.apply(run)
                with self.assertRaises(self.storage.RecoveryError):
                    self.apply(run)
                self.rollback(run)
                self.assertEqual(inventory(self.home), before)
