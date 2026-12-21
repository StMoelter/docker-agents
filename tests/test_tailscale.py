import os
import pty
import shutil
import subprocess
import time
import unittest

import test_remote


class TailscaleTest(unittest.TestCase):
    def setUp(self):
        test_remote.RemoteTest.setUp(self)
        base = self.root / '.local/share/docker-agents'
        shutil.copy(self.link.resolve().parent / 'tailscale_sidecar.py', base)
        (base / 'opencode_state.py').write_text(
            'import os\nprint("docker-agents_opencode-" + os.environ["PROJECT"])')
        self.env.update(PROJECT='a' * 24, REMOTE='false', PAIR_EXIT='0')
        self.trace = self.root / 'trace'
        (self.root / 'docker').write_text(r'''#!/bin/bash
set -eu
[ "$1" != info ] || exit 0
echo "$*" >> "$HOME/trace"
slot="$HOME/$PROJECT"
case "$1" in
  compose)
    [[ "$*" == *compose.tailscale.yaml* ]]
    test "$DOCODE_PROJECT" = "$PROJECT"
    while [ "$1" != --label ]; do shift; done
    owner="$2"
    shift 2
    if [ "$1" = tailscale ]; then
      test "$DOCODE_SIDECAR" = "docode-tailscale-$PROJECT"
      mkdir "$slot" || exit 1
      echo "$owner" > "$slot/owner"
      echo sidecar
      exit
    fi
    test "$DOCODE_SIDECAR" = sidecar
    while [ "$1" != agent ]; do shift; done
    shift
    exec "$@" ;;
  exec)
    test "$2" = sidecar
    case "$3" in
      sh) exit 0 ;;
      tailscale) test "$4" = --socket=/tmp/tailscaled.sock ;;
      *) exit 99 ;;
    esac
    case "$5" in
      up)
        test "$7" = "--hostname=docode-${PROJECT:0:8}"
        echo simulated-login >&2
        test "${FAIL:-}" != up ;;
      status)
        echo '{"BackendState":"Running","Self":{"DNSName":"actual-2.test.ts.net."},"CurrentTailnet":{"MagicDNSEnabled":'"${DNS:-true}"'},"CertDomains":'"${CERT:-[\"actual-2.test.ts.net\"]}"'}' ;;
      serve)
        test "$6 $7 $8" = "--bg --yes http://127.0.0.1:4096"
        test "${FAIL:-}" != serve ;;
      *) exit 99 ;;
    esac ;;
  ps)
    if [[ "$*" == *name=* ]] || [ "$(cat "$slot/owner")" = "${4#label=}" ]; then echo sidecar; fi ;;
  rm)
    test "$*" = "rm -f sidecar"
    rm "$slot/owner"
    rmdir "$slot" ;;
  *) exit 99 ;;
esac
''')
        script = self.root / 'opencode'
        script.write_text(script.read_text().replace('service) cat "$config/service.json"', '''service)
    test "$2" = set
    test ! -e "$config/service.json"'''))

    def start(self, *args, enter=True, **env):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        if enter:
            os.write(master, b'\n')
        child = subprocess.Popen([self.link, '--tailscale', *args], env=dict(self.env, **env),
                                 stdin=slave, stdout=slave, stderr=subprocess.PIPE, text=True)
        self.addCleanup(child.stderr.close)
        self.addCleanup(lambda: child.poll() is None and child.kill())
        return child

    def check_run(self, status, *args, **env):
        child = self.start(*args, **env)
        error = child.communicate(timeout=10)[1]
        self.assertEqual(child.returncode, status, error)
        self.assertNotIn('simulated-login', error)
        self.assertEqual(self.original.read_text(), 'host')
        return error

    def test_pairing_and_reuse(self):
        for args in [[], ['--continue'], ['--session', 'a $(false)']]:
            self.check_run(37, *args)
            self.assertEqual(self.calls.read_text(), 'service|set|hostname|127.0.0.1|service|set|port|4096|'
                             'pair|--url|https://actual-2.test.ts.net|--auto|' + ''.join(a + '|' for a in args))
            self.calls.unlink()
            self.assertFalse((self.root / self.env['PROJECT']).exists())
        trace = self.trace.read_text()
        self.assertLess(trace.index(' up '), trace.index(' status '))
        self.assertLess(trace.index(' serve '), trace.index(' -e DOCODE_URL'))
        self.assertNotIn('funnel', trace)
        self.assertNotIn('volume rm', trace)

    def test_failures(self):
        for env in [dict(DNS='false'), dict(CERT='[]'), dict(FAIL='serve'), dict(FAIL='up')]:
            self.assertIn('MagicDNS', self.check_run(1, **env))
            self.assertFalse(self.calls.exists())
            self.assertFalse((self.root / self.env['PROJECT']).exists())
        self.check_run(42, PAIR_EXIT='42')
        self.assertNotIn('--auto', self.calls.read_text())
        self.assertFalse((self.root / self.env['PROJECT']).exists())

    def test_parallel_and_signal(self):
        child = self.start(enter=False)
        for _ in range(200):
            if self.calls.exists() and 'pair|' in self.calls.read_text():
                break
            time.sleep(.025)
        else:
            self.fail('pair not reached')
        self.assertIn('bereits', self.check_run(1))
        self.check_run(37, PROJECT='b' * 24)
        self.assertTrue((self.root / self.env['PROJECT']).exists())
        child.terminate()
        child.communicate(timeout=10)
        self.assertEqual(child.returncode, 143)
        self.assertFalse((self.root / self.env['PROJECT']).exists())

    def test_terminal_and_options(self):
        for args in [[], ['--remote'], ['--session', '']]:
            self.assertEqual(subprocess.run([self.link, '--tailscale', *args], env=self.env,
                                            capture_output=True).returncode, 1)
        self.assertFalse(self.trace.exists())
