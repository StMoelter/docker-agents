"""Exercise the installed wrapper against an offline mobile service."""
import fcntl
import hashlib
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import tempfile
import termios
import time
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]


class AttachTest(unittest.TestCase):
    def test_existing_service(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            project = home / 'project a'
            project.mkdir()
            key = hashlib.sha256(os.fsencode(project)).hexdigest()[:24]
            base = home / '.local/share/docode-standalone'
            base.mkdir(parents=True)
            (home / '.env').touch()
            (home / 'socket').touch()
            (base / 'env-path').write_text(str(home / '.env') + '\n')
            env = dict(os.environ, HOME=str(home), TERM='xterm-256color',
                       DOCKER_CONFIG=os.environ.get('DOCKER_CONFIG', str(Path.home() / '.docker')))
            command = [ROOT / 'agent-wrapper', '--attach']
            master, slave = pty.openpty()
            self.addCleanup(os.close, master)
            self.addCleanup(os.close, slave)
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 120, 0, 0))
            options = dict(stdin=slave, stdout=slave, stderr=subprocess.PIPE, cwd=project, env=env)

            def reject(args, reason):
                result = subprocess.run(command + args, timeout=10, **options)
                self.assertEqual(result.returncode, 1)
                self.assertIn(reason, result.stderr.decode())

            reject([], 'Kein mobiler Server')
            reject(['--continue', '--session', 'abc'], 'Aufruf')
            run = ['docker', 'run', '--network', 'none', '--init', '--log-driver', 'none', '-d',
                   '--label', 'com.docker.compose.project=docode-standalone-' + key,
                   '--label', 'com.docker.compose.service=agent', '--label', 'docode.invocation=' + uuid.uuid4().hex,
                   '--tmpfs', '/opt/docode', '-e', 'HOME=/opt/docode', '-e', f'AGENT_UID={os.getuid()}', '-e', f'AGENT_GID={os.getgid()}',
                   '-e', 'DOCODE_URL=https://example.invalid', '-v', f'{home}/socket:/var/run/docker.sock',
                   '-v', f'{home}/.env:/run/mcp.env:ro', '-w', str(project),
                   'docker-agents-opencode:standalone', 'mobile']
            server = subprocess.check_output(run, text=True).strip()
            self.addCleanup(subprocess.run, ['docker', 'rm', '-f', server], stdout=subprocess.DEVNULL)
            check = ['docker', 'exec', server, 'curl', '-s', '-o', '/dev/null', 'http://127.0.0.1:4096']
            for _ in range(30):
                if not subprocess.run(check, stderr=subprocess.DEVNULL).returncode:
                    break
                time.sleep(1)
            subprocess.run(check, check=True)
            status = ['docker', 'exec', server, 'sh', '-ec', 'cksum /tmp/tmp.*/state/opencode/service.json']
            before = subprocess.check_output(status)
            with subprocess.Popen(command + ['--continue'], **options) as client:
                try:
                    output = bytearray()
                    end = time.monotonic() + 15
                    while time.monotonic() < end and client.poll() is None:
                        if select.select([master], [], [], 0.3)[0]:
                            output.extend(os.read(master, 8192))
                            if b'\x1b[?1049h' in output:
                                break
                    self.assertTrue(b'\x1b[?1049h' in output, 'Terminal UI did not open')
                    # Drain terminal redraws so the client can also process input.
                    for step in range(60):
                        if client.poll() is not None:
                            break
                        if step in (10, 14, 30, 34):
                            os.write(master, b'\x03')
                        if select.select([master], [], [], 0.15)[0]:
                            os.read(master, 65536)
                        time.sleep(0.05)
                    client.wait(timeout=3)
                finally:
                    if client.poll() is None:
                        client.terminate()
            subprocess.run(check, check=True)
            self.assertEqual(before, subprocess.check_output(status))
            second = subprocess.check_output(run, text=True).strip()
            self.addCleanup(subprocess.run, ['docker', 'rm', '-f', second], stdout=subprocess.DEVNULL)
            reject(['--session', 'abc'], 'Mehrere mobile Server')


if __name__ == '__main__':
    unittest.main()
