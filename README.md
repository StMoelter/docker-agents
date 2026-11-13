# Codex und OpenCode mit Docker

`dcodex` und `docode` starten je einen temporären Container aus demselben Image. Sitzungen und Konfigurationen bleiben dauerhaft in den vorhandenen Agentenverzeichnissen auf dem Mac gespeichert. Ein laufendes Docker Desktop ist Voraussetzung. Diese Umgebung ist unabhängig von Entwicklungsprojekten.

## Quellprojekt und Dokumentation

`~/workspace/docker-agents` ist das maßgebliche lokale Git-Repository. Änderungen erfolgen hier; anschließend übernimmt `./install.sh` den geprüften Stand nach `~/.local/share/docker-agents`. Ein Remote ist nicht eingerichtet. Die Kopien im Installationsverzeichnis dienen der Bedienung und werden dort nicht unabhängig gepflegt.

- Die Arbeitsregeln in `AGENTS.md` gelten für Änderungen im Quellprojekt; die Datei wird nicht installiert.
- [Architektur und Datenablagen](docs/architecture.md) beschreiben Prozessmodell, Konfiguration und Grenzen.
- [MCP-Konfiguration](docs/mcp.md) beschreibt Installation und Anmeldung der MCP-Server.
- [Prüfnachweise](docs/verification.md) unterscheiden erfolgreiche Tests, historische Ergebnisse und offene Abnahmen.

## Installation und Start

Die installierten Dateien liegen unter `~/.local/share/docker-agents`. Die beiden Befehle unter `/usr/local/bin` verweisen auf `agent-wrapper`; eine Änderung der Shell-Konfiguration ist nicht erforderlich. Bei einer erneuten Installation aus einem separaten Verzeichnis `./install.sh` ausführen. Der Installer überschreibt keine fremden Befehle. Schreibrechte für `/usr/local/bin` sind erforderlich.

```sh
cd ~/workspace/docker-agents
docker build -t docker-agents:local .
./install.sh
cd /pfad/zum/projekt
dcodex
docode
```

```sh
dcodex resume --last
dcodex resume SESSION_ID
docode --continue
docode --session SESSION_ID
```

Argumente werden unverändert weitergereicht. Codex startet ohne Sandbox und Freigabeabfragen sowie ohne gemeinsam genutzten Hintergrundprozess. `--no-alt-screen` erhält den normalen Terminalverlauf; Text lässt sich im Mac-Terminal mit der Maus markieren und mit ⌘C kopieren. `TERM`, `COLORTERM`, `TERM_PROGRAM` und `TERM_PROGRAM_VERSION` entsprechen dem aufrufenden Terminal; Truecolor wird nicht erzwungen. OpenCode verwendet `--auto`: ausdrückliche Verbote bleiben wirksam. Projektanweisungen gelten weiterhin. Verwaltungsbefehle wie `dcodex login status`, `docode session list`, `docode plugin` und dessen Alias `docode plug` sind ebenfalls möglich; OpenCode-Verwaltungsbefehle erhalten kein `--auto`.

Die Befehle als normaler Operator ohne `sudo` starten. UID 0 wird vom Wrapper und vom Einstiegsskript mit einer Fehlermeldung abgewiesen.

Beide Agenten verwenden die fest installierten MCP-Server Chrome DevTools, Stitch, Context7 und GitLab sowie den entfernten Linear-Server. [MCP-Installation, Konfiguration und dauerhafte Anmeldung](docs/mcp.md) beschreibt den gemeinsamen Bestand und die einmalige OAuth-Freigabe.

Der Wrapper übernimmt den aktuellen absoluten Shell-Pfad als Mount-Ziel und Arbeitsverzeichnis, einschließlich Verzeichnissen mit Leerzeichen. Zusätzliche Pfade aus CLI-Argumenten werden nicht automatisch eingebunden. Für eine andere Projektwurzel oder ein Resume dort zuerst in dieses Verzeichnis wechseln. Symlink-Ziele außerhalb der eingebundenen Verzeichnisse sind im Container nicht automatisch verfügbar. Interaktive Aufrufe erhalten ein Terminal; umgeleitete Aufrufe verwenden kein TTY. Ctrl-C beendet den Aufruf; Docker entfernt den Container nach seinem Ende.

## Gemeinsame Daten

`HOME` entspricht dem Mac-Pfad. Folgende Verzeichnisse sind unter demselben absoluten Pfad schreibbar eingebunden:

- `~/.codex`: Anmeldung, Konfiguration, Sessions, Memories, Skills, Plugins und Datenbanken.
- `~/.agents`: gemeinsame Skills.
- `~/.config/opencode`: globale OpenCode-Konfiguration.
- `~/.local/share/opencode`: Anmeldung, MCP-Anmeldung, Sitzungen, Snapshots und Datenbank.
- `~/.local/state/opencode`: Verlauf und weiterer dauerhafter Zustand.

