"""Den Benutzerauftrag für die installierte Kopie einrichten."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess

target = Path(__file__).resolve().parents[1]
domain = f"gui/{os.getuid()}"
docker = Path(shutil.which("docker") or "/usr/local/bin/docker")
endpoint = os.environ.get("DOCKER_HOST") or subprocess.check_output(
    [str(docker), "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], text=True).strip()
if not endpoint.startswith("unix://"):
    raise SystemExit("Der Updateauftrag benötigt einen lokalen Docker-Socket.")

def register(label, seconds, *args):
    plist = Path.home() / "Library/LaunchAgents" / (label + ".plist")
    job = plistlib.dumps({
        "Label": label, "RunAtLoad": True, "StartInterval": seconds,
        "ProgramArguments": ["/usr/bin/python3", "-B", *args],
        "WorkingDirectory": str(target),
        "EnvironmentVariables": {"PATH": f"{docker.parent}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                                 "DOCKER_HOST": endpoint},
    })
    plist.parent.mkdir(parents=True, exist_ok=True)
    loaded = subprocess.run(["launchctl", "print", f"{domain}/{label}"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    if not plist.exists() or plist.read_bytes() != job:
        if loaded:
            subprocess.run(["launchctl", "bootout", f"{domain}/{label}"], check=True)
            loaded = False
        temporary = plist.with_suffix(".tmp")
        temporary.write_bytes(job)
        temporary.replace(plist)
    if not loaded:
        subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)


register("local.docker-agents.update", 21600, str(target / "updates/refresh.py"))
register("local.docker-agents.storage", 300, str(target / "updates/storage.py"), "monitor")
