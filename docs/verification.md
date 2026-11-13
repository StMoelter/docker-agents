# Lokaler Prüfstand

Aktueller Prüfstand: 13. November 2026. Host: Intel-Mac mit Docker Desktop, Operator-UID 501. Keine Modellantworten für die Prüfung angefordert. Frühere Prüfungen sind gesondert datiert.

## Eigenständiges Quellprojekt vom 13. November 2026

Das lokale Git-Repository unter `~/workspace/docker-agents` enthält die maßgeblichen Quellen, Arbeitsregeln und Dokumentation. Die Übernahme erfolgt anhand einer ausdrücklichen Dateiliste ohne private Konfigurationen, Zugangsdaten, Sitzungen, Datenbanken oder Sicherungen. Ein Remote ist nicht eingerichtet.

- Sieben Python-Tests und sieben Node-Konfigurationstests bestanden. Der bestehende Offline-MCP-Test startet Chrome DevTools, Context7 und GitLab sowie zwei getrennte Chromium-Browser erfolgreich.
- `tests/test_installation.sh` installiert zweimal in einem Container ohne Netzwerk oder Docker-Socket. Das temporäre HOME enthält ausschließlich Testkonfigurationen; der Docker-Aufruf wird durch einen lokalen Aufruf des echten Konfigurationsgenerators ersetzt. Dokumentationskopien, ausführbare Startskripte, private Dateirechte und unveränderte Testquellen werden geprüft.
- Der Installer erstellt zusätzlich das Dokumentationsverzeichnis und kopiert die umgegliederten Dateien. Die übrigen vorhandenen Laufzeitdateien sind unverändert übernommen. Die aktive Installation und die Befehlsverknüpfungen sind vor und nach der Übernahme anhand ihrer Inhalte beziehungsweise Ziele geprüft.
- Shellsyntax, Dateizeilengrenzen und alle acht lokalen Markdown-Verweise geprüft. Unabhängige Abschlussprüfung ohne konkrete Feststellungen abgeschlossen.
- Gitleaks v8.30.1 meldet keine Geheimnisfunde. Verwendetes Prüfimage: `zricethezav/gitleaks@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f`.
- Der lokale Erstcommit erfasst ausschließlich die vorgesehenen Projektdateien. Die bestehende Installation wird bei dieser Übernahme nicht aktualisiert; die Dokumentation dort entspricht weiterhin ihrem bisherigen Stand.
- Datenbankreparatur, vollständige optische Abnahme und Kopieren aus der tatsächlichen Agentenoberfläche bleiben gesondert offen. Es wurden keine laufenden Agenten beendet und keine Sitzungsdatenbanken geändert.

## Einstellungs- und Terminalkorrektur vom 13. November 2026

Die schreibgeschützte Einzeldatei über `~/.codex/config.toml` verhindert das atomare Speichern durch Codex. Die korrigierte Konfiguration bindet ausschließlich das übergeordnete Verzeichnis schreibbar ein. Linux-spezifische Startoptionen werden pro Aufruf aus der nativen Datei abgeleitet; persönliche Einstellungen bleiben gemeinsam gespeichert.

- Sieben Python-Tests prüfen Wrapper, Terminalvariablen, schreibbaren Verzeichnis-Mount, normalen Terminalverlauf, Argumentgrenzen, Exitcodes und Abbruch bei ungültiger Konfiguration.
- Sieben Node-Tests prüfen den bisherigen MCP-Bestand sowie prozesslokale Linux-Anpassungen, unveränderte native Einstellungen, erneutes Lesen geänderter Quellen und Fehlerausgaben ohne Zugangsdaten.
- Image `docker-agents:dcodex-fix` mit Codex 0.167.2 erfolgreich gebaut. Der Offline-MCP-Integrationstest mit sieben Node-Tests und zwei eigenen Chromium-Browsern ist bestanden; Chrome DevTools, Context7 und GitLab starten ohne Netzwerk.
- `tests/test_settings_integration.sh docker-agents:dcodex-fix` speichert Theme und Animationseinstellung über `config/value/write`; die Datei ist anschließend vom Mac lesbar. `config/read` bestätigt die Linux-Befehle zur Laufzeit, während die gespeicherten nativen MCP-Definitionen unverändert bleiben.
- Ein neuer Container lädt die gespeicherten Einstellungen über `config/read`; die Übernahme wird nicht nur durch direktes Lesen der TOML-Datei geprüft. Nach der Installation bestehen alle sieben Python-Tests und die bestehende Docker-Integration einschließlich vier UID-/GID-Kombinationen sowie verschachteltem Compose-Projekt.
- Die installierten Befehle liefern nativ und im Container Codex 0.167.2. `dcodex mcp list --json` bestätigt die fünf vorgesehenen aktiven Server; die native `config.toml` ist anhand ihrer Prüfsumme unverändert. Unabhängige Prüfung ohne konkrete Feststellungen abgeschlossen.
- Installation und native Konfiguration wurden gesichert.
- Der Start mit vorhandenen Sitzungsdaten erreicht die Codex-Oberfläche, aktiviert weder alternativen Bildschirm noch Mausübernahme und bricht anschließend wegen des offenen Datenbank-Aufbaus ab: `timed out waiting for state db backfill` mit Status `running`.
- `codex doctor` und eine lesende SQLite-Integritätsprüfung bestätigen fehlende Indexeinträge in `state_5.sqlite` sowie Strukturfehler in `thread_history_1.sqlite`. Die Sitzungsdatenbanken wurden nicht manuell ersetzt oder zurückgesetzt. Eine gesonderte Wiederherstellung erfolgt erst nach ausdrücklicher Freigabe bei beendeten zugreifenden Codex-Programmen; die Startfähigkeit mit dem vorhandenen Datenbestand ist derzeit nicht abgenommen.
- Die vollständige optische Abnahme und das tatsächliche Einfügen aus der macOS-Zwischenablage bleiben durch den Datenbank-Startfehler offen. Automatisierte Start- und Konfigurationstests ersetzen diese Abnahme nicht.

