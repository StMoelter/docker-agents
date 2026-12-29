"""Check the installed command with a TTY, without Docker or external connections."""
import os
from pathlib import Path
import pty
import signal
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCKER = """#!/bin/bash
set -eu
case "$*" in
  build*) ;;
  compose*'--name docode-standalone-ts-'*) echo mock-id ;;
  'exec mock-id sh '*|'exec mock-id tailscale '*" up "*|'exec mock-id tailscale '*" serve "*) ;;
  'exec mock-id tailscale '*' status --json') echo '{}' ;;
  'run --rm -i '*) cat >/dev/null; echo example.invalid ;;
  compose*'agent mobile')
    test -t 0 && test -t 1 || exit 4
    test "$DOCODE_URL" = https://example.invalid
    kill -TERM "$PPID"
    ;;
  'ps -aq --filter label=docode.invocation='*) echo mock-id ;;
  'rm -f mock-id') touch "$HOME/cleaned" ;;
  *) exit 5 ;;
esac
"""


class MobileTest(unittest.TestCase):
    def test_signal_cleans_owned_container(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            for name in ('install.sh', 'agent-wrapper', 'compose.yaml', 'compose.tailscale.yaml'):
                (home / name).write_bytes((ROOT / name).read_bytes())
            (home / '.env').touch()
            (home / 'docker').write_text(DOCKER)
            (home / 'docker').chmod(0o700)
            env = dict(os.environ, HOME=directory, PATH=directory + ':' + os.environ['PATH'],
                       DOCKER_HOST='unix:///tmp/fake.sock')
            subprocess.run(['bash', 'install.sh'], cwd=home, env=env, check=True, stdout=subprocess.DEVNULL)
            master, slave = pty.openpty()
            try:
                result = subprocess.run([home / '.local/bin/docode', '--tailscale'], cwd=ROOT, env=env,
                                        stdin=slave, stdout=slave, timeout=10)
                self.assertEqual(result.returncode, 128 + signal.SIGTERM)
                self.assertTrue((home / 'cleaned').exists())
            finally:
                os.close(master)
                os.close(slave)


if __name__ == '__main__':
    unittest.main()
