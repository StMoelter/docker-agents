# Architektur und Datenablagen

## Aufruf und Prozessmodell

`dcodex` und `docode` sind Symlinks auf den installierten `agent-wrapper`. Der Wrapper bestimmt den Agenten anhand des Befehlsnamens, übernimmt Arbeitsverzeichnis und Operator-Identität und startet über die installierte `compose.yaml` einen temporären Container des Images `docker-agents:local`. Interaktive Aufrufe erhalten ein Terminal; umgeleitete Aufrufe verwenden kein TTY. Abschließendes `exec` erhält Signalweitergabe und Exitcodes.

Der Container-Einstieg richtet erforderliche Benutzer-, Gruppen- und Volume-Rechte ein und wechselt zur Operator-UID/-GID. Codex startet ohne gemeinsamen Hintergrundprozess und mit normalem Terminalverlauf. OpenCode 2 erhält `--auto` für die Hauptoberfläche und `run`, jedoch nicht für `mini` oder Verwaltungsbefehle. Unterstützte lokale Aufrufe verwenden `--standalone`; bei einem ausdrücklich angegebenen `--server` wird kein privater Server erzwungen. Beide Agenten verwenden die im Image fest installierten MCP-Programme.

Ein macOS-Benutzerauftrag vergleicht die stabilen npm-Releases mit den Versionen im aktiven Image. Die installierte Kopie dient als Build-Kontext. Erst nach einem CLI-Test ohne Netzwerk und mit temporärem HOME verschiebt der Auftrag den aktiven Image-Namen. Docker hält bereits gestartete Container an ihre jeweilige Image-ID gebunden.

Der installierte Wrapper startet mit `dcodex --update` denselben Benutzerauftrag per `launchctl kickstart`. Der Befehl kehrt nach dem Anstoßen zurück und gibt den Pfad zur Statusdatei aus. Ein fehlgeschlagener Start gibt den Exitcode von `launchctl` weiter.

## Maßgebliche Ablagen

| Ablage | Inhalt und Verantwortung |
| --- | --- |
| `~/workspace/docker-agents` | Maßgebliche Quellen, Tests, Arbeitsregeln und Dokumentation; lokales Git-Repository. |
| `~/.local/share/docker-agents` | Durch `install.sh` erzeugte Programmkopie einschließlich README und Dokumentation. |
| `~/.local/share/docker-agents/private` | Private Konfigurationskopien mit Modus `0600` in einem Verzeichnis mit Modus `0700`; nicht im Repository oder Image. |
| `~/.local/share/docker-agents/private/ssh` | Gemeinsames SSH-Schlüsselpaar und `known_hosts` für beide Agenten. Compose bindet dieses Verzeichnis als `~/.ssh` im Container ein. Das Verzeichnis hat Modus `0700`, der private Schlüssel Modus `0600`. |
| `~/.codex`, `~/.agents` | Native Codex-Daten und gemeinsame Dateien, unter demselben absoluten Pfad eingebunden. |
| `docker-agents_codex-home` | Docker-`CODEX_HOME` unter `/opt/agent-state/codex` mit eigenen SQLite-Datenbanken, Sitzungsdateien, Archiven, Indizes und Protokollen. |
| `~/.config/opencode`, `~/.agents` | Gemeinsame OpenCode-Skills und Konfiguration. |
| `docker-agents_opencode-<Hash>` | Eigenes Daten- und Zustandsverzeichnis je physischem Startverzeichnis. Der Name verwendet die ersten 24 Hexzeichen des SHA-256-Werts des absoluten Pfads. |
| Benannte Docker-Volumes | Linux-Caches, OpenCode-Abhängigkeiten und separate Docker-Anmeldung. |
| Container-`tmpfs` | Codex-Verzeichnisse `tmp`, `.tmp` und `ipc`; pro Container flüchtig. |

## Konfigurationsverträge

`dcodex` verwendet den Compose-Dienst `codex`. Dessen lokales `CODEX_HOME` verlinkt ausgewählte gemeinsame Dateien und Verzeichnisse einschließlich der nativen `config.toml`. Ein vorhandener nativer Katalog für die mitgelieferten OpenAI-Plugins wird schreibgeschützt am entsprechenden Docker-Pfad eingebunden. Der Dateimount für `.credentials.json` erlaubt die Aktualisierung des dateibasierten MCP-OAuth-Speichers. `sqlite_home`, `log_dir`, die Linux-spezifischen MCP-Einstellungen und `memories.generate_memories=false` werden beim Start als `-c`-Optionen ergänzt. Die automatische Pflege der gemeinsamen Memory-Dateien verbleibt beim Mac. Der Dienst `agent` startet OpenCode.

Bei `docode --remote` startet der Wrapper über den regulären Container-Einstieg eine Bash unter der Operator-UID. `opencode pair --remote` startet den Hintergrunddienst. Nach erfolgreicher Freigabe und Enter ersetzt `opencode --auto` die Shell und verwendet den Dienst ohne `--standalone`. Das temporäre `XDG_CONFIG_HOME` verlinkt die sichtbaren Einträge der gemeinsamen OpenCode-Konfiguration außer `service.json`. So bleibt die Dienstkonfiguration im Container. Das Projektvolume bleibt dasselbe.

Nur `docode --tailscale` ergänzt `compose.tailscale.yaml`. Der Wrapper übergibt die 24 Hexzeichen aus dem OpenCode-Volumenamen an `tailscale_sidecar.py`. Der feste Containername `docode-tailscale-<Hash>` reserviert das Projekt. Das Gerät heißt zunächst `docode-<erste acht Hexzeichen>`. Das separate Volume `docker-agents_tailscale-<Hash>` enthält den privaten Tailscale-Zustand und bleibt beim Entfernen des Containers erhalten.

