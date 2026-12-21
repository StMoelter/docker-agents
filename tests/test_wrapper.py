import json
import os
import pty
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]

class WrapperTest(unittest.TestCase):
    def test_dcodex_update_starts_registered_job_and_propagates_failure(self):
        with tempfile.TemporaryDirectory(prefix='agent update ü ') as directory:
            root = Path(directory)
            home = root / 'home'
            base = home / '.local/share/docker-agents'
            base.mkdir(parents=True)
            (base / 'compose.yaml').touch()
            capture = root / 'calls'
            scripts = {
                'id': 'printf "501\\n"',
                'uname': 'printf "%s\\n" "$TEST_OS"',
                'docker': 'exit 99',
                'launchctl': 'printf "%s\\n" "$@" > "$CAPTURE"\nexit "$JOB_EXIT"',
            }
            for name, body in scripts.items():
                script = root / name
                script.write_text(f'#!/bin/sh\n{body}\n')
                script.chmod(0o755)
            link = root / 'dcodex'
            link.symlink_to(SOURCE / 'agent-wrapper')
            env = dict(os.environ, HOME=str(home), PATH=f'{root}:{os.environ["PATH"]}', CAPTURE=str(capture))
            for system, job_exit, expected_exit in [('Darwin', 0, 0), ('Darwin', 37, 37), ('Linux', 0, 1)]:
                with self.subTest(system=system, job_exit=job_exit):
                    capture.unlink(missing_ok=True)
                    result = subprocess.run([str(link), '--update'], env=dict(env, TEST_OS=system, JOB_EXIT=str(job_exit)),
                                            text=True, capture_output=True, timeout=3)
                    self.assertEqual(result.returncode, expected_exit, result.stderr)
                    if system == 'Darwin':
                        self.assertEqual(capture.read_text().splitlines(), ['kickstart', 'gui/501/local.docker-agents.update'])
                    else:
                        self.assertFalse(capture.exists())
                        self.assertIn('macOS', result.stderr)
                    if expected_exit == 0:
                        self.assertIn(str(base / 'update-status.txt'), result.stdout)
                    else:
                        self.assertEqual(result.stdout, '')

    def test_entrypoint_adds_auto_only_to_supported_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            fake=root/'opencode'
            fake.write_text("#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n")
            fake.chmod(0o755)
            env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'])
            cases = [
                (['session','list'],False,True),
                (['--log-level','DEBUG','session','list'],False,True),
                (['plugin','example'],False,True),(['plug','example'],False,True),
                (['--log-level','DEBUG','plugin','example'],False,True),
                (['--log-level','DEBUG','plug','example'],False,True),
                (['run','hello'],True,True),(['mini'],False,True),
                (['--session','session','--prompt','text'],True,True),
                ([],True,True),(['--','some-project'],True,True),
                (['api','--help'],False,True),(['reload','--help'],False,True),
                (['machine','--help'],False,True),(['service','status'],False,False),
                (['pair','--help'],False,False),(['update','--help'],False,False),
                (['upgrade','--help'],False,False),(['acp','--help'],False,False),
                (['debug','paths','db'],False,False),(['debug','config'],False,True),
                (['mcp','--help'],False,False),(['mcp','list'],False,True),
                (['--server','http://example.invalid','session','list'],False,False),
                (['run','--server','http://example.invalid','hello'],True,False),
                (['session','list','--server=http://example.invalid'],False,False),
                (['project','--server=http://example.invalid'],True,False),
                (['--','--server=http://example.invalid'],True,True),
                (['--prompt','--server'],True,True),
                (['run','--title','--server','hello'],True,True),
            ]
            for args, auto, standalone in cases:
                result=subprocess.check_output([str(SOURCE/'entrypoint.sh'),'opencode',*args],env=env,text=True)
                actual=json.loads(result)
                self.assertEqual('--auto' in actual,auto)
                self.assertEqual('--standalone' in actual,standalone)
                self.assertEqual([a for a in actual if a not in ['--auto','--standalone']],args)
                if args and args[0] == 'run':
                    self.assertGreater(actual.index('--auto'),actual.index(args[0]))
                if '--' in args:
                    self.assertLess(actual.index('--auto'),actual.index('--'))

    def test_preserves_working_directory_and_arguments(self):
        with tempfile.TemporaryDirectory(prefix='agent test ü ') as directory:
            root = Path(directory)
            home = root / 'home'
            for name in ['.codex', '.agents', '.config/opencode', '.local/share/opencode', '.local/state/opencode', '.local/share/docker-agents']:
                (home / name).mkdir(parents=True, exist_ok=True)
            (home / '.local/share/docker-agents/compose.yaml').touch()
            guard = home / '.local/share/docker-agents/updates/storage.py'
            (home / '.local/share/docker-agents/opencode_state.py').write_text('print("test-volume")')
            guard.parent.mkdir()
            guard.write_text('')
            (home / '.codex/config.toml').touch()
            marketplace = home / '.codex/.tmp/bundled-marketplaces'
            marketplace.mkdir(parents=True)
            private = home / '.local/share/docker-agents/private'
            private.mkdir()
            for name in ['codex.toml', 'opencode.json']:
                (private / name).touch()
            fake = root / 'docker'
            fake.write_text('''#!/usr/bin/env python3
import json,os,sys
if sys.argv[1:3] == ['context','inspect']:
 print('unix:///fake/docker.sock')
elif sys.argv[1] == 'info':
 pass
else:
 with open(os.environ['CAPTURE'],'w') as f:
  json.dump({'color':os.getenv('COLORTERM'),'args':sys.argv[1:],'cwd':os.environ['AGENT_WORKDIR'],'home':os.environ['AGENT_HOST_HOME']},f)
 sys.exit(37)
''')
            fake.chmod(0o755)
            capture = root / 'capture.json'
            env = dict(os.environ, HOME=str(home), PATH=str(root)+':'+os.environ['PATH'], CAPTURE=str(capture), PWD=str(root))
            env.pop('DOCKER_CONTEXT', None)
            env.pop('DOCKER_HOST', None)
            for agent in ['dcodex', 'docode']:
                (root / agent).symlink_to(SOURCE / 'agent-wrapper')
            for command, terminal, expected in [
                ('dcodex', 'herdr', ''),
                ('docode', 'herdr', ''),
                ('docode', 'Apple_Terminal', 'truecolor'),
                ('dcodex', 'Apple_Terminal', 'truecolor'),
            ]:
                colors = dict(env, TERM_PROGRAM=terminal, COLORTERM='truecolor')
                result = subprocess.run([str(root / command)], cwd=root, env=colors)
                self.assertEqual(result.returncode, 37)
                self.assertEqual(json.loads(capture.read_text())['color'], expected)
            cases = [
                ('dcodex', ['resume', '--last', 'a b', '$(false)']),
                ('docode', ['--session', 'ses_123', '--prompt', 'first\nsecond']),
                ('dcodex', ['--', '--update']),
                ('dcodex', ['logout', '--help']),
                ('dcodex', ['mcp', 'logout', '--help']),
                ('dcodex', ['--update', 'extra']),
                ('docode', ['--update']),
            ]
            for agent, args in cases:
                link = root / agent
                result = subprocess.run([str(link),*args], cwd=root, env=env)
                self.assertEqual(result.returncode,37)
                data=json.loads(capture.read_text())
                self.assertEqual(data['cwd'],str(root))
                self.assertEqual(data['args'][-len(args):],args)
                service = 'codex' if agent == 'dcodex' else 'agent'
                self.assertEqual(data['args'][-len(args)-2], service)
                self.assertEqual(f'{marketplace}:/opt/agent-state/codex/.tmp/bundled-marketplaces:ro'
                                 in data['args'], agent == 'dcodex')
                self.assertEqual('test-volume:/opt/agent-state/opencode' in data['args'], agent == 'docode')
                self.assertNotIn('tailscale', ' '.join(data['args']))
                self.assertIn('--no-deps',data['args'])
                self.assertIn('--rm',data['args'])
                self.assertIn('-T',data['args'])
                master,slave=pty.openpty()
                try:
                    interactive=subprocess.run([str(link),'--version'],cwd=root,env=env,stdin=slave,stdout=slave,stderr=slave)
                    self.assertEqual(interactive.returncode,37)
                    self.assertNotIn('-T',json.loads(capture.read_text())['args'])
                finally:
                    os.close(master)
                    os.close(slave)
            credentials = home / '.codex/.credentials.json'
            self.assertEqual(json.loads(credentials.read_text()), {})
            self.assertEqual(credentials.stat().st_mode & 0o777, 0o600)
            for args in (['logout'], ['mcp', 'logout', 'linear']):
                capture.unlink()
                result = subprocess.run([str(root / 'dcodex'), *args], cwd=root, env=env,
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn('Mac', result.stderr)
                self.assertFalse(capture.exists())
                capture.touch()
            credentials.write_text('{"fixture": {}}')
            subprocess.run([str(root / 'dcodex'), '--version'], cwd=root, env=env, check=False)
            self.assertEqual(json.loads(credentials.read_text()), {'fixture': {}})

    def test_rejects_root_before_setup_or_docker_access(self):
        for command in ['dcodex', 'docode', 'entrypoint.sh']:
            with self.subTest(command=command), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / 'id').write_text('#!/bin/sh\nprintf "0\\n"\n')
                (root / 'id').chmod(0o755)
                for name in ['stat', 'mkdir', 'chown', 'setpriv', 'docker']:
                    executable = root / name
                    executable.write_text('#!/bin/sh\nprintf called >> "$CAPTURE"\nexit 97\n')
                    executable.chmod(0o755)
                link = root / command
                link.symlink_to(SOURCE / ('entrypoint.sh' if command == 'entrypoint.sh' else 'agent-wrapper'))
                capture = root / 'calls'
                env = dict(os.environ, HOME=str(root / 'missing-home'), AGENT_UID='0',
                           PATH=str(root)+':'+os.environ['PATH'], CAPTURE=str(capture))
                result = subprocess.run([str(link), 'true'], env=env, text=True,
                                        capture_output=True, timeout=3)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn('root', result.stderr)
                self.assertFalse(capture.exists(), result.stderr)

    def test_docker_endpoint_selection_matches_host_priority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / 'home'
            for name in ['.codex', '.agents', '.config/opencode', '.local/share/opencode',
                         '.local/state/opencode', '.local/share/docker-agents']:
                (home / name).mkdir(parents=True, exist_ok=True)
            (home / '.local/share/docker-agents/compose.yaml').touch()
            guard = home / '.local/share/docker-agents/updates/storage.py'
            guard.parent.mkdir()
            guard.write_text('')
            (home / '.codex/config.toml').touch()
            private = home / '.local/share/docker-agents/private'
            private.mkdir()
            for name in ['codex.toml', 'opencode.json']:
                (private / name).touch()
            fake = root / 'docker'
            fake.write_text('''#!/usr/bin/env python3
import json,os,sys
with open(os.environ['CALLS'], 'a') as calls:
 calls.write(json.dumps(sys.argv[1:])+'\\n')
if sys.argv[1:3] == ['context', 'inspect']:
 if 'missing-context' in sys.argv:
  sys.exit('context not found')
 print('unix:///context/docker.sock')
elif sys.argv[1] == 'info':
 pass
else:
 with open(os.environ['CAPTURE'], 'w') as capture:
  json.dump({'socket': os.environ['AGENT_DOCKER_SOCKET'],
             'host': os.environ.get('DOCKER_HOST'),
             'context': os.environ.get('DOCKER_CONTEXT')}, capture)
 sys.exit(37)
''')
            fake.chmod(0o755)
            capture = root / 'capture.json'
            calls = root / 'calls'
            link = root / 'dcodex'
            link.symlink_to(SOURCE / 'agent-wrapper')
            env = dict(os.environ, HOME=str(home), PATH=str(root)+':'+os.environ['PATH'],
                       CAPTURE=str(capture), CALLS=str(calls), PWD=str(root))
            env.pop('DOCKER_CONTEXT', None)
            env.pop('DOCKER_HOST', None)
            (home / '.codex/config.toml').unlink()
            missing = subprocess.run([str(link), '--version'], env=env, text=True,
                                     capture_output=True, timeout=3)
            self.assertEqual(missing.returncode, 1)
            self.assertIn('Codex-Konfiguration', missing.stderr)
            self.assertFalse(calls.exists())
            (home / '.codex/config.toml').touch()
            cases = [({}, '/context/docker.sock'),
                     ({'DOCKER_CONTEXT': 'desktop-linux'}, '/context/docker.sock'),
                     ({'DOCKER_HOST': 'unix:///host/docker.sock'}, '/host/docker.sock'),
                     ({'DOCKER_HOST': 'unix:///host/docker.sock', 'DOCKER_CONTEXT': 'missing-context'}, '/host/docker.sock'),
                     ({'DOCKER_HOST': 'tcp://127.0.0.1:1', 'DOCKER_CONTEXT': 'desktop-linux'}, None),
                     ({'DOCKER_CONTEXT': 'missing-context'}, None)]
            for variables, socket in cases:
                with self.subTest(variables=variables):
                    capture.unlink(missing_ok=True)
                    calls.unlink(missing_ok=True)
                    result = subprocess.run([str(link), '--version'], env=dict(env, **variables),
                                            text=True, capture_output=True, timeout=3)
                    self.assertEqual(result.returncode, 37 if socket else 1, result.stderr)
                    if socket:
                        data = json.loads(capture.read_text())
                        self.assertEqual(data['socket'], socket)
                        self.assertEqual(data['host'], variables.get('DOCKER_HOST'))
                        self.assertEqual(data['context'], variables.get('DOCKER_CONTEXT'))
                    else:
                        self.assertFalse(capture.exists())
                        if variables.get('DOCKER_HOST', '').startswith('tcp:'):
                            self.assertIn('Unix-Socket', result.stderr)
                            self.assertFalse(calls.exists())

if __name__ == '__main__':
    unittest.main()
