import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class TerminalSettingsTest(unittest.TestCase):
    def test_compose_uses_persistent_codex_home_and_preserves_terminal_settings(self):
        env = dict(os.environ, AGENT_WORKDIR='/tmp/fixture-project',
                   AGENT_HOST_HOME='/tmp/fixture-home', AGENT_UID='501', AGENT_GID='20',
                   AGENT_DOCKER_SOCKET='/tmp/fixture.sock', TERM='xterm-256color',
                   COLORTERM='', TERM_PROGRAM='Apple_Terminal', TERM_PROGRAM_VERSION='455.1')
        result = subprocess.check_output(['docker', 'compose', '--env-file', '/dev/null',
                                          '-f', str(SOURCE / 'compose.yaml'),
                                          'config', '--format', 'json'], env=env, text=True)
        services = json.loads(result)['services']
        self.assertIn('codex', services)
        for service in services.values():
            sources = {mount.get('source') for mount in service['volumes']}
            self.assertNotIn('/tmp/fixture-home/.local/share/opencode', sources)
            self.assertNotIn('/tmp/fixture-home/.local/state/opencode', sources)
            self.assertIn('/tmp/fixture-home/.config/opencode', sources)
            self.assertIn('/tmp/fixture-home/.agents', sources)
        agent = services['codex']
        self.assertEqual(agent['environment']['COLORTERM'], '')
        self.assertEqual(agent['environment']['TERM_PROGRAM'], 'Apple_Terminal')
        self.assertEqual(agent['environment']['TERM_PROGRAM_VERSION'], '455.1')
        self.assertFalse(any(mount['target'] == '/tmp/fixture-home/.codex/config.toml'
                             for mount in agent['volumes']))
        mount = next(mount for mount in agent['volumes']
                     if mount['target'] == '/tmp/fixture-home/.codex')
        self.assertFalse(mount.get('read_only', False))
        self.assertEqual(agent['environment']['CODEX_HOME'], '/opt/agent-state/codex')
        self.assertEqual(agent['environment']['CODEX_SQLITE_HOME'], '/opt/agent-state/codex/sqlite')
        mount = next(mount for mount in agent['volumes'] if mount['target'] == '/opt/agent-state/codex')
        self.assertEqual((mount['type'], mount['source']), ('volume', 'codex-home'))
        self.assertTrue(mount['volume']['nocopy'])
        credentials = next(mount for mount in agent['volumes']
                           if mount['target'] == '/opt/agent-state/codex/.credentials.json')
        self.assertEqual(credentials['source'], '/tmp/fixture-home/.codex/.credentials.json')
        self.assertFalse(credentials.get('read_only', False))
        self.assertFalse(any(mount.get('source') == 'codex-home' for mount in services['agent']['volumes']))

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
            shared = root / 'shared'
            shared.mkdir()
            for name in ('config.toml', 'auth.json', 'state_5.sqlite', 'session_index.jsonl'):
                (shared / name).write_text('test fixture')
            (shared / 'sessions').mkdir()
            local = root / 'local'
            local.mkdir()
            env.update(CODEX_HOME=str(local), AGENT_CODEX_SHARED_HOME=str(shared),
                       CODEX_SQLITE_HOME=str(local / 'sqlite'))
            for _ in range(2):
                result = subprocess.run([str(SOURCE / 'entrypoint.sh'), 'codex', '--', 'a b'],
                                        env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, 37, result.stderr)
                args = json.loads(result.stdout)
                for override in (f'sqlite_home="{local}/sqlite"', f'log_dir="{local}/log"',
                                 'memories.generate_memories=false'):
                    self.assertIn(override, args[:-2])
                self.assertEqual(args[-2:], ['--', 'a b'])
                for name in ('config.toml', 'auth.json', 'auth.lock', 'auth.json.lock', 'memories', 'skills'):
                    self.assertEqual((local / name).readlink(), shared / name)
                self.assertFalse((shared / 'memories').exists())
                self.assertEqual((local / 'memories_v2').readlink(), shared / 'memories_v2')
                for name in ('state_5.sqlite', 'session_index.jsonl', 'sessions'):
                    self.assertFalse((local / name).exists())
            (local / 'skills').unlink()
            (local / 'skills').mkdir()
            (local / 'skills/sentinel').touch()
            result = subprocess.run([str(SOURCE / 'entrypoint.sh'), 'codex'], env=env,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertTrue((local / 'skills/sentinel').is_file())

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
