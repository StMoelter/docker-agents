import os
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import pty
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from recovery_fixtures import TOOLS, corrupt, home, inventory


class RecoveryCLITest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home = home(self.root)
        self.host = self.root / 'host'
        self.host.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.script = TOOLS / 'recover_codex_db.py'
        self.env = dict(os.environ, HOME=str(self.host), PATH=str(self.bin))
        self.write_tool('ps', "printf '123 /usr/bin/python3\\n'\n")
        self.write_tool('lsof', 'exit 1\n')
        self.write_tool('docker', '''if [ "$1" = --host ]; then shift 2; fi
case "$1" in
context) printf 'unix:///tmp/test.sock\\n';;
ps) exit 0;;
*) exit 9;;
esac
''')

    def write_tool(self, name, body):
        target = self.bin / name
        target.write_text('#!/bin/sh\n' + body)
        target.chmod(0o755)

    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, '-B', str(self.script), '--codex-home',
                               str(self.home), *args], env=self.env, stdin=stdin,
                              capture_output=True, text=True)

    def test_help_describes_three_separate_commands(self):
        result = self.cli('--help')
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ('prepare', 'apply', 'rollback'):
            self.assertIn(command, result.stdout)

    def test_help_and_argument_errors_are_german(self):
        result = self.cli('--help')
        for text in ('Aufruf:', 'Optionen:', 'Diese Hilfe anzeigen'):
            self.assertIn(text, result.stdout)
        result = self.cli('apply')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Fehler:', result.stderr)

    def test_cli_prepare_apply_and_rollback_with_isolated_home(self):
        corrupt(self.home / 'state_5.sqlite', 'idx_payload')
        before = inventory(self.home)
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(inventory(self.home), before)
        run = next((self.host / '.local/share/docker-agents-backups').glob('codex-db-*'))
        result = self.cli('apply', '--run-dir', str(run))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(inventory(self.home), before)
        result = self.cli('rollback', '--run-dir', str(run))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(inventory(self.home), before)

    def test_prepare_accepts_terminal_stdin(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        result = self.cli('prepare', stdin=slave)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_blocked_prepare_returns_two_and_never_displays_messages(self):
        corrupt(self.home / 'thread_history_1.sqlite', 'threads')
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn('gesperrt', result.stdout)
        self.assertNotIn('private-test-message', result.stdout + result.stderr)

    def test_running_codex_is_rejected_before_creating_a_backup(self):
        self.write_tool('ps', "printf '123 /usr/local/bin/codex\\n'\n")
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Codex läuft noch', result.stderr)
        self.assertFalse(list(self.host.rglob('manifest.json')))

    def test_missing_tool_is_reported_without_raw_error_output(self):
        (self.bin / 'lsof').unlink()
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Werkzeug fehlt', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_unreachable_docker_fails_closed(self):
        self.write_tool('docker', 'echo private-tool-error >&2\nexit 1\n')
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('private-tool-error', result.stderr)
        self.assertFalse(list(self.host.rglob('manifest.json')))

    def test_invalid_manifest_does_not_print_traceback_or_contents(self):
        result = self.cli('prepare')
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next((self.host / '.local/share/docker-agents-backups').glob('codex-db-*'))
        (run / 'manifest.json').write_text('{private-test-message')
        result = self.cli('apply', '--run-dir', str(run))
        self.assertEqual(result.returncode, 1)
        self.assertNotIn('private-test-message', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_root_is_rejected(self):
        self.assertTrue(self.script.exists(), 'CLI is missing')
        import recover_codex_db as cli
        with patch.object(cli.os, 'getuid', return_value=0), redirect_stderr(StringIO()):
            self.assertEqual(cli.main(['prepare']), 1)
