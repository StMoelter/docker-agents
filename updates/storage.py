"""Speicher vor dem Start prüfen und belegte Docker-Volumes überwachen."""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
GIB = 1024 ** 3
VOLUME = "docker-agents_codex-home"
IMAGE = "docker-agents:local"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=20,
                                   stderr=subprocess.DEVNULL).strip()


def users():
    return docker("ps", "-aq", "--filter", "volume=" + VOLUME).split()


def available(container=None):
    if container:
        output = docker("exec", container, "df", "-Pk", "/opt/agent-state/codex")
    else:
        output = docker("run", "--rm", "--pull=never", "--network", "none",
                        "--entrypoint", "df", IMAGE, "-Pk", "/")
    return int(output.splitlines()[-1].split()[3]) * 1024


def check(mac, engine, extra=0):
    warnings = []
    for name, free, warn, stop in (("Docker", engine, 10, 3), ("Mac", mac, 20, 5)):
        if free < warn * GIB + extra:
            message = f"{name}-Speicher knapp ({free / GIB:.2f} GiB frei)"
            if free < stop * GIB or extra:
                raise ValueError(message + " – bitte Speicher freigeben.")
            warnings.append(message)
    return ", ".join(warnings)


def notify(message):
    subprocess.run(["/usr/bin/osascript", "-e",
                    'on run argv\n display notification (item 1 of argv) with title "dcodex"\nend run',
                    message], check=True, timeout=15)


def monitor():
    containers = users()
    if not containers:
        from session_backup import daily
        daily()
        return
    running = docker("ps", "-q", "--filter", "volume=" + VOLUME).split()
    if not running:
        return
    try:
        message = check(shutil.disk_usage(ROOT).free, available(running[0]))
    except ValueError as exc:
        message = str(exc)
    if message:
        notify(message)


def main():
    try:
        if sys.argv[1:] == ["monitor"]:
            monitor()
        else:
            message = check(shutil.disk_usage(ROOT).free, available())
            if message:
                print("dcodex:", message, file=sys.stderr)
    except ValueError as exc:
        sys.exit(f"dcodex: {exc}")
    except (OSError, subprocess.SubprocessError, IndexError):
        sys.exit("dcodex: Speicherprüfung oder Sicherung fehlgeschlagen. Docker und freien Platz prüfen.")


if __name__ == "__main__":
    main()