## Frühere MCP-Funktionsprüfung vom 12. November 2026

- Installation unter `~/.local/share/docker-agents` abgeschlossen. Die installierten Befehle `dcodex` und `docode` wurden erneut geprüft; genau fünf Server sind eingerichtet und OpenCode meldet alle fünf als verbunden.
- Unabhängiges Review vollständig abgeschlossen, ohne Feststellungen. Neun automatisierte Tests, Shellsyntax und Offline-Integration wurden unabhängig bestätigt. Nach der Installation sind Python-Tests, Shellsyntax und die bestehende Docker-Integration erneut erfolgreich; native Konfigurationen sind anhand ihrer Prüfsummen unverändert. Private Konfigurationen besitzen Modus `0600`, ihr Verzeichnis `0700`.

- Beide Agenten verwenden Chrome DevTools 1.13.0, Stitch 0.9.0, Context7 4.7.0, GitLab 2.3.26 und den vorhandenen entfernten Linear-Server. npm-Abhängigkeiten einschließlich Unterabhängigkeiten sind durch eine Sperrdatei festgelegt; Chromium 156.0.8078.79 ist im Image installiert.
- Fünf zusätzliche Node-Tests prüfen den gemeinsamen Bestand, direkte Programmstarts, Übernahme bestehender Zugangsdaten, unveränderte native Quelldateien, JSONC-Verarbeitung, private Dateirechte, Aktualisierung der Kopien und Fehlerausgaben ohne Geheimnisse. Die Tests laufen auch im Image ohne Netzwerk.
- `tests/test_mcp_integration.sh` startet Chrome DevTools, Context7 und GitLab ohne Netzwerk oder npm-Cache in zwei gleichzeitigen Containern. Beide eigenen Chromium-Browser funktionieren; die Stitch-Programmdatei ist offline ausführbar. Anbieterzugriffe benötigen weiterhin Netzwerk.
- Die echten Agenten wurden mit den privaten Container-Konfigurationen geprüft: Codex listet genau fünf Server und erkennt Linear als OAuth; OpenCode meldet alle fünf als verbunden.
- Lesende Anbieteraufrufe für Stitch und GitLab erfolgreich. Linear-Anmeldungen für Codex und OpenCode sind vollständig abgeschlossen und in ihren jeweiligen Dateien mit Modus `0600` gespeichert. `tests/test_mcp_live.sh` verwendet jeden OAuth-Speicher erfolgreich in jeweils zwei neuen, anschließend entfernten Containern für Werkzeugliste und lesenden Linear-Aufruf. Keine erneute Anmeldung beim Containerwechsel erforderlich.
- Context7: mit aktualisiertem Schlüssel in einem frischen Container erfolgreich verbunden, zwei Werkzeuge verfügbar und authentifizierter lesender Aufruf `resolve-library-id` für Node.js erfolgreich. Die privaten Konfigurationen von Codex und OpenCode enthalten denselben aktualisierten Schlüssel; Schlüsselwerte wurden nicht ausgegeben.

