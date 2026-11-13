import json
import os
import pty
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]

class WrapperTest(unittest.TestCase):
    def test_entrypoint_adds_auto_only_to_supported_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            fake=root/'opencode'
            fake.write_text("#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n")
            fake.chmod(0o755)
            env=dict(os.environ,PATH=str(root)+':'+os.environ['PATH'])
            for args, auto in [(['session','list'],False),(['--log-level','DEBUG','session','list'],False),(['plugin','example'],False),(['plug','example'],False),(['--log-level','DEBUG','plugin','example'],False),(['--log-level','DEBUG','plug','example'],False),(['run','hello'],True),(['--session','session','--prompt','text'],True),([],True),(['--','some-project'],True)]:
                result=subprocess.check_output([str(SOURCE/'entrypoint.sh'),'opencode',*args],env=env,text=True)
                actual=json.loads(result)
                self.assertEqual('--auto' in actual,auto)
                self.assertEqual([a for a in actual if a!='--auto'],args)
                if '--' in args:
                    self.assertLess(actual.index('--auto'),actual.index('--'))

    def test_preserves_working_directory_and_arguments(self):
        with tempfile.TemporaryDirectory(prefix='agent test ü ') as directory:
            root = Path(directory)
            home = root / 'home'
            for name in ['.codex', '.agents', '.config/opencode', '.local/share/opencode', '.local/state/opencode', '.local/share/docker-agents']:
                (home / name).mkdir(parents=True, exist_ok=True)
            (home / '.local/share/docker-agents/compose.yaml').touch()
            (home / '.codex/config.toml').touch()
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
  json.dump({'args':sys.argv[1:],'cwd':os.environ['AGENT_WORKDIR'],'home':os.environ['AGENT_HOST_HOME']},f)
 sys.exit(37)
''')
            fake.chmod(0o755)
            capture = root / 'capture.json'
            env = dict(os.environ, HOME=str(home), PATH=str(root)+':'+os.environ['PATH'], CAPTURE=str(capture), PWD=str(root))
            env.pop('DOCKER_CONTEXT', None)
            env.pop('DOCKER_HOST', None)
            for agent, args in [('dcodex',['resume','--last','a b','$(false)']), ('docode',['--session','ses_123','--prompt','first\nsecond'])]:
                link = root / agent
                link.symlink_to(SOURCE / 'agent-wrapper')
                result = subprocess.run([str(link),*args], cwd=root, env=env)
                self.assertEqual(result.returncode,37)
                data=json.loads(capture.read_text())
                self.assertEqual(data['cwd'],str(root))
                self.assertEqual(data['args'][-len(args):],args)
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