Native und containerisierte Agenten nutzen dieselben Sitzungs- und Anmeldedateien. Codex liest und schreibt unmittelbar `~/.codex/config.toml`. Änderungen über `/theme` und andere gespeicherte Einstellungen gelten auch nativ und nach einem Containerneustart. Linux-spezifische MCP-Befehle, deaktivierte macOS-Werkzeuge und dateibasierte Anmeldung werden ausschließlich beim Start als `-c`-Optionen übergeben; sie werden nicht in die gemeinsame Datei geschrieben. OpenCode verwendet weiterhin eine private, vom Installer erzeugte schreibgeschützte Konfigurationskopie. Normale Sitzungs- und Tokenänderungen wirken auch auf native Aufrufe, soweit diese denselben dateibasierten Speicher verwenden. Dieselbe Sitzung nicht gleichzeitig nativ und im Container bearbeiten. Gleichzeitige Datenbankschreibzugriffe zwischen macOS und Linux sind nicht als zuverlässig abgenommen. Vor Sicherungen und Versionswechseln alle beteiligten Agenten beenden.

Linux-Caches für OpenCode und npm sowie OpenCode-`node_modules` liegen in eigenen benannten Docker-Volumes. Codex-`tmp`, `.tmp` und `ipc` liegen pro Container in temporären Dateisystemen. Mac-Binärdateien und Prozess-Sockets werden dadurch nicht wiederverwendet. Die Host-Caches werden nicht gelöscht. Der Agent läuft mit der UID und GID des aufrufenden Operators; nur der Einstieg zur Einrichtung neuer Volumes und Socket-Gruppen läuft als root. Dabei werden fehlende Unix-Benutzer- und Gruppeneinträge angelegt. Eine bereits belegte UID wird wiederverwendet; ihr Benutzerverzeichnis und ihre primäre Gruppe entsprechen `HOME` und der Operator-GID. Diese Einträge gelten nur im jeweiligen Container und ermöglichen unter anderem die Benutzerauflösung durch OpenSSH. Vorhandene Hostdaten werden nicht rekursiv umgeschrieben.

## Werkzeuge und Plattformgrenzen

Das Image enthält Node.js 22, die fest installierten lokalen MCP-Server, Chromium, beide Agenten, Bash, Git, OpenSSH-Client, CA-Zertifikate, curl, ripgrep, Docker CLI, Buildx und Compose. Es enthält keine Anwendungsruntimes wie Python oder Ruby. Projekttests und Builds laufen in den jeweiligen Entwicklungscontainern.

Die Agentenversionen entsprechen dem geprüften Mac-Stand: Codex `0.167.2`, OpenCode `1.19.3`. Offizielle Basisimages sind per Digest festgelegt. Die MCP-Paketversionen und Unterabhängigkeiten stehen in einer npm-Sperrdatei; apt-Pakete sind nicht über einen historischen Snapshot fixiert. Der Build-Kontext erlaubt ausschließlich Dockerfile, Einstiegsskript, MCP-Konfigurationsgenerator und npm-Paketdateien. Zugangsdaten und private Konfigurationen sind ausgeschlossen.

Die Container-Konfigurationen enthalten ausschließlich die fünf vorgesehenen MCP-Server. macOS-gebundene App-Plugins und `node_repl` bleiben ausgenommen. Chrome DevTools verwendet einen eigenen Chromium-Browser mit temporärem Profil. macOS-Anwendungen und Schlüsselbundfunktionen stehen unter Linux nicht bereit. Die vorhandenen Skill-Verknüpfungen nach `/app/skills/...` haben hier keine verfügbaren Ziele. Die Umgebung repariert oder ersetzt sie nicht.

## Docker und Anmeldung

Der Wrapper verwendet zuerst einen nicht leeren `DOCKER_HOST`, danach einen nicht leeren `DOCKER_CONTEXT` und andernfalls den gespeicherten Docker-Kontext. Diese Reihenfolge entspricht dem geprüften Verhalten der installierten Docker CLI 29.8.2. Bei gleichzeitig gesetzten Variablen bestimmt `DOCKER_HOST` den Endpunkt. Auf dem geprüften Mac ist der normale Unix-Socket `~/.docker/run/docker.sock` im Kontext `desktop-linux`. Im Container ist die Engine unter `unix:///var/run/docker.sock` erreichbar. SSH- und TCP-Endpunkte werden abgewiesen. Falls Docker Desktop einen Projektpfad nicht freigibt, muss dieser in Docker Desktop freigegeben werden.

Bind-Mount-Quellen wertet die Engine aus. Das identische absolute Arbeitsverzeichnis sorgt dafür, dass relative Compose-Pfade auf das richtige Mac-Verzeichnis zeigen. Dateien nur im flüchtigen Container-Dateisystem sind keine Host-Bind-Quellen. Für solche Daten Docker-Volumes verwenden. `localhost` im Agentencontainer bezeichnet den Agentencontainer; veröffentlichte Dienste auf dem Mac sind über `host.docker.internal` erreichbar.

Der Agentenstart nutzt einen festen Compose-Projektnamen `docker-agents` und lädt keine `.env` aus dem aktuellen Projekt. Für die verwalteten Entwicklungsprojekte bleiben deren normale Compose-Konfigurationen und Projektnamen maßgeblich. `docker compose down` eines anderen Projekts beendet den Agentencontainer nicht. Globale Stop-, Lösch- oder Prune-Befehle können die Agentenumgebung trotzdem betreffen.