- Imagebau erfolgreich, Codex 0.167.0 und OpenCode 1.19.3 unter Linux ausführbar.
- Docker CLI 29.9.3 erreicht die vorhandene Engine 29.8.2; Compose 5.7.0 und Buildx 0.38.2 sind verfügbar.
- Vier automatisierte Tests mit `python3 -B -m unittest discover -s tests -v` erfolgreich. Sie prüfen Argumentgrenzen, mehrzeilige Texte, Resume-Argumente, Unterbefehle, End-of-options, Exitcodes, interaktiven und umgeleiteten Betrieb, Docker-Endpunktauswahl und frühe Root-Ablehnung.
- `plugin` und `plug` werden jeweils mit und ohne vorgeschaltete globale Optionen ohne `--auto` weitergegeben; normale OpenCode-Starts und `run` erhalten weiterhin `--auto`.
- Wrapper-Tests erfassen den übergebenen Socket und isolieren geerbte Docker-Variablen. Geprüft sind gespeicherter Kontext, expliziter Kontext, expliziter Unix-Host, Unix-Host mit ungültigem Kontext sowie die Ablehnung eines TCP-Hosts trotz gültigem Kontext.
- Mit der echten Host-Docker-CLI 29.8.2 geprüft: `DOCKER_CONTEXT=desktop-linux DOCKER_HOST=tcp://127.0.0.1:1 docker version` versucht den TCP-Endpunkt zu erreichen. Ein gültiger Unix-Host mit ungültigem Kontext liefert über `docker info --format '{{.OSType}}'` erfolgreich `linux`. Der Wrapper richtet sich nach diesem lokal nachgewiesenen Verhalten.
- UID 0 wird bei `dcodex`, `docode` und direktem Einstieg vor Einrichtung und Docker-Zugriff abgewiesen. Ein direkter Containerstart mit `AGENT_UID=0` liefert Exitcode 1 und die Root-Fehlermeldung.
- Der Integrationstest prüft UID/GID 501:20, 1000:1000, 1000:20 und 1501:1501. Benutzerauflösung, primäre Gruppe und Benutzerverzeichnis stimmen; `ssh -T -F /dev/null -G example.invalid` funktioniert ohne Verbindungsaufbau. Abgedeckt sind Benutzeranlage, Wiederverwendung einer vorhandenen UID und Anlage einer fehlenden Gruppe.
- Ein separater Integrationstest ohne Netzwerk und Host-Mounts prüft ein bereits vorhandenes Home mit verschachtelten Dateien als 1000:1000. Beim Start mit UID/GID 1000:20 bleiben deren Besitzrechte unverändert. Der primäre Gruppenwechsel verwendet zunächst das root-eigene `/` als vorübergehenden Kontoeintrag, damit `usermod` keine rekursiven Gruppenänderungen im Operator-Home ausführt; danach wird ausschließlich der Home-Eintrag gesetzt.
- Isolierter Docker-Integrationstest mit Leerzeichen und Umlauten im absoluten Projektpfad erfolgreich: Hostdatei im Kindcontainer lesbar, Datei aus dem Agentencontainer auf dem Mac schreibbar, Kindprojekt mit `compose up` und `down` verwaltet, Agentencontainer danach weiterhin aktiv.
- Agentenprozess verwendet UID 501 und GID 20; Zugriff auf den Socket über dessen im Container ermittelte Gruppe funktioniert. Docker Desktop stellt die auf dem Mac erzeugte Testdatei mit UID 501 dar.
- `bash -n entrypoint.sh agent-wrapper install.sh tests/test_integration.sh` erfolgreich.

## Frühere Prüfungen der Agentenoberfläche

Die folgenden Ergebnisse stammen aus der vorherigen lokalen Prüfung und wurden bei der aktuellen Funktionsprüfung nicht wiederholt.

- Codex erkennt die bestehende ChatGPT-Anmeldung über `login status`.
- OpenCode liest die vorhandene Sitzungsdatenbank; `session list --max-count 1 --format json` liefert eine vorhandene Sitzung.
- Beide interaktiven Oberflächen wurden ohne Prompt geöffnet und mit Ctrl-C beendet. Codex benötigt einen geeigneten Terminaltyp; `TERM=dumb` führt zu einer verständlichen Ablehnung.
- Der Prüfsummenvergleich bestätigte unveränderte native Konfigurationen.

## Grenzen des Nachweises

Es wurden keine Modellantworten, kostenpflichtigen Aufgaben oder vollständigen Arbeitsabläufe mit Sitzungsfortsetzung ausgeführt. Die tatsächliche Token-Erneuerung beim Anbieter ist nicht geprüft. Die SSH-Prüfung weist Benutzerauflösung und lokale Konfigurationsauswertung nach; SSH-Anmeldung und Git-Zugriffe auf entfernte Server wurden nicht ausgeführt. Gleichzeitige Schreibzugriffe nativer und containerisierter Agenten auf dieselben Datenbanken sind nicht abgenommen. Terminalgrößenänderungen werden durch Docker weitergereicht, wurden aber nicht gesondert geprüft.

Die langfristige OAuth-Token-Erneuerung wurde nicht durch absichtlich abgelaufene Tokens geprüft. Der macOS-spezifische Codex-MCP-Server `node_repl` und macOS-App-Plugins sind im Container ausgenommen. Die Context7-Anbieteranmeldung wurde zusätzlich zur Werkzeugliste durch einen authentifizierten lesenden Aufruf geprüft.
