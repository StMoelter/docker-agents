import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class TerminalSettingsTest(unittest.TestCase):
    def test_compose_preserves_terminal_and_mounts_only_codex_directory(self):
        env = dict(os.environ, AGENT_WORKDIR='/tmp/fixture-project',
                   AGENT_HOST_HOME='/tmp/fixture-home', AGENT_UID='501', AGENT_GID='20',
                   AGENT_DOCKER_SOCKET='/tmp/fixture.sock', TERM='xterm-256color',
                   COLORTERM='', TERM_PROGRAM='Apple_Terminal', TERM_PROGRAM_VERSION='455.1')
        result = subprocess.check_output(['docker', 'compose', '--env-file', '/dev/null',
                                          '-f', str(SOURCE / 'compose.yaml'),
                                          'config', '--format', 'json'], env=env, text=True)
        agent = json.loads(result)['services']['agent']
        self.assertEqual(agent['environment']['COLORTERM'], '')
        self.assertEqual(agent['environment']['TERM_PROGRAM'], 'Apple_Terminal')
        self.assertEqual(agent['environment']['TERM_PROGRAM_VERSION'], '455.1')
        self.assertFalse(any(mount['target'] == '/tmp/fixture-home/.codex/config.toml'
                             for mount in agent['volumes']))
        mount = next(mount for mount in agent['volumes']
                     if mount['target'] == '/tmp/fixture-home/.codex')
        self.assertFalse(mount.get('read_only', False))

    def test_codex_entrypoint_preserves_arguments_exitcode_and_inline_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'node').write_text('#!/bin/sh\nprintf "%s\\0" "-c" "mcp_servers.node_repl.enabled=false"\n')
            (root / 'node').chmod(0o755)
            (root / 'codex').write_text('#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\nsys.exit(37)\n')
            (root / 'codex').chmod(0o755)
            env = dict(os.environ, PATH=str(root) + ':' + os.environ['PATH'], CODEX_HOME=str(root))
            result = subprocess.run([str(SOURCE / 'entrypoint.sh'), 'codex', 'resume',
                                     '--last', 'a b'], env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 37, result.stderr)
            args = json.loads(result.stdout)
            self.assertIn('--no-alt-screen', args)
            self.assertIn('mcp_servers.node_repl.enabled=false', args)
            self.assertEqual(args[-3:], ['resume', '--last', 'a b'])

    def test_failed_configuration_stops_before_starting_codex(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'node').write_text('#!/bin/sh\nexit 29\n')
            (root / 'node').chmod(0o755)
            (root / 'codex').write_text('#!/bin/sh\necho unexpected-start\n')
            (root / 'codex').chmod(0o755)
            env = dict(os.environ, PATH=str(root) + ':' + os.environ['PATH'], CODEX_HOME=str(root))
            result = subprocess.run([str(SOURCE / 'entrypoint.sh'), 'codex'], env=env,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 29)
            self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
