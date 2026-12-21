from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from recovery_fixtures import TOOLS, home


class WorkflowCase(unittest.TestCase):
    def setUp(self):
        self.assertTrue((TOOLS / 'codex_recovery_operations.py').exists(), 'Recovery workflow is missing')
        import codex_recovery_operations as operations
        import codex_recovery_io as storage
        self.ops, self.storage = operations, storage
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home = home(self.root)
        self.backups = self.root / 'backups'
        self.tools = {'sqlite3': '/usr/bin/sqlite3', 'sqlite_version': 'test'}
        self.guard = patch.object(operations, 'assert_idle')
        self.idle = self.guard.start()
        self.addCleanup(self.guard.stop)

    def prepare(self):
        return self.ops.prepare(self.home, self.backups, self.tools)

    def apply(self, run):
        return self.ops.apply(self.home, run, self.tools)

    def rollback(self, run):
        return self.ops.rollback(self.home, run, self.tools)
