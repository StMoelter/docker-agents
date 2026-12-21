"""Verwalte genau den Sidecar dieses interaktiven OpenCode-Aufrufs."""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import uuid


BASE = Path(__file__).parent
COMPOSE = ['docker', 'compose', '--env-file', '/dev/null', '-f', str(BASE / 'compose.yaml'),
           '-f', str(BASE / 'compose.tailscale.yaml'), '-p', 'docker-agents', 'run', '--rm', '--no-deps']
SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)
HINT = 'In der Tailscale-Admin-Konsole unter DNS MagicDNS und HTTPS-Zertifikate aktivieren und erneut starten.'


def interrupt(number, frame):
    raise SystemExit(128 + number)


def run(command, *, terminal=False, timeout=None):
    # Keine Ausgabe von Anmelde- oder Kopplungsdaten auf umgeleitetem stderr.
    with subprocess.Popen(command, stdout=None if terminal else subprocess.PIPE,
                          stderr=subprocess.STDOUT if terminal else subprocess.DEVNULL, text=True) as child:
        try:
            output, _ = child.communicate(timeout=timeout)
        except BaseException:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
            raise
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, command)
        return output


def connect(container, project):
    execute = ['docker', 'exec', container]
    run(execute + ['sh', '-ec', 'until test -S /tmp/tailscaled.sock; do sleep 1; done'], timeout=20)
    cli = execute + ['tailscale', '--socket=/tmp/tailscaled.sock']
    print('Falls erforderlich, den folgenden Tailscale-Link im Browser öffnen.', flush=True)
    run(cli + ['up', '--accept-dns=false', '--hostname=docode-' + project[:8]], terminal=True)
    status = json.loads(run(cli + ['status', '--json'], timeout=15))
    domain = status['Self']['DNSName'].rstrip('.')
    if (status['BackendState'] != 'Running' or not status['CurrentTailnet']['MagicDNSEnabled']
            or not re.fullmatch(r'[a-zA-Z0-9.-]+', domain) or domain not in (status.get('CertDomains') or [])):
        sys.exit(HINT)
    try:
        run(cli + ['serve', '--bg', '--yes', 'http://127.0.0.1:4096'], timeout=30)
    except subprocess.SubprocessError:
        sys.exit('Tailscale Serve konnte nicht starten. ' + HINT)
    return 'https://' + domain


def main(project, *arguments):
    if not sys.stdin.isatty() or not sys.stdout.isatty() or not re.fullmatch('[a-f0-9]{24}', project):
        sys.exit('Interaktives Terminal und gültiger Projektschlüssel erforderlich.')
    name = 'docode-tailscale-' + project
    os.environ.update(DOCODE_PROJECT=project, DOCODE_SIDECAR=name)
    invocation = uuid.uuid4().hex
    owner = 'docode.invocation=' + invocation
    for number in SIGNALS:
        signal.signal(number, interrupt)
    try:
        try:
            container = run(COMPOSE + ['-d', '--name', name, '--label', owner, 'tailscale']).strip()
        except subprocess.CalledProcessError:
            if run(['docker', 'ps', '-aq', '--filter', 'name=^/' + name + '$']).strip():
                sys.exit('Für dieses Projekt existiert bereits ein Tailscale-Container.')
            sys.exit('Tailscale-Container konnte nicht starten. Docker und Image-Verfügbarkeit prüfen.')
        os.environ['DOCODE_SIDECAR'] = container
        os.environ['DOCODE_URL'] = connect(container, project)
        try:
            run(COMPOSE + ['--name', 'docode-' + invocation, '--label', owner,
                           '-e', 'DOCODE_URL', *arguments], terminal=True)
        except subprocess.CalledProcessError as error:
            sys.exit(error.returncode if error.returncode > 0 else 128 - error.returncode)
    finally:
        for number in SIGNALS:
            signal.signal(number, signal.SIG_IGN)
        try:
            owned = run(['docker', 'ps', '-aq', '--filter', 'label=' + owner], timeout=15).split()
            if owned:
                run(['docker', 'rm', '-f', *owned], timeout=20)
        except (OSError, subprocess.SubprocessError):
            print('Bereinigung fehlgeschlagen. Eigene Container in Docker prüfen.', file=sys.stderr)


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        sys.exit('Tailscale-Start fehlgeschlagen. Anmeldung und Docker prüfen. ' + HINT)