Die vorhandenen Agentenanmeldungen werden über ihre Dateien genutzt. Codex-MCP-OAuth verwendet ausdrücklich Dateispeicherung. Ein macOS-Keychain-Zugang kann nicht automatisch übernommen werden. Neue Linear-Anmeldungen einmalig über die nativen Agenten auf dem Mac durchführen, wie in [MCP-Anmeldung](docs/mcp.md#anmeldung-erhalten) beschrieben. Browser-Callbacks an Container-`localhost` sind ohne zusätzliche Portfreigabe nicht vom Mac erreichbar.

Die Mac-Docker-Konfiguration mit `credsStore=desktop` wird nicht eingebunden. Öffentliche Images benötigen keine Anmeldung. Für private Registries im Agentencontainer `docker login` ausführen; dessen Konfiguration liegt im separaten Volume `docker-agents_docker-config`. Native Git-Anmeldungen über macOS-Keychain oder native SSH-Schlüssel werden nicht automatisch übernommen. Keine pauschale Übernahme von Host-Secrets oder Host-Umgebungsvariablen.

## Sicherheitsgrenze

YOLO und der vollständige Docker-Socket-Zugriff sind bewusst aktiv. Die Agenten können alle Container verwalten, weitere Hostverzeichnisse einbinden und auf eingebundene Zugangsdaten zugreifen. Der Container ist daher keine belastbare Sicherheitsgrenze gegenüber dem Mac. Nur mit entsprechend vertrauten Projekten und Inhalten verwenden. `privileged` und ein eigener Docker-Daemon sind nicht erforderlich.

## Aktualisierung und Entfernung

Vor Versionswechseln die gemeinsamen Agentendaten bei beendeten Agenten sichern. Codex und OpenCode können deren Datenbanken migrieren; ein älteres natives Programm muss danach nicht mehr kompatibel sein. Deshalb native und containerisierte Agentenversionen gemeinsam aktualisieren.

Versionen im Dockerfile bewusst ändern; für Basisimage-Updates auch die Digests erneuern. Danach neu bauen:

```sh
cd ~/workspace/docker-agents
docker build --pull -t docker-agents:local .
./install.sh
python3 -B -m unittest discover -s tests -v
bash tests/test_mcp_integration.sh
bash tests/test_settings_integration.sh
bash tests/test_installation.sh
# Optionaler Docker-Integrationstest mit isoliertem Testprojekt:
bash tests/test_integration.sh
```

Neue Aufrufe verwenden das neue Image; laufende Aufrufe bleiben beim bisherigen Stand. Änderungen an Compose-Mounts und Terminalvariablen greifen ebenfalls erst bei einem neuen Aufruf. Nach einer Konfigurationsänderung bei laufenden Agenten diese geordnet beenden und neu starten. Update-Prüfung beim Codex-Start und automatische OpenCode-Updates sind ausschließlich für Containeraufrufe deaktiviert. Selbstaktualisierung innerhalb eines temporären Containers ist nicht dauerhaft. Linux-Caches überstehen einen Neubau; bei inkompatiblen Erweiterungen nur das betroffene Linux-Cachevolume bei beendeten Agenten entfernen.

Zur Deinstallation die beiden eigenen Symlinks `/usr/local/bin/dcodex` und `/usr/local/bin/docode` entfernen, danach optional Installationsverzeichnis und Image `docker-agents:local`. Das Unterverzeichnis `private` enthält Kopien von Zugangsdaten. Benannte Volumes nur nach Prüfung löschen; das Docker-Konfigurationsvolume kann Registry-Zugangsdaten enthalten. Die nativen Agentenverzeichnisse einschließlich ihrer Anmeldedateien behalten.

## Entwicklung und Prüfungen

Shellsyntax und Wrapper prüfen:

```sh
for script in agent-wrapper entrypoint.sh install.sh tests/*.sh; do bash -n "$script" || exit; done
python3 -B -m unittest discover -s tests -v
```

MCP-, Einstellungs- und Installerprüfungen verwenden das vorhandene Image. Der Installer-Test läuft in einem Container ohne Netzwerk oder Docker-Socket mit temporärem HOME und lokalen Testkonfigurationen. Er installiert nicht auf dem Mac und liest keine echten Anmeldedateien.

```sh
bash tests/test_mcp_integration.sh
bash tests/test_settings_integration.sh
bash tests/test_installation.sh
```

Die bestehende Docker-Integration mit einem isolierten Kindprojekt wird bei Änderungen an Compose, Identitätsbehandlung oder Docker-Zugriff zusätzlich mit `bash tests/test_integration.sh` ausgeführt. Der optionale Anbietertest in der MCP-Dokumentation ist keine automatische Offline-Prüfung.

## Prüfstand

[Prüfergebnisse und verbleibende Grenzen](docs/verification.md) dokumentieren den lokalen Funktionsnachweis.