Der Sidecar startet `tailscaled` im Userspace ohne zusätzliche Kernel-Rechte, Host-Ports, Docker-Socket oder Projektmounts. Der Agent teilt dessen Netzwerk-Namespace. Nach `tailscale up` prüft der Helfer MagicDNS und Zertifikatsdomäne und richtet Serve für `http://127.0.0.1:4096` ein. Die HTTPS-Adresse für `opencode pair --url` stammt aus `Self.DNSName`. Die Dienstkonfiguration bleibt wie bei `--remote` temporär. Es gibt keinen Wechsel zu OpenTunnel oder Funnel.

Beide Container verwenden den Docker-Logtreiber `none`. Die Bereinigung sucht nach einer zufälligen Kennzeichnung pro Aufruf. Bei SIGKILL oder ausgefallenem Docker können Container zurückbleiben. Vor einer manuellen Bereinigung prüfen, ob der betreffende Aufruf noch läuft.

Der Wrapper setzt für `docode` das Datenverzeichnis auf `/opt/agent-state/opencode` und das Zustandsverzeichnis auf dessen Unterverzeichnis `state`. Die bisherigen OpenCode-Datenpfade im Home sind in beiden Compose-Diensten temporäre Dateisysteme. Ein vorhandenes `model.json` wird separat im neuen Zustandsverzeichnis eingebunden. Die native Datenbank wird über die regulären Datenpfade nicht mehr in den Container eingebunden.

`opencode_state.py` liest in einer schreibgeschützten SQLite-Transaktion die Anmeldungen und die Katalogeinträge aus `kv`. Ein kurzlebiger Container ohne Netzwerk erhält die Auswahl und die Konfiguration über die Standardeingabe. `opencode_state.cjs` initialisiert eine fehlende Datenbank mit der installierten CLI. Es aktualisiert die Einträge in einer Transaktion und behält neuere lokale Werte. Die zuvor übernommenen Anmelde-IDs stehen in `docker-agents:shared-credentials`. Fehlt eine dieser IDs beim nächsten Import, wird sie im jeweiligen Volume entfernt. Andere lokale Anmeldungen bleiben erhalten. Ruhende Volumes werden erst beim nächsten Start aktualisiert.

Die schreibgeschützte Konfigurationskopie kombiniert beim Start die native JSONC-Datei mit den installierten MCP-Einstellungen. Die Details und Plattformgrenzen stehen in [MCP-Konfiguration](mcp.md).

## Änderungen und Sicherheitsgrenzen

Änderungen werden im Quellprojekt geprüft und erst durch einen ausdrücklichen Installationsschritt übernommen. Ein Imagebau allein ersetzt die installierten Startskripte nicht. Neue Container verwenden den dann installierten Stand; laufende Container behalten ihre bisherigen Mounts, Umgebungswerte und ihr Image.

Der vollständige Docker-Socket-Zugriff und die bewusst weitreichenden Agentenrechte erlauben Zugriff über die unmittelbar eingebundenen Verzeichnisse hinaus. Die getrennten Standardpfade verhindern gemeinsame Datenbankzugriffe im regulären Startablauf. Diese Umgebung ist keine belastbare Sicherheitsgrenze gegenüber dem Mac. Datenbankreparaturen erfolgen separat.

Datierte Nachweise und die noch offene Wiederherstellung des persönlichen Codex-Datenbestands stehen in [Prüfnachweise](verification.md).

Das [Wiederherstellungswerkzeug](recovery.md) unter `tools/` läuft ausschließlich separat auf dem Mac aus dem Quellprojekt. Es wird nicht installiert oder in das Image übernommen. Rohsicherungen und Arbeitskopien liegen privat außerhalb des Repositorys; nur ein ausdrücklicher `apply`-Aufruf ersetzt geprüfte Datenbankdateien. Das dauerhaft gespeicherte Ablaufprotokoll ermöglicht eine Rücknahme unterbrochener Austauschschritte, solange keine unbekannten Änderungen hinzugekommen sind.

## Speicherüberwachung

Docker-Volumes und Images teilen die Kapazität der Docker-Desktop-VM. Die Startprüfung verwendet bei dieser lokalen Installation das Root-Dateisystem eines Prüfcontainers, die laufende Prüfung den tatsächlichen Volume-Pfad. Der Mac-Wert bezieht sich auf das Installationsdateisystem. Zwischen Messungen können andere Prozesse die Reserve verbrauchen.

Der Benutzerauftrag liest das ruhende Volume zweimal über einen schreibgeschützten Mount ohne Netzwerk. Er erfasst `sqlite` einschließlich Begleitdateien sowie vorhandene Sitzungen, Archive, Sitzungsindex und Verlauf. Gemeinsame Anmeldedateien, Konfiguration und das Protokollverzeichnis gehören nicht zur Auswahl. Die Archive enthalten private Gesprächsdaten. Nur bei gleichen SHA-256-Werten beider Tar-Datenströme und ohne festgestellte andere Container vor, zwischen und nach den Leseläufen wird das Tagesarchiv mit Modus 0600 veröffentlicht. Die Prüfung ist keine exklusive Sperre und erkennt keine bereits fehlenden Gesprächsdaten. Ein Archiv auf demselben Mac schützt nicht vor einem Ausfall des Mac-Speichers.
