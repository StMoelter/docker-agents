# Architektur und Datenablagen

## Aufruf und Prozessmodell

`dcodex` und `docode` sind Symlinks auf den installierten `agent-wrapper`. Der Wrapper bestimmt den Agenten anhand des Befehlsnamens, übernimmt Arbeitsverzeichnis und Operator-Identität und startet über die installierte `compose.yaml` einen temporären Container des Images `docker-agents:local`. Interaktive Aufrufe erhalten ein Terminal; umgeleitete Aufrufe verwenden kein TTY. Abschließendes `exec` erhält Signalweitergabe und Exitcodes.

Der Container-Einstieg richtet erforderliche Benutzer-, Gruppen- und Volume-Rechte ein und wechselt zur Operator-UID/-GID. Codex startet ohne gemeinsamen Hintergrundprozess und mit normalem Terminalverlauf. OpenCode erhält `--auto` ausschließlich für die dafür unterstützten Aufrufe. Beide Agenten verwenden die im Image fest installierten MCP-Programme.

## Maßgebliche Ablagen

| Ablage | Inhalt und Verantwortung |
| --- | --- |
| `~/workspace/docker-agents` | Maßgebliche Quellen, Tests, Arbeitsregeln und Dokumentation; lokales Git-Repository. |
| `~/.local/share/docker-agents` | Durch `install.sh` erzeugte Programmkopie einschließlich README und Dokumentation. |
| `~/.local/share/docker-agents/private` | Private Konfigurationskopien mit Modus `0600` in einem Verzeichnis mit Modus `0700`; nicht im Repository oder Image. |
| `~/.codex`, `~/.agents` | Vorhandene Codex-Daten und gemeinsame Skills, unter demselben absoluten Pfad eingebunden. |
| OpenCode-Verzeichnisse im Operator-Home | Vorhandene Anmeldung, Konfiguration, Sitzungen und Zustand. |
| Benannte Docker-Volumes | Linux-Caches, OpenCode-Abhängigkeiten und separate Docker-Anmeldung. |
| Container-`tmpfs` | Codex-Verzeichnisse `tmp`, `.tmp` und `ipc`; pro Container flüchtig. |

## Konfigurationsverträge

Codex liest und schreibt die native `~/.codex/config.toml` über den Verzeichnis-Mount. Linux-spezifische MCP-Befehle, dateibasierte Anmeldung und deaktivierte macOS-Werkzeuge werden beim Start als `-c`-Optionen ergänzt. Persönliche Einstellungen werden dadurch nicht als Installationskopie eingefroren. Die Konfigurationsgeneratoren verwenden die vorhandene TOML- und JSONC-Bibliothek.

OpenCode verwendet die vom Installer erzeugte private Konfigurationskopie als schreibgeschützten Einzeldatei-Mount. Der Installer liest die nativen Quellen und erzeugt die privaten Kopien ohne Netzwerk. Die Details und Plattformgrenzen stehen in [MCP-Konfiguration](mcp.md).

## Änderungen und Sicherheitsgrenzen

Änderungen werden im Quellprojekt geprüft und erst durch einen ausdrücklichen Installationsschritt übernommen. Ein Imagebau allein ersetzt die installierten Startskripte nicht. Neue Container verwenden den dann installierten Stand; laufende Container behalten ihre bisherigen Mounts, Umgebungswerte und ihr Image.

Der vollständige Docker-Socket-Zugriff und die bewusst weitreichenden Agentenrechte erlauben Zugriff über die unmittelbar eingebundenen Verzeichnisse hinaus. Diese Umgebung ist keine belastbare Sicherheitsgrenze gegenüber dem Mac. Gleichzeitige native und containerisierte Datenbankschreibzugriffe sind nicht als zuverlässig abgenommen. Datenbankänderungen sind von Konfigurations- und Dokumentationsänderungen getrennt zu behandeln.

Datierte Nachweise und die noch offene Wiederherstellung des persönlichen Codex-Datenbestands stehen in [Prüfnachweise](verification.md).
