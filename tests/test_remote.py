import os
from pathlib import Path
import pty
import subprocess
import tempfile
import unittest


class RemoteTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        base = root / '.local/share/docker-agents'
        config = root / '.config/opencode'
        for path in [base / 'private', config, root / '.agents', root / '.codex']:
            path.mkdir(parents=True)
        (base / 'private/opencode.json').touch()
        (base / 'compose.yaml').touch()
        (base / 'opencode_state.py').write_text('print("project-volume")')
        self.original = config / 'service.json'
        self.original.write_text('host')
        (config / 'opencode.jsonc').write_text('fixture')
        self.link = root / 'docode'
        self.link.symlink_to(Path(__file__).resolve().parents[1] / 'agent-wrapper')
        self.calls = root / 'calls'
        self.env = dict(os.environ, HOME=str(root), PATH=f'{root}:{os.environ["PATH"]}',
                        TMPDIR=str(root), DOCKER_HOST='unix:///fake.sock',
                        XDG_CONFIG_HOME=str(config.parent), CALLS=str(self.calls))
        scripts = {
            'docker': '''
[ "$1" != info ] || exit 0
[[ "$*" != *compose.tailscale.yaml* ]]
[[ " $* " == *" project-volume:/opt/agent-state/opencode "* ]]
while [ "$1" != agent ]; do shift; done
shift
exec "$@"
''',
            'opencode': '''
printf "%s|" "$@" >> "$CALLS"
config="$XDG_CONFIG_HOME/opencode"
case "$1" in
  pair)
    test ! -e "$config/service.json"
    test "$(cat "$config/opencode.jsonc")" = fixture
    echo "$REMOTE" > "$config/service.json"
    exit "$PAIR_EXIT" ;;
  service) cat "$config/service.json" ;;
  --auto) test -f "$config/service.json"; exit 37 ;;
  *) exit 99 ;;
esac
'''}
        for name, body in scripts.items():
            script = root / name
            script.write_text('#!/bin/bash\nset -eu\n' + body)
            script.chmod(0o755)

    def test_remote_lifecycle(self):
        for args, remote, pair_exit, status, expected in [
            ([], 'true', 0, 37, 'service|get|remote|--auto|'),
            (['--continue'], 'true', 0, 37, 'service|get|remote|--auto|--continue|'),
            (['-s', 'a $(false)'], 'true', 0, 37, 'service|get|remote|--auto|-s|a $(false)|'),
            ([], 'false', 0, 1, 'service|get|remote|'),
            ([], 'false', 42, 42, ''),
        ]:
            with self.subTest(args=args, remote=remote, pair_exit=pair_exit):
                self.calls.unlink(missing_ok=True)
                master, slave = pty.openpty()
                try:
                    os.write(master, b'\n')
                    result = subprocess.run([self.link, '--remote', *args], stdin=slave, stdout=slave,
                                            env=dict(self.env, REMOTE=remote, PAIR_EXIT=str(pair_exit)), timeout=5)
                finally:
                    os.close(master)
                    os.close(slave)
                self.assertEqual(result.returncode, status)
                self.assertEqual(self.calls.read_text(), 'pair|--remote|' + expected)
                self.assertEqual(self.original.read_text(), 'host')

    def test_requires_terminal_and_rejects_conflicting_options(self):
        for args, message in [([], 'Terminal'), (['--server', 'example'], 'Aufruf'), (['--help'], 'Aufruf')]:
            result = subprocess.run([self.link, '--remote', *args], capture_output=True,
                                    text=True, env=self.env, timeout=5)
            self.assertEqual(result.returncode, 1)
            self.assertIn(message, result.stderr)
            self.assertFalse(self.calls.exists())
