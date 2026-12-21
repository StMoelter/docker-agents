"""Manuelle Docker-Prüfung mit lokalen Testversionen und eigenen Image-Namen."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from updates import refresh


def check():
    prefix = "docker-agents-switch-" + uuid4().hex[:12]
    active = prefix + ":local"
    previous = prefix + ":previous"
    original_smoke = refresh.smoke
    original_root = refresh.ROOT

    def smoke(image):
        with patch.object(refresh, "ROOT", original_root):
            original_smoke(image)

    with TemporaryDirectory() as directory, patch.multiple(
        refresh, ROOT=Path(directory), ACTIVE=active, PREVIOUS=previous, smoke=smoke, check_space=lambda image: None
    ):
        root = Path(directory)
        # Nur die Versionsantwort wird simuliert. Alle anderen Aufrufe laufen über die echten CLIs.
        for cli, label, arg in [("codex", "codex-cli ", "CODEX_VERSION"), ("opencode", "opencode v", "OPENCODE_VERSION")]:
            (root / cli).write_text(f"""#!/bin/sh
case " $* " in *' --version '*) echo '{label}'"${arg}"; exit 0;; esac
exec /usr/local/bin/{cli} "$@"
""")
        (root / "Dockerfile").write_text("""FROM docker-agents:local
ARG CODEX_VERSION
ARG OPENCODE_VERSION
ENV CODEX_VERSION=$CODEX_VERSION OPENCODE_VERSION=$OPENCODE_VERSION PATH=/opt/test-cli:$PATH
COPY --chmod=755 codex opencode /opt/test-cli/
""")
        container = None
        try:
            refresh.docker("build", "-q", "--build-arg", "CODEX_VERSION=0.0.1",
                           "--build-arg", "OPENCODE_VERSION=2.0.0", "-t", active, ".")
            container = refresh.docker("run", "-d", "--network", "none", "--entrypoint", "sleep", active, "300")
            wanted = ("0.0.2", "2.0.0")
            assert refresh.update(wanted) == "Aktualisiert"
            assert refresh.versions(active) == wanted
            assert refresh.versions(previous) == ("0.0.1", "2.0.0")
            assert refresh.docker("exec", container, "codex", "--version") == "codex-cli 0.0.1"
            assert refresh.update(wanted) == "Bereits aktuell"
            print("Neuer Start verwendet die neue Testversion, laufender Container und Rückfall-Image die vorherige.")
        finally:
            if container:
                subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)
            for tag in [active, previous]:
                subprocess.run(["docker", "image", "rm", tag], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    check()
