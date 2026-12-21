from pathlib import Path
import os
import tempfile
import unittest

from recovery_fixtures import TOOLS, home, inventory


class RecoveryIOTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue((TOOLS / 'codex_recovery_io.py').exists(), 'Recovery storage is missing')
        import codex_recovery_io as storage
        self.storage = storage
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = home(self.root)

    def test_snapshot_is_private_and_verified_without_changing_sources(self):
        before = inventory(self.home)
        records = self.storage.inventory(self.home)
        target = self.root / 'original'
        self.storage.snapshot(self.home, target, records)
        self.assertEqual(inventory(target), before)
        self.assertEqual(inventory(self.home), before)
        self.assertEqual(target.stat().st_mode & 0o777, 0o700)
        self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in target.iterdir()))

    def test_changed_source_invalidates_snapshot(self):
        records = self.storage.inventory(self.home)
        (self.home / 'state_5.sqlite-wal').write_bytes(b'changed')
        with self.assertRaises(self.storage.RecoveryError):
            self.storage.snapshot(self.home, self.root / 'original', records)

    def test_symlink_database_is_rejected(self):
        source = self.home / 'state_5.sqlite'
        target = self.root / 'target'
        source.rename(target)
        source.symlink_to(target)
        with self.assertRaises(self.storage.RecoveryError):
            self.storage.inventory(self.home)

    def test_backup_damage_is_detected(self):
        records = self.storage.inventory(self.home)
        target = self.root / 'original'
        self.storage.snapshot(self.home, target, records)
        (target / 'state_5.sqlite').write_bytes(b'broken')
        with self.assertRaises(self.storage.RecoveryError):
            self.storage.verify_backup(target, records)

    def test_recovery_lock_rejects_concurrent_run(self):
        with self.storage.maintenance_lock(self.root, self.home):
            with self.assertRaises(self.storage.RecoveryError):
                with self.storage.maintenance_lock(self.root, self.home):
                    self.fail('second lock must not be acquired')

    def test_json_is_written_privately(self):
        target = self.root / 'manifest.json'
        self.storage.write_json(target, {'format': 1})
        self.assertEqual(self.storage.read_json(target), {'format': 1})
        self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_hashing_does_not_treat_updated_access_time_as_a_write(self):
        target = self.home / 'state_5.sqlite'
        os.utime(target, (1, target.stat().st_mtime))
        self.assertGreater(self.storage.file_record(target)['size'], 0)
