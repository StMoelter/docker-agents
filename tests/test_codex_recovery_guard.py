from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from recovery_fixtures import TOOLS, home


class RecoveryGuardTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue((TOOLS / 'codex_recovery_guard.py').exists(), 'Access guard is missing')
        import codex_recovery_guard as guard
        from codex_recovery_io import RecoveryError
        self.guard = guard
        self.error = RecoveryError
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = home(Path(self.temp.name))
        self.tools = {name: '/test/' + name for name in ('ps', 'lsof', 'docker', 'sqlite3')}
        self.processes = '123 /usr/bin/python3\n'
        self.open_files = ''
        self.containers = ''
        self.mounts = '[]\n'

    def run_command(self, args):
        name = Path(args[0]).name
        if name == 'docker' and args[1] == '--host':
            args = [args[0]] + args[3:]
        text, status = '', 0
        if name == 'ps':
            text = self.processes
        elif name == 'lsof':
            text, status = self.open_files, 0 if self.open_files else 1
        elif args[1:3] == ['context', 'inspect']:
            text = 'unix:///tmp/fixture.sock\n'
        elif args[1:3] == ['ps', '-q']:
            text = self.containers
        elif args[1] == 'inspect':
            text = self.mounts
        return subprocess.CompletedProcess(args, status, text, '')

    def check(self):
        with patch.object(self.guard, 'run', side_effect=self.run_command), patch.dict('os.environ', {}, clear=True):
            self.guard.assert_idle(self.home, self.tools)

    def test_stopped_agents_and_empty_local_docker_are_allowed(self):
        self.check()

    def test_native_codex_process_blocks_access_even_without_open_files(self):
        self.processes += '456 /Applications/Codex.app/Contents/MacOS/Codex\n'
        with self.assertRaises(self.error):
            self.check()

    def test_any_open_database_descriptor_blocks_access(self):
        self.open_files = 'p999\nf4\nn' + str(self.home / 'state_5.sqlite') + '\n'
        with self.assertRaises(self.error):
            self.check()

    def test_container_mount_of_parent_directory_blocks_access(self):
        import json
        self.containers = 'abc123\n'
        self.mounts = json.dumps([{'Type': 'bind', 'Source': str(self.home.parent), 'RW': True}])
        with self.assertRaises(self.error):
            self.check()

    def test_unrelated_container_is_allowed(self):
        self.containers = 'abc123\n'
        self.mounts = '[{"Type":"bind","Source":"/unrelated","RW":true}]\n'
        self.check()

    def test_failed_or_incomplete_inspection_is_rejected(self):
        for status, error in ((1, 'private-tool-error'), (0, 'incomplete output')):
            with self.subTest(status=status), patch.object(self.guard, 'run', return_value=
                    subprocess.CompletedProcess([], status, '', error)):
                with self.assertRaises(self.error) as raised:
                    self.guard.assert_idle(self.home, self.tools)
                self.assertNotIn(error, str(raised.exception))

    def test_remote_docker_endpoint_is_rejected(self):
        with patch.object(self.guard, 'run', side_effect=self.run_command), patch.dict(
                'os.environ', {'DOCKER_HOST': 'ssh://remote'}, clear=True):
            with self.assertRaises(self.error):
                self.guard.assert_idle(self.home, self.tools)

    def test_missing_tool_is_rejected(self):
        with patch.object(self.guard.shutil, 'which', return_value=None):
            with self.assertRaises(self.error):
                self.guard.discover_tools()

    def test_explicit_docker_endpoint_clears_inherited_context_variables(self):
        tool = self.home.parent / 'docker-check'
        tool.write_text('#!/bin/sh\n[ -z "${DOCKER_CONTEXT-}" ] && [ -z "${DOCKER_HOST-}" ]\n')
        tool.chmod(0o755)
        with patch.dict('os.environ', {'DOCKER_CONTEXT': 'unrelated', 'DOCKER_HOST': 'ssh://other'}):
            result = self.guard.run([str(tool), '--host', 'unix:///tmp/test.sock', 'ps', '-q'])
        self.assertEqual(result.returncode, 0)
