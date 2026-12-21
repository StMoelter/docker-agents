from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from updates import storage, session_backup as backup
from updates.storage import GIB


class StorageTest(TestCase):
    def test_thresholds(self):
        for mac, engine, expected in [(20, 10, ""), (19, 10, "Mac"), (20, 9, "Docker"),
                                      (5, 10, "Mac"), (20, 3, "Docker")]:
            result = storage.check(mac * GIB, engine * GIB)
            self.assertEqual(result.split("-")[0], expected)
        for mac, engine in [(5, 2), (4, 10), (20, 0)]:
            with self.assertRaises(ValueError):
                storage.check(mac * GIB, engine * GIB)

    def test_update_reserves_both_filesystems(self):
        self.assertEqual(storage.check(21 * GIB, 11 * GIB, GIB), "")
        for mac, engine in [(20, 11), (21, 10)]:
            with self.assertRaises(ValueError):
                storage.check(mac * GIB, engine * GIB, GIB)

    def test_parallel_sessions_warn_once(self):
        with mock.patch.object(storage, "docker", side_effect=["a b", "a b", "dev 5 5 0 100% /"]), \
             mock.patch.object(storage, "notify") as notify:
            storage.monitor()
            notify.assert_called_once()
            self.assertIn("Docker", notify.call_args.args[0])

    def test_unavailable_probe_blocks_start(self):
        with mock.patch.object(storage, "docker", return_value=""), \
             mock.patch.object(storage.sys, "argv", ["storage.py"]):
            with self.assertRaises(SystemExit):
                storage.main()


class BackupTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name) / "sessions"
        for patch in (mock.patch.object(backup, "DEST", self.dest),
                      mock.patch.object(backup, "docker", return_value=backup.VOLUME),
                      mock.patch.object(backup.shutil, "disk_usage", return_value=mock.Mock(free=30*GIB))):
            patch.start()
            self.addCleanup(patch.stop)

    def test_changed_or_busy_volume_never_publishes(self):
        for users in [(["a"],), ([], ["a"]), ([], []), ([], [], ["a"])]:
            with mock.patch.object(backup, "users", side_effect=users), \
                 mock.patch.object(backup, "snapshot", side_effect=[1, 2 if len(users)==2 else 1]):
                if users[0]:
                    backup.daily()
                else:
                    with self.assertRaises(ValueError):
                        backup.daily()
                self.assertEqual(list(self.dest.glob("*.tar")), [])

    def test_private_daily_rotation(self):
        self.dest.mkdir()
        for day in range(1, 4):
            (self.dest / f"dcodex-2000-01-0{day}.tar").touch()
        with mock.patch.object(backup, "users", return_value=[]), \
             mock.patch.object(backup, "snapshot", side_effect=lambda path: path.write_bytes(b"test")) as copy:
            backup.daily()
            backup.daily()
            self.assertEqual(copy.call_count, 2)
        archives = sorted(self.dest.glob("*.tar"))
        self.assertEqual(len(archives), 3)
        self.assertEqual(archives[-1].stat().st_mode & 0o777, 0o600)
