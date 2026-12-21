"""Stabile CLI-Versionen für den nächsten Containerstart bereitstellen."""
import fcntl
import json
from pathlib import Path
import re
import subprocess
import sys
import shutil

if __package__:
    from .storage import check
else:
    from storage import check
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
ACTIVE = "docker-agents:local"
PREVIOUS = "docker-agents:previous"
OWNER = "de.docker-agents.automatic-update=true"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, cwd=ROOT).strip()


def latest(package):
    raw = subprocess.check_output([
        "/usr/bin/curl", "--fail", "--silent", "--show-error", "--max-time", "30",
        f"https://registry.npmjs.org/{package}/latest",
    ])
    data = json.loads(raw)
    version = data["version"]
    if data["name"] != package or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Ungültige stabile Paketversion")
    return version


def versions(image):
    result = docker("run", "--rm", "--network", "none", "--user", "1000:1000",
                    "-e", "HOME=/tmp/agent", "--entrypoint", "sh", image,
                    "-ec", "codex --version && opencode --version")
    match = re.fullmatch(r"codex-cli (\d+\.\d+\.\d+)\nopencode v(\d+\.\d+\.\d+)", result)
    if not match:
        raise ValueError("Versionsausgaben der Agenten prüfen")
    return match.groups()


def smoke(image):
    subprocess.run(["bash", str(ROOT / "tests/test_agent_cli.sh"), image], check=True,
                   stdout=subprocess.DEVNULL)


def check_space(image):
    # Der Neubau installiert beide Pakete zusätzlich zum weiterhin aktiven Image.
    probe = """set -e
df -Pk / | awk 'END {print $4}'
du -sk /usr/local/lib/node_modules/@openai/codex /usr/local/lib/node_modules/@opencode/cli |
    awk '{total += $1} END {print total}'
"""
    result = docker("run", "--rm", "--network", "none", "--entrypoint", "sh", image, "-ec", probe)
    available, installed = map(int, result.split())
    check(shutil.disk_usage(ROOT).free, available * 1024, installed * 1024)


def update(wanted):
    old = docker("image", "inspect", "--format", "{{.Id}}", ACTIVE)
    if versions(old) == wanted:
        return "Bereits aktuell"
    check_space(old)
    candidate = docker("build", "--quiet", "--label", OWNER,
                       "--build-arg", f"CODEX_VERSION={wanted[0]}",
                       "--build-arg", f"OPENCODE_VERSION={wanted[1]}", ".")
    if versions(candidate) != wanted:
        raise ValueError("Gebautes Image enthält abweichende Versionen")
    smoke(candidate)
    if docker("image", "inspect", "--format", "{{.Id}}", ACTIVE) != old:
        raise ValueError("Aktives Image wurde während der Prüfung gewechselt")
    docker("tag", old, PREVIOUS)
    docker("tag", candidate, ACTIVE)
    return "Aktualisiert"


def cleanup():
    unused = docker("image", "ls", "--all", "--quiet", "--no-trunc", "--filter", "dangling=true",
                    "--filter", f"label={OWNER}")
    for image in set(unused.splitlines()):
        if not docker("ps", "-aq", "--filter", f"ancestor={image}"):
            docker("image", "rm", image)


def main():
    with (ROOT / ".update.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        success = False
        try:
            wanted = (latest("@openai/codex"), latest("@opencode/cli"))
            message = f"{update(wanted)} – Codex {wanted[0]}, OpenCode {wanted[1]}"
            success = True
        except subprocess.CalledProcessError as exc:
            message = f"Fehler bei {exc.cmd[0]} {exc.cmd[1]} (Exitcode {exc.returncode})"
        except (OSError, ValueError, KeyError) as exc:
            message = f"Aktualisierung fehlgeschlagen – {exc}"
        try:
            cleanup()
        except (OSError, subprocess.CalledProcessError):
            message += " (Bereinigung ausstehend)"
            success = False
        status = ROOT / "update-status.txt"
        temporary = status.with_suffix(".tmp")
        temporary.write_text(f"{datetime.now().astimezone().isoformat(timespec='seconds')} {message}\n")
        temporary.replace(status)
        return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
