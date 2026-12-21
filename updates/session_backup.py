"""Private Tageskopie der ruhenden Docker-Sitzungen auf dem Mac."""
from datetime import date
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

if __package__:
    from .storage import GIB, IMAGE, VOLUME, docker, users
else:
    from storage import GIB, IMAGE, VOLUME, docker, users

DEST = Path.home() / ".local/share/docker-agents-backups/sessions"
ARCHIVE = """
set -eu
cd /data
test -d sqlite && test -f sqlite/state_5.sqlite || exit 1
set -- sqlite
for path in sessions archived_sessions session_index.jsonl history.jsonl; do
    if test -e "$path"; then set -- "$@" "$path"; fi
done
tar -cf - "$@"
"""


def snapshot(path):
    digest = hashlib.sha256()
    command = ["docker", "run", "--rm", "--pull=never", "--network", "none",
               "--mount", f"type=volume,source={VOLUME},target=/data,readonly",
               "--entrypoint", "sh", IMAGE, "-ec", ARCHIVE]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            with proc.stdout, path.open("wb") as stream:
                for block in iter(lambda: proc.stdout.read(1024 * 1024), b""):
                    if shutil.disk_usage(DEST).free < 20 * GIB + len(block):
                        raise ValueError("Zu wenig Speicher für die Sitzungssicherung.")
                    digest.update(block)
                    stream.write(block)
        except BaseException:
            proc.kill()
            raise
        if proc.wait():
            raise ValueError("Sitzungssicherung fehlgeschlagen.")
    return digest.digest()


def daily():
    target = DEST / f"dcodex-{date.today()}.tar"
    if target.exists() or shutil.disk_usage(Path.home()).free < 20 * GIB:
        return
    if VOLUME not in docker("volume", "ls", "-q").split() or users():
        return
    DEST.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST) as work:
        archive = Path(work) / "sessions.tar"
        first = snapshot(archive)
        if users() or first != snapshot(Path(work) / "verify.tar") or users():
            raise ValueError("Sitzungsdaten haben sich während der Sicherung geändert.")
        archive.chmod(0o600)
        archive.replace(target)
    for old in sorted(DEST.glob("dcodex-????-??-??.tar"))[:-3]:
        old.unlink()
