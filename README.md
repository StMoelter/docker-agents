# Codex und OpenCode mit Docker

> [!IMPORTANT]
> **KI-Hinweis**
>
> Die OpenAI-Modelle **GPT-6.2 und GPT-6.3** haben den gesamten projektspezifischen Code, alle Tests und Konfigurationen sowie die Dokumentation generiert. [StMoelter](https://github.com/StMoelter) hat die Anforderungen vorgegeben und entscheidet über die Veröffentlichung. Abhängigkeiten und der MIT-Lizenztext stammen aus anderen Quellen.

`dcodex` und `docode` starten je einen temporären Container aus demselben Image. `dcodex` speichert seine Sitzungen dauerhaft in einem Docker-Volume. OpenCode trennt seine Docker-Sitzungen nach Startverzeichnis und verwendet die Skills und Modellvorgaben des Mac. Ein laufendes Docker Desktop ist Voraussetzung. Diese Umgebung ist unabhängig von Entwicklungsprojekten.

## Quellprojekt und Dokumentation

`~/workspace/docker-agents` ist das maßgebliche lokale Git-Repository. Änderungen erfolgen hier; anschließend übernimmt `./install.sh` den geprüften Stand nach `~/.local/share/docker-agents`. Das öffentliche Repository liegt auf [GitHub](https://github.com/StMoelter/docker-agents). Die Kopien im Installationsverzeichnis dienen der Bedienung und werden dort nicht unabhängig gepflegt.

- Die Arbeitsregeln in `AGENTS.md` gelten für Änderungen im Quellprojekt; die Datei wird nicht installiert.
- [Architektur und Datenablagen](docs/architecture.md) beschreiben Prozessmodell, Konfiguration und Grenzen.
- [MCP-Konfiguration](docs/mcp.md) beschreibt Installation und Anmeldung der MCP-Server.
- [Prüfnachweise](docs/verification.md) unterscheiden erfolgreiche Tests, historische Ergebnisse und offene Abnahmen.
- [Codex-Datenbanken wiederherstellen](docs/recovery.md) beschreibt das separat gestartete Wartungswerkzeug mit Sicherung, Übernahme und Rücknahme.

## Lizenz

StMoelter stellt die eigenen Projektdateien unter der [MIT-Lizenz](LICENSE) bereit, soweit daran Rechte bestehen. Bei Weitergabe von Kopien oder wesentlichen Teilen den Copyright- und Lizenzhinweis beibehalten.

Das Repository enthält die Bauanleitung für das Agenten-Image. Für Basis-Images, installierte Programme, [MCP-Abhängigkeiten](mcp/package-lock.json) und den separaten Tailscale-Container gelten die jeweiligen Lizenzen. Wer fertige Images weitergibt, muss die enthaltenen Versionen gesondert prüfen und gegebenenfalls Lizenztexte, Urhebervermerke und den zugehörigen Quellcode bereitstellen.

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

Außer bei `docode --remote`, `docode --tailscale` und `dcodex --update` werden Argumente unverändert weitergereicht. Codex startet ohne Sandbox und Freigabeabfragen sowie ohne gemeinsam genutzten Hintergrundprozess. `--no-alt-screen` erhält den normalen Terminalverlauf; Text lässt sich im Mac-Terminal mit der Maus markieren und mit ⌘C kopieren. `TERM`, `COLORTERM`, `TERM_PROGRAM` und `TERM_PROGRAM_VERSION` entsprechen dem aufrufenden Terminal; bei `TERM_PROGRAM=herdr` leeren `dcodex` und `docode` jedoch `COLORTERM`, damit beide Oberflächen in Apple Terminal die 256-Farben-Palette verwenden. Die Änderung greift beim nächsten Agentenstart. OpenCode 2 verwendet für die Oberfläche und `run` weiterhin `--auto`: ausdrückliche Verbote bleiben wirksam. Unterstützte lokale Aufrufe erhalten `--standalone`, damit kein gemeinsamer Hintergrundserver entsteht; ein ausdrücklich angegebenes `--server` bleibt erhalten. `mini` erhält kein `--auto`, da diese Oberfläche die Option nicht unterstützt. Projektanweisungen gelten weiterhin. Verwaltungsbefehle wie `dcodex login status`, `docode session list`, `docode plugin` sind ebenfalls möglich; OpenCode-Verwaltungsbefehle erhalten kein `--auto`.

Die Befehle als normaler Operator ohne `sudo` starten. UID 0 wird vom Wrapper und vom Einstiegsskript mit einer Fehlermeldung abgewiesen.

Beide Agenten verwenden die fest installierten MCP-Server Chrome DevTools, Stitch, Context7 und GitLab sowie den entfernten Linear-Server. [MCP-Installation, Konfiguration und dauerhafte Anmeldung](docs/mcp.md) beschreibt den gemeinsamen Bestand und die einmalige OAuth-Freigabe.

Der Wrapper übernimmt den aktuellen absoluten Shell-Pfad als Mount-Ziel und Arbeitsverzeichnis, einschließlich Verzeichnissen mit Leerzeichen. Zusätzliche Pfade aus CLI-Argumenten werden nicht automatisch eingebunden. Für eine andere Projektwurzel oder ein Resume dort zuerst in dieses Verzeichnis wechseln. Symlink-Ziele außerhalb der eingebundenen Verzeichnisse sind im Container nicht automatisch verfügbar. Interaktive Aufrufe erhalten ein Terminal; umgeleitete Aufrufe verwenden kein TTY. Ctrl-C beendet den Aufruf; Docker entfernt den Container nach seinem Ende.

## OpenCode mit dem Handy steuern

### Privater Zugriff über Tailscale

Im Tailnet unter DNS MagicDNS und HTTPS-Zertifikate aktivieren. Auf dem Handy Tailscale mit demselben Tailnet verbinden und den Zugriff auf das Projektgerät über TCP-Port 443 erlauben. Auf dem Mac genügt Docker Desktop. Beim ersten Start kann Docker das festgelegte Tailscale-Image herunterladen.

Im Projektverzeichnis `docode --tailscale` im interaktiven Terminal starten. Bei Bedarf den angezeigten Anmeldelink im Browser öffnen und das Gerät autorisieren. Den QR-Code mit OpenCode Mobile scannen, am Mac Enter drücken und dieselbe Sitzung auswählen. Mit `docode --tailscale --continue` die letzte Sitzung fortsetzen oder mit `docode --tailscale --session SESSION_ID` eine bestimmte öffnen.

Den Mac wach und das Terminal geöffnet halten. Pro Projekt ist ein Tailscale-Aufruf gleichzeitig möglich. Die Geräteidentität bleibt im Docker-Volume erhalten. OpenCode Mobile bei jedem Start neu koppeln. Anmeldelink und QR-Code geheim halten und die Terminalausgabe nicht aufzeichnen. Der gekoppelte Dienst läuft mit `--auto` und hat Zugriff auf den Docker-Socket. Die Abnahme über Mobilfunk steht noch aus.

### Internetfreigabe über OpenTunnel

Im Projektverzeichnis `docode --remote` starten und die Internetfreigabe bestätigen. Den QR-Code mit [OpenCode Mobile](https://opencode.ai/mobile) scannen und am Mac Enter drücken. In der App dieselbe Sitzung auswählen. Für die letzte Sitzung `docode --remote --continue` oder für eine bestimmte Sitzung `docode --remote --session SESSION_ID` verwenden. Die Option `--remote` steht an erster Stelle und benötigt ein interaktives Terminal.

Der Mac muss wach und das Terminal geöffnet bleiben. Beim Beenden der Oberfläche endet der Container samt Dienst. Beim nächsten Remote-Start erneut koppeln. Ein separates `docode pair --remote` beendet seinen Container bereits nach der Ausgabe des Codes.

Der Tunnel macht den Dienst über das Internet erreichbar. QR-Code und Link geheim halten. Gekoppelte Geräte können Sitzungen des Dienstes steuern. Die Oberfläche läuft mit `--auto` und der Container hat Zugriff auf den Docker-Socket.

## Sitzungen und gemeinsame Daten

`dcodex` beginnt bei der Umstellung mit einem leeren Sitzungsbestand. Die bisherigen Sitzungen bleiben in `~/.codex` auf dem Mac. Das Volume `docker-agents_codex-home` enthält die Docker-Datenbanken, Sitzungsdateien, Archive und Protokolle. `dcodex resume --last` setzt eine Docker-Sitzung fort. Das Volume überdauert das Entfernen einzelner Container und Image-Updates. Bei der Übernahme den geprüften Image- und Installationsstand gemeinsam aktivieren, sobald die alten Docker-Codex-Container beendet sind.

`HOME` entspricht dem Mac-Pfad. Folgende Verzeichnisse sind unter demselben absoluten Pfad schreibbar eingebunden:

- `~/.codex`: Quelle für gemeinsam verwendete Anmeldung, Konfiguration, Anweisungen, Regeln, Memory-Dateien, Skills und Plugins.
- `~/.agents`: gemeinsame Skills.
- `~/.config/opencode` enthält unter anderem die gemeinsamen Skills. Die Datei `opencode.jsonc` wird im Container durch die angepasste, schreibgeschützte Konfiguration überlagert.

`docode` benötigt eine initialisierte native OpenCode-2-Datenbank. Beim ersten lokalen Start in einem Verzeichnis beginnt die Sitzungsliste leer. Die bisherigen Sitzungen bleiben mit `opencode` auf dem Mac erreichbar. Für dieselben Docker-Sitzungen erneut im gleichen Verzeichnis starten. Auch Unterverzeichnisse haben eigene Volumes. Zwei Starts im gleichen physischen Verzeichnis teilen dieselbe Docker-Datenbank. Ein expliziter Server verwendet seinen eigenen Bestand.

Modelle, Anbieter und Anmeldungen auf dem Mac verwalten. Beim nächsten `docode`-Start werden Modellvorgaben, Anbieterzugänge und der verfügbare Modellkatalog übernommen. Eine vorhandene `~/.local/state/opencode/model.json` ist direkt eingebunden. Sitzungsbezogene Modellauswahlen bleiben bei ihrer Sitzung. Änderungen in der Docker-Datenbank werden nicht zum Mac zurückgeschrieben.

Die Volumes `docker-agents_opencode-*` enthalten private Sitzungen und Anmeldedaten. Die automatische Codex-Sicherung erfasst sie nicht. Beim Löschen eines solchen Volumes gehen seine Sitzungen verloren.

Codex liest und schreibt `~/.codex/config.toml`. Gespeicherte Einstellungen wie `/theme` gelten auf dem Mac und nach einem Containerneustart. Die Startoptionen des Containers bestimmen die lokalen Datenbankpfade und die Linux-spezifischen MCP-Einstellungen. Der Mac pflegt den gemeinsamen Memory-Bestand automatisch. Docker liest die Memory-Dateien entsprechend der gemeinsamen Einstellung zur Memory-Nutzung.

Linux-Caches für OpenCode und npm sowie OpenCode-`node_modules` liegen in eigenen benannten Docker-Volumes. Codex-`tmp`, `.tmp` und `ipc` liegen pro Container in temporären Dateisystemen. Mac-Binärdateien und Prozess-Sockets werden dadurch nicht wiederverwendet. Die Host-Caches werden nicht gelöscht. Der Agent läuft mit der UID und GID des aufrufenden Operators; nur der Einstieg zur Einrichtung neuer Volumes und Socket-Gruppen läuft als root. Dabei werden fehlende Unix-Benutzer- und Gruppeneinträge angelegt. Eine bereits belegte UID wird wiederverwendet; ihr Benutzerverzeichnis und ihre primäre Gruppe entsprechen `HOME` und der Operator-GID. Diese Einträge gelten nur im jeweiligen Container und ermöglichen unter anderem die Benutzerauflösung durch OpenSSH. Vorhandene Hostdaten werden nicht rekursiv umgeschrieben.

## Werkzeuge und Plattformgrenzen

Das Image enthält Node.js 22, die fest installierten lokalen MCP-Server, Chromium, beide Agenten, Bash, Git, OpenSSH-Client, CA-Zertifikate, curl, ripgrep, Docker CLI, Buildx und Compose. Es enthält keine Anwendungsruntimes wie Python oder Ruby. Projekttests und Builds laufen in den jeweiligen Entwicklungscontainern.

Die Versionsvorgaben im Dockerfile gelten für den Erstbau. Anschließend übernimmt der Hintergrundauftrag die stabilen Releases. OpenCode 2 wird aus dem offiziellen npm-Paket `@opencode/cli` installiert; `opencode-ai` bleibt bei der alten Hauptversion. Offizielle Basisimages sind per Digest festgelegt. Die MCP-Paketversionen und Unterabhängigkeiten stehen in einer npm-Sperrdatei; apt-Pakete sind nicht über einen historischen Snapshot fixiert. Der Build-Kontext erlaubt ausschließlich Dockerfile, Einstiegsskript, MCP-Konfigurationsgenerator und npm-Paketdateien. Zugangsdaten und private Konfigurationen sind ausgeschlossen.

Die Container-Konfigurationen enthalten ausschließlich die fünf vorgesehenen MCP-Server. macOS-gebundene App-Plugins und `node_repl` bleiben ausgenommen. Chrome DevTools verwendet einen eigenen Chromium-Browser mit temporärem Profil. macOS-Anwendungen und Schlüsselbundfunktionen stehen unter Linux nicht bereit. Die vorhandenen Skill-Verknüpfungen nach `/app/skills/...` haben hier keine verfügbaren Ziele. Die Umgebung repariert oder ersetzt sie nicht.

## Docker und Anmeldung

Der Wrapper verwendet zuerst einen nicht leeren `DOCKER_HOST`, danach einen nicht leeren `DOCKER_CONTEXT` und andernfalls den gespeicherten Docker-Kontext. Diese Reihenfolge entspricht dem geprüften Verhalten der installierten Docker CLI 29.8.2. Bei gleichzeitig gesetzten Variablen bestimmt `DOCKER_HOST` den Endpunkt. Auf dem geprüften Mac ist der normale Unix-Socket `~/.docker/run/docker.sock` im Kontext `desktop-linux`. Im Container ist die Engine unter `unix:///var/run/docker.sock` erreichbar. SSH- und TCP-Endpunkte werden abgewiesen. Falls Docker Desktop einen Projektpfad nicht freigibt, muss dieser in Docker Desktop freigegeben werden.

Bind-Mount-Quellen wertet die Engine aus. Das identische absolute Arbeitsverzeichnis sorgt dafür, dass relative Compose-Pfade auf das richtige Mac-Verzeichnis zeigen. Dateien nur im flüchtigen Container-Dateisystem sind keine Host-Bind-Quellen. Für solche Daten Docker-Volumes verwenden. `localhost` im Agentencontainer bezeichnet den Agentencontainer; veröffentlichte Dienste auf dem Mac sind über `host.docker.internal` erreichbar.

Der Agentenstart nutzt einen festen Compose-Projektnamen `docker-agents` und lädt keine `.env` aus dem aktuellen Projekt. Für die verwalteten Entwicklungsprojekte bleiben deren normale Compose-Konfigurationen und Projektnamen maßgeblich. `docker compose down` eines anderen Projekts beendet den Agentencontainer nicht. Globale Stop-, Lösch- oder Prune-Befehle können die Agentenumgebung trotzdem betreffen.

OpenCode 2 übernimmt Anmeldungen aus der nativen Datenbank. Codex-MCP-OAuth verwendet ausdrücklich Dateispeicherung. Ein macOS-Keychain-Zugang kann nicht automatisch übernommen werden. Neue Linear-Anmeldungen einmalig über die nativen Agenten auf dem Mac durchführen, wie in [MCP-Anmeldung](docs/mcp.md#anmeldung-erhalten) beschrieben. Browser-Callbacks an Container-`localhost` sind ohne zusätzliche Portfreigabe nicht vom Mac erreichbar.

Die Mac-Docker-Konfiguration mit `credsStore=desktop` wird nicht eingebunden. Öffentliche Images benötigen keine Anmeldung. Für private Registries im Agentencontainer `docker login` ausführen; dessen Konfiguration liegt im separaten Volume `docker-agents_docker-config`. Native Git-Anmeldungen über macOS-Keychain werden nicht automatisch übernommen. Keine pauschale Übernahme von Host-Secrets oder Host-Umgebungsvariablen.

## SSH-Zugriff auf externe Server

`./install.sh` erzeugt auf dem Mac einmalig ein Ed25519-Schlüsselpaar ohne Passphrase. Beide Agenten verwenden es über `~/.ssh/id_ed25519` im Container. Schlüssel und bestätigte Server-Hostschlüssel bleiben in `~/.local/share/docker-agents/private/ssh` auf dem Mac gespeichert. Eine erneute Installation behält den Schlüssel. Für diese Änderung genügt `./install.sh` mit dem vorhandenen Image. Der Mount steht beim nächsten Start eines Agentencontainers bereit.

Den öffentlichen Schlüssel auf dem Mac anzeigen und beim gewünschten Serverkonto in `~/.ssh/authorized_keys` oder über die Anmeldeschlüsselverwaltung des Dienstes hinterlegen:

```sh
cat ~/.local/share/docker-agents/private/ssh/id_ed25519.pub
```

Im Agentencontainer mit `ssh benutzer@server` verbinden. Vor dem ersten Bestätigen den angezeigten Hostfingerabdruck mit einer vertrauenswürdigen Angabe des Serverbetreibers vergleichen. Danach verwenden beide Agenten den gespeicherten Hostschlüssel auch bei automatisierten Aufrufen. Für einen automatisierten Erstzugriff den geprüften Hostschlüssel vorher in `~/.local/share/docker-agents/private/ssh/known_hosts` hinterlegen.

## Sicherheitsgrenze

YOLO und der vollständige Docker-Socket-Zugriff sind bewusst aktiv. Die Agenten können alle Container verwalten, weitere Hostverzeichnisse einbinden und auf eingebundene Zugangsdaten zugreifen. Der Container ist daher keine belastbare Sicherheitsgrenze gegenüber dem Mac. Nur mit entsprechend vertrauten Projekten und Inhalten verwenden. `privileged` und ein eigener Docker-Daemon sind nicht erforderlich.

## Aktualisierung und Entfernung

Nach der Installation prüft macOS bei der Anmeldung und alle sechs Stunden die stabilen npm-Releases von Codex und OpenCode. Bei einem Update baut der Benutzerauftrag die CLI-Schicht und prüft beide Programme mit isolierten Testdaten. Sobald die Prüfung erfolgreich war, startet der nächste Aufruf von `dcodex` oder `docode` die neue Version. Eine laufende Sitzung verwendet ihr bisheriges Image bis zum Beenden. Der Startbefehl wartet auf keine Updateprüfung.

Der letzte Lauf steht in `~/.local/share/docker-agents/update-status.txt`. Bei einem Download-, Build- oder Prüffehler bleibt das aktive Image verfügbar und der nächste Termin versucht das Update erneut. Docker Desktop muss beim Prüftermin laufen. Das vorherige Image erhält beim Wechsel den Namen `docker-agents:previous`. Ein Rückwechsel des Images setzt persönliche Datenbanken nicht zurück. Native Programme beziehen ihre Updates unabhängig.

Mit `dcodex --update` startest du die Hintergrundprüfung auf macOS sofort. Sie prüft das gemeinsame Image für Codex und OpenCode. Sobald `update-status.txt` das Ergebnis mit neuem Zeitstempel enthält, kannst du die aktiven Versionen prüfen.

```sh
dcodex --update
cat ~/.local/share/docker-agents/update-status.txt
dcodex --version
docode --version
```

Änderungen an Basisimage, MCP-Werkzeugen oder Startskripten erfolgen im Repository und werden wie bei der Erstinstallation gebaut und installiert. Zum Entfernen des Benutzerauftrags zuerst `launchctl bootout "gui/$(id -u)/local.docker-agents.update"` ausführen und anschließend `~/Library/LaunchAgents/local.docker-agents.update.plist` entfernen.

Zur Deinstallation die beiden eigenen Symlinks `/usr/local/bin/dcodex` und `/usr/local/bin/docode` entfernen, danach optional Installationsverzeichnis und Image `docker-agents:local`. Das Unterverzeichnis `private` enthält Zugangsdaten einschließlich des SSH-Schlüsselpaars. Das Löschen von `docker-agents_codex-home` entfernt die Docker-Sitzungen. Benannte Volumes nur nach Prüfung löschen. Das Docker-Konfigurationsvolume kann Registry-Zugangsdaten enthalten. Die nativen Agentenverzeichnisse einschließlich ihrer Anmeldedateien behalten.

## Entwicklung und Prüfungen

Shellsyntax und Wrapper prüfen:

```sh
for script in agent-wrapper entrypoint.sh install.sh tests/*.sh; do bash -n "$script" || exit; done
python3 -B -m unittest discover -s tests -v
```

MCP-, Einstellungs- und Installerprüfungen verwenden das vorhandene Image. Der Installer-Test läuft in einem Container ohne Netzwerk oder Docker-Socket mit temporärem HOME und lokalen Testkonfigurationen. Er installiert nicht auf dem Mac und liest keine echten Anmeldedateien.

```sh
bash tests/test_agent_cli.sh
bash tests/test_opencode_state.sh
bash tests/test_mcp_integration.sh
bash tests/test_settings_integration.sh
bash tests/test_installation.sh
bash tests/test_tailscale.sh
```

Der Tailscale-Test verwendet ein temporäres Projektvolume und die beiden echten Images ohne Netzwerkzugriff der Container. Docker kann das Tailscale-Image vorab herunterladen.

Die bestehende Docker-Integration mit einem isolierten Kindprojekt wird bei Änderungen an Compose, Identitätsbehandlung oder Docker-Zugriff zusätzlich mit `bash tests/test_integration.sh` ausgeführt. Der optionale Anbietertest in der MCP-Dokumentation ist keine automatische Offline-Prüfung.

## Prüfstand

[Prüfergebnisse und verbleibende Grenzen](docs/verification.md) dokumentieren den lokalen Funktionsnachweis.

## Speicher und Sitzungssicherung

Vor dem Start prüft `dcodex` den freien Platz auf dem Mac und mit einem kurzlebigen netzlosen Container im lokalen Docker-Dateisystem. Unter 20 GiB auf dem Mac oder 10 GiB in Docker erscheint eine Warnung. Unter 5 GiB auf dem Mac oder 3 GiB in Docker sowie bei fehlgeschlagener Messung bricht der Start ab. Vor einem Update-Build muss zusätzlich zu beiden Warnschwellen Platz in Höhe der installierten CLI-Pakete frei sein. Das ist eine Schätzung.

Der macOS-Benutzerauftrag `local.docker-agents.storage` prüft alle fünf Minuten. Bei laufendem Codex versucht er bei knappem Platz eine macOS-Mitteilung auszugeben. Die Anzeige hängt von den lokalen Mitteilungseinstellungen ab. Der Auftrag beendet keine Sitzungen. Bei [SQLite-Fehler 4874](https://sqlite.org/rescode.html#ioerr_shmsize) konnte SQLite seinen gemeinsamen Speicher nicht vergrößern. Zuerst freien Platz auf Mac und Docker prüfen, wichtige sichtbare Ergebnisse sichern und bei Platzmangel weitere Schreibzugriffe vermeiden. Keine SQLite-Begleitdateien entfernen. Bei fortbestehendem Fehler nach der Freigabe von Speicher die Zugriffsrechte und Dateisystemfehler prüfen.

Wenn kein Container das Volume referenziert und genügend Platz bleibt, erstellt der Auftrag einmal pro Kalendertag ein privates Archiv unter `~/.local/share/docker-agents-backups/sessions`. Die drei neuesten Tagesarchive bleiben erhalten. Bei dauerhafter Nutzung kann die Sicherung ausbleiben. Das Datum des jüngsten Archivs regelmäßig kontrollieren. Zur Prüfung der Archivstruktur `tar -tf PFAD_ZUM_ARCHIV >/dev/null` ausführen. Für eine Wiederherstellungsprüfung ausschließlich in ein neues privates Verzeichnis entpacken. Keine automatische Rücksicherung und kein Austausch aktiver Datenbanken.
