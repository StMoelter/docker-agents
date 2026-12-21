# Lokaler Prüfstand

Host: Intel-Mac mit Docker Desktop, Operator-UID 501. Keine Anbieteranfragen für die Tests ausgeführt. Die Prüfungen sind nach Datum aufgeführt.

## Öffentliche Quellen und Lizenz am 21. Dezember 2026

Gitleaks 8.24.3 meldete in den beiden ursprünglichen Commits keine Geheimnisse. Die gesonderte Prüfung ergab personenbezogene Git-Metadaten, einen lokalen Benutzerpfad und Angaben zu privaten Sicherungen, Konfigurationsprüfsummen und Sitzungsbeständen. Die bereinigten Fassungen verwenden die GitHub-Noreply-Adresse und verallgemeinern diese Angaben. Bereits verbreitete Kopien können frühere Inhalte enthalten.

Die Sperrdatei enthält 370 Abhängigkeitseinträge mit Lizenzangaben. Die direkt importierten Parser `jsonc-parser` und `smol-toml` weisen MIT und BSD-3-Clause aus. Im lokalen Image meldeten die Paketdateien für Codex 0.179.0 Apache-2.0 und für OpenCode 2.6.4 MIT. Das ist keine vollständige Lizenzprüfung aller Image-Bestandteile.

Shellsyntax und isolierter Installer einschließlich Dateivergleich der Lizenz bestanden. Ein ungetaggter Offline-Testbuild auf dem lokalen Agenten-Image bestätigte die Übernahme von `LICENSE` aus dem gefilterten Baukontext nach `/opt/docker-agents/LICENSE`. Das vollständige Agenten-Image wurde nicht neu gebaut.

## Tailscale-Sidecar am 21. Dezember 2026

Shellsyntax und 72 Python-Tests bestanden. Die Pseudoterminaltests simulieren Anmeldung, DNS- und HTTPS-Prüfung, Serve, Kopplung, Sitzungsargumente, parallele Projekte, Namenskonflikt, Fehler und SIGTERM. Lokale Starts und OpenTunnel verwenden weiterhin nur die reguläre Compose-Datei.

`bash tests/test_tailscale.sh` bestand offline mit `tailscale/tailscale:v1.98.4` und dem lokalen Agenten-Image mit OpenCode 2.6.4. Der Sidecar erreichte `NeedsLogin` mit einem Mount und deaktiviertem Docker-Logging. Ein gleichnamiger Zweitstart scheiterte. Eine Testdatei im Zustandsvolume überdauerte den Containerwechsel. Der Agent teilte den Netzwerk-Namespace, erzeugte mit einer Testadresse eine Kopplung und antwortete auf 127.0.0.1:4096 bei deaktiviertem OpenTunnel.

Auch `tests/test_installation.sh`, `tests/test_integration.sh`, `tests/test_agent_cli.sh`, `tests/test_opencode_state.sh`, `tests/test_settings_integration.sh` und `tests/test_mcp_integration.sh` bestanden. Die persönliche Installation blieb unverändert.

Offen bleiben die echte Browseranmeldung, Wiederverwendung einer angemeldeten Identität, HTTPS über Serve und die mobile Abnahme. Dazu im WLAN mit aktivem Tailscale koppeln, eine Sitzung starten, WLAN am Handy ausschalten und dieselbe Sitzung über Mobilfunk weiterbedienen. Prüfen, ob die App automatisch wieder verbindet. Danach im selben Projekt erneut starten und die Geräteidentität prüfen. Keine Links oder QR-Codes protokollieren.

## OpenCode Mobile am 19. Dezember 2026

68 Python-Tests, Shell-Syntaxprüfung und `bash tests/test_agent_cli.sh` bestanden. Die neuen Tests simulieren Docker und OpenCode im Pseudoterminal und prüfen Aufrufreihenfolge, Argumentgrenzen, Rückgabewerte, abgelehnte Freigabe, fehlendes Terminal und die Trennung der Dienstkonfiguration.

OpenCode 2.6.4 startete im netzlosen Testcontainer mit `opencode pair` einen Hintergrunddienst, der nach dem Befehl für `session list` aktiv blieb. Bei abgelehnter Internetfreigabe lieferte `pair --remote` den Exitcode 0. Die Abfrage `service get remote` ergab bei lokaler Kopplung `false` und mit einer synthetischen Dienstkonfiguration `true`. Kein externer Tunnel, keine Kopplung mit einem Handy und keine Prüfung mit persönlichen Sitzungen.

## OpenCode-Farben in Herdr am 19. Dezember 2026

OpenCode 2.6.4 startete im lokalen Image ohne Netzwerk mit simulierten Terminalantworten, `TERM=xterm-256color` und `TERM_PROGRAM=herdr`. Bei `COLORTERM=truecolor` enthielt der Startbildschirm RGB-Farbcodes, bei leerem `COLORTERM` ausschließlich indizierte Farben unter den erweiterten Farbcodes. Der Test endete jeweils per Zeitlimit.

Fünf Wrapper- und drei Terminaltests sowie die Shell-Syntaxprüfung bestanden. Der Wrapper-Test prüft beide Befehle mit Herdr und Apple Terminal. Die Darstellung und die native Mausauswahl im persönlichen Terminal wurden nicht visuell geprüft.

## Codex-Farben in Herdr am 19. Dezember 2026

Im betroffenen Container mit Codex 0.179.0 waren `TERM_PROGRAM=herdr` und `COLORTERM=truecolor` gesetzt. Herdr meldete für die Eingabe RGB 214/210/187. Im isolierten Test ohne Netzwerk mit simulierten Terminalfarben des Profils Novel und leerem `COLORTERM` verwendete Codex 0.179.0 unter `TERM_PROGRAM=herdr` den Hintergrundindex 187.

Fünf Wrapper- und drei Terminaltests sowie die Shell-Syntaxprüfung bestanden. Der installierte Wrapper stimmt mit der geprüften Datei überein. Die Darstellung in einem neu gestarteten persönlichen Herdr-Fenster wurde noch nicht visuell geprüft.

## OpenCode am 19. Dezember 2026

- Am 18. Dezember verwendeten zwei OpenCode-Container und der native Dienst dieselbe SQLite-Datei. Der native Dienst hielt gelöschte WAL- und SHM-Dateien offen. Die Ursache des Schadens ist ungeklärt. Die Rekonstruktion stellte Sitzungen und Nachrichten teilweise wieder her. Zwei Teile einer Nachricht fehlen. Integritätsprüfung und Fremdschlüsselprüfung bestanden. Der native Start und die lokalen Abfragen von `/api/location` und `/api/fs/list` waren erfolgreich.
- Nach Entfernung der gemeinsamen Datenverzeichnisse bestanden 66 Python-Tests, Shell-Syntaxprüfung, isolierte Installation, Docker-Integration und Codex-Einstellungstest. Der Offline-Test mit Docker-OpenCode 2.6.4 prüfte mit Testdaten zwei Verzeichnisse, erneuten Start, eingebundene Skill- und Modelldateien, Modellwechsel, Import des Katalogs vor CLI-Start und Entfernung einer zuvor übernommenen Anmeldung. OpenCode kann den Katalog selbst aktualisieren oder verwerfen.
- Der installierte Befehl `docode debug paths db` meldete im Quellverzeichnis `/opt/agent-state/opencode/opencode/opencode.db`. Die offline geprüfte Kopie aus dem neuen Volume enthielt keine Sitzungen und dieselbe Anzahl von Anmeldeeinträgen wie die native Datenbank. Beide Integritätsprüfungen ergaben `ok`. Die Konfigurationsinhalte stimmten bis auf MCP überein. Anbieteranfragen, Token-Erneuerung und gleichzeitige Arbeit im selben Verzeichnis wurden nicht geprüft. Bereits laufende Codex-Container behielten ihre alten Mounts.

## Speicherfehler vom 18. Dezember 2026

- Beim Start von Codex 0.178.0 meldete SQLite für die Docker-Zustandsdatenbank Fehler 4874. Das Volume hatte keinen verfügbaren Platz. Sieben temporäre Kopien einschließlich vorhandener WAL-Daten bestanden die Integritätsprüfung. Die Protokolle zeigten fehlgeschlagene Schreibvorgänge für Sitzungsdaten. Vollständigkeit des Verlaufs und persönliche Sitzungsfortsetzung sind offen.
- Nach Bereinigung von Caches, ungenutzten Images und drei beendeten Testcontainern waren in Docker rund 14 GiB und auf dem Mac zeitweise über 30 GiB frei. Laufende Agenten und persönliche Volumes blieben erhalten.
- 66 Python-Tests, isolierter Installer, CLI-Prüfung und Sitzungsfortsetzung mit künstlichen Daten in einem neuen Container bestanden. Die Startmessung lief mit dem lokalen Image. Ein temporäres Docker-Volume bestätigte die Archivierung künstlicher SQLite- und Sitzungsdateien ohne die danebenliegende Anmeldedatei. Anzeige der macOS-Mitteilung und Wiederherstellung persönlicher Daten sind nicht abgenommen.
- Nach Aktivierung des Speicherschutzes lief der Benutzerauftrag mit Exitcode 0 und einem Intervall von 300 Sekunden. Bei der Nachkontrolle nutzten drei laufende Container das Volume. Die SHM-Datei der Zustandsdatenbank war von 3 Byte auf 32 KiB gewachsen, die WAL-Datei auf rund 4 MiB. Die freien Reserven schwankten während der weiteren Nutzung.

## Aktivierung der getrennten Codex-Ablage vom 10. Dezember 2026

- Die geprüften Startdateien und das Testimage wurden in der aktiven Installation übernommen. `dcodex --version` meldete Codex `0.171.0`, `docode --version` OpenCode `2.4.1`. Zum Wechselzeitpunkt liefen keine Container des bisherigen Agenten-Images.
- Ein netzloser Start des installierten Codex meldete null Docker-Sitzungen. Seine wirksame Konfiguration verwendete getrennte SQLite- und Protokollpfade sowie deaktivierte automatische Memory-Erzeugung. `state_5.sqlite` und `logs_2.sqlite` wurden im Volume `docker-agents_codex-home` bestätigt. Die nativen Sitzungsdaten wurden bei der Umstellung weder migriert noch repariert.
- Die bisherigen Installationsdateien und ihre Prüfsummen wurden separat gesichert.

## Getrennte Codex-Sitzungen vom 10. Dezember 2026

- Ein separates Testimage mit Codex `0.171.0`, OpenCode `2.4.1` und dem neuen Einstiegsskript bestand zwei netzlose Codex-Starts im selben Testvolume. Der zweite Container konnte die künstliche Docker-Sitzung fortsetzen und sah keine native Testsitzung. SQLite für Zustand und Verlauf sowie die SQLite-Protokolldatenbank lagen im Volume. Die simulierten Mac-Datenbanken und Sitzungsdateien behielten ihre SHA-256-Prüfsummen, obwohl die gemeinsame Testkonfiguration Mac-Pfade für `sqlite_home` und `log_dir` vorgab.
- Der zweite Container las die gespeicherten Theme- und Animationseinstellungen, einen gemeinsamen Skill und die gemeinsame Memory-Zusammenfassung. Die wirksame Konfiguration hatte die automatische Memory-Erzeugung im Container deaktiviert. Der getestete OpenAI-Plugin-Katalog und sein Plugin-Eintrag waren mit dem Docker-Pfad in der effektiven Konfiguration vorhanden. Eine Testschreiboperation am MCP-Dateimount war im zweiten Container und auf dem Mac sichtbar. Die automatische Token-Erneuerung mit einem Anbieter war nicht Teil des Tests.
- Alle 60 Python-Tests, sieben Node-Konfigurationstests und die Shell-Syntaxprüfung bestanden. Die isolierten Prüfungen für beide CLIs, den Installer, lokale MCP-Server und zwei Chromium-Browser waren erfolgreich. Die Docker-Integration bestätigte vier UID-/GID-Kombinationen sowie einen OpenCode-Start mit verschachteltem Compose-Projekt in einem Pfad mit Leerzeichen und Umlauten.
- Die Prüfung verwendete temporäre Testdaten und ein separates Image. Die aktive Installation und der persönliche Codex-Bestand wurden für diese Änderung nicht umgestellt.

## Erneute Diagnose der Codex-Sitzungsdatenbanken vom 10. Dezember 2026

- Der Vorbereitungslauf vom Abend des 8. Dezember UTC hat eine Rohsicherung erzeugt, deren vier Dateien weiterhin mit den SHA-256-Prüfsummen des Manifests übereinstimmen. Das Ablaufprotokoll steht auf `prepared`, der Bericht auf `blocked`. Für `state_5.sqlite` prüfte das Werkzeug nach `REINDEX` identische Tabelleninhalte. Die aktuelle Diagnosekopie einschließlich WAL enthält inzwischen zusätzliche Sitzungen und weist weiterhin zwei fehlende Indexeinträge auf. Der damalige Kandidat darf die aktuelle Datenbank deshalb nicht ersetzen.
- Die Hauptdatei `thread_history_1.sqlite` entspricht bytegenau der gesicherten Hauptdatei. Die Sicherung zeigt Strukturfehler im Tabellenbaum `thread_items` sowie in einem Index. Eine vollständige Abfrage von `thread_history_projection_state` bricht mit `SQLITE_CORRUPT` ab. Die SQLite-Rettung besteht zwar den Integritätstest, enthält aber 865 nicht zugeordnete Datensätze in `lost_and_found` und zwei Einträge mit unpassenden Datentypen für den Fortschritt der Verlaufsübernahme. Das Werkzeug sperrte die Übernahme wegen des fehlenden vollständigen Inhaltsnachweises (`source_unreadable`). [Grenzen der SQLite-Rettung](https://www.sqlite.org/recovery.html)
- Die aktuelle Diagnosekopie der Zustandsdatenbank meldet Backfill-Status `complete`. Die untersuchte Codex-Protokolldatenbank enthält 343 Fehlermeldungen zur Übernahme von Sitzungsverläufen und 343 Meldungen mit `database disk image is malformed`, jeweils zuletzt am 9. Dezember um 17:13 Uhr MEZ. Wie die Datenbank beschädigt wurde und ob der frühere Startabbruch mit Backfill-Status `running` noch auftritt, ist offen.
- Zu allen Sitzungen der aktuellen Zustandskopie gibt es passende JSONL-Dateien mit übereinstimmender Sitzungskennung. Für alle Sitzungen mit Eintrag in der geretteten Fortschrittstabelle ließen sich sämtliche JSONL-Zeilen lesen und als JSON auswerten. Das belegt die Verfügbarkeit dieser Dateien und noch keinen vollständigen Wiederaufbau des persönlichen Verlaufs.
- Mit Codex `0.174.0` und einer künstlichen Sitzung baut `thread/resume` nach dem Beiseitelegen der Test-Verlaufsdatenbank einen Gesprächsschritt, zwei Verlaufseinträge und den Fortschrittseintrag aus JSONL erneut auf. Die Antwort enthält den gespeicherten Assistententext. `thread/read`, `thread/turns/list` und ein erneuter `migrate-rollouts`-Aufruf bauen dieselbe Sitzung im Test nicht wieder auf. Der Versuch verwendete ein temporäres Codex-Verzeichnis ohne persönliche Daten oder Zugangsdaten. Alle 60 Python-Tests bestanden. Die aktiven Originaldateien wurden für diese Diagnose nicht mit SQLite geöffnet oder durch das Wartungswerkzeug geändert.

## SQLite-Vorprüfung im Terminal vom 9. Dezember 2026

- Ein Test mit Pseudoterminal und temporären Datenbanken reproduzierte den Abbruch von `prepare`: `/usr/bin/sqlite3` 3.43.2 schrieb beim Laden von `/dev/null` einen Hinweis auf die Fehlerausgabe. Nach dem Wechsel in den Stapelbetrieb bestand die Vorprüfung im Terminal. Alle 60 Python-Tests bestanden. Der Test simuliert Prozess- und Docker-Zustände. Die persönliche Wiederherstellung bleibt offen.

## SSH-Schlüsselpaar vom 30. November 2026

- `bash tests/test_installation.sh` bestätigt mit temporärem Home die Erzeugung eines Ed25519-Schlüssels ohne Passphrase, die Dateirechte, die Wiederverwendung des Schlüssels und die Wiederherstellung der öffentlichen Datei. Unlesbare, widersprüchliche und unvollständige Schlüssel sowie eine symbolisch verknüpfte SSH-Ablage werden abgewiesen. Zwei gleichzeitig gestartete Installationsprozesse verwenden dasselbe Schlüsselpaar. Bei dieser Parallelprüfung ist die MCP-Erzeugung ersetzt, da sie bei gleichzeitigen vollständigen Installationen dieselben temporären Dateien verwenden kann.
- `bash tests/test_settings_integration.sh` bestätigt in zwei netzlosen Compose-Containern unter der Operator-UID den lesbaren Schlüssel am OpenSSH-Standardpfad und den Erhalt eines Testeintrags in `known_hosts`. Das simulierte native SSH-Verzeichnis bleibt unverändert. Die Anmeldung an einem externen Server wurde nicht geprüft.
- Alle 59 Python-Tests und die Shell-Syntaxprüfung bestanden. `tests/test_integration.sh` bestand mit temporärem Home und eigenen Testvolumes für den Compose-Aufruf. Geprüft sind vier UID-/GID-Kombinationen und der Start eines untergeordneten Compose-Projekts aus dem Agentencontainer.
- `./install.sh` hat das Schlüsselpaar in der lokalen Installation angelegt. Verzeichnismodus `0700`, Schlüsselmodus `0600`, Übereinstimmung des Schlüsselpaars und der installierten Startdateien sowie die unveränderte ID von `docker-agents:local` sind geprüft.

## Manueller Aktualisierungsaufruf vom 27. November 2026

- Alle 59 Python-Tests und die Shell-Syntaxprüfung bestanden. Der Wrapper-Test mit simuliertem `launchctl` bestätigt den Aufruf des macOS-Benutzerauftrags, den Hinweis auf die Statusdatei, die Weitergabe von Startfehlern und die unveränderte Weitergabe anderer Argumente. Nach dem Austausch des installierten Wrappers wurde auch `/usr/local/bin/dcodex --update` mit simuliertem `launchctl` geprüft. Der echte Updateauftrag wurde dafür nicht gestartet.

## Hintergrundaktualisierung vom 25. November 2026

- Der installierte macOS-Benutzerauftrag `local.docker-agents.update` startete bei der Registrierung. `launchctl print` bestätigt das Intervall von 21 600 Sekunden. Der Startpfad der Agenten bleibt unabhängig vom Auftrag.
- 58 Python-Tests bestanden. Ein zusätzlicher Docker-Test mit eigenen Image-Namen, zwei lokalen Versionsantworten und den echten CLIs bestätigte den Wechsel für neue Container, die alte Version im laufenden Container und das Rückfall-Image. Ein weiterer Lauf mit identischen Versionen übersprang den Build. Die Installerprüfung mit temporärem HOME bestand.
- Der erste echte Lauf baute den Kandidaten für Codex 0.172.0 und OpenCode 2.4.1. Seine Prüfung scheiterte am vollen Docker-Dateisystem. Das aktive Image mit Codex 0.171.0 und OpenCode 2.4.1 blieb verfügbar. Der verworfene Kandidat und seine neu erzeugten Buildschichten wurden gezielt entfernt. Beim zweiten Lauf meldete die Speicherprüfung vor dem Build 1220 MiB frei bei 1471 MiB installierten CLI-Paketen. Der nächste automatische Versuch erfolgt beim nächsten Prüftermin. Den jeweils letzten Stand enthält die installierte Datei `update-status.txt`.

## Agentenupdate vom 24. November 2026

- Die npm-Registry bestätigt Codex `0.171.0` und OpenCode `2.4.1` als neueste stabile Versionen. OpenCode 2 verwendet das Paket `@opencode/cli`; der bisherige Name `opencode-ai` liefert weiterhin OpenCode 1. Quellen: [Codex-Paket](https://registry.npmjs.org/@openai/codex/latest), [OpenCode-2-Paket](https://registry.npmjs.org/@opencode/cli/latest) und [offizielle Installationsanleitung](https://opencode.ai/docs/).
- Das Image ist mit den bestehenden Basisimage-Digests und unveränderten MCP-Paketversionen neu gebaut. Der Container-Einstieg ergänzt `--standalone` nur bei unterstützten lokalen OpenCode-2-Aufrufen und berücksichtigt ein ausdrücklich angegebenes `--server` vor oder hinter dem Unterbefehl. `run` und die Hauptoberfläche behalten `--auto`; `mini` unterstützt diese Option nicht. Optionswerte und Nutzdaten hinter `--` bleiben erhalten.
- Alle 53 Python-Tests bestehen, einschließlich erweiterter Fälle für OpenCode-2-Verwaltungsbefehle, private Server, explizite Server, Optionswerte und Argumentgrenzen. Sieben Node-Konfigurationstests, Offline-MCP-Starts und zwei getrennte Chromium-Browser bestehen. Codex speichert Einstellungen über seine öffentliche Schnittstelle und lädt sie in einem neuen Container; der Installer besteht zweimal mit temporärem HOME ohne Netzwerk.
- `tests/test_agent_cli.sh` startet beide echten CLIs mit Testkonfigurationen ohne Netzwerk und ohne Docker-Socket. OpenCode 2 liest die erzeugte Konfiguration im bisherigen Format, legt eine neue Testdatenbank an und liefert eine leere Sitzungsliste. Der Status des gemeinsamen Hintergrunddienstes bleibt unverändert. Codex meldet für sein Test-HOME unter `/tmp` eine Warnung zu dort nicht angelegten Hilfsprogrammen; Versionsprüfung und Test enden erfolgreich.
- Die installierten Befehle `dcodex --version` und `docode --version` bestätigen Codex `0.171.0` und OpenCode `2.4.1`. Natives Codex war bereits aktuell; natives OpenCode wurde im aktiven Node-22-Verzeichnis über npm installiert. Die bisherige Homebrew-Version `1.19.5` bleibt vorhanden. Die Docker-Integration bestätigt unveränderte Besitzrechte, vier UID-/GID-Kombinationen, Docker-Zugriff und ein verschachteltes Compose-Projekt mit Leerzeichen und Umlauten im Pfad.
- Vor der Installation wurden die bestehende Installation, die OpenCode-Verzeichnisse und die native Codex-Konfiguration gesichert und per SHA-256 verglichen.
- Der zunächst volle Docker-Speicher verursachte ungültige apt-Signaturen und danach einen ausdrücklichen Platzfehler. Ungenutzter Build-Cache, unbenannte ungenutzte Images und nach Freigabe die älteren Agenten-Prüfimages wurden entfernt; Container und Volumes blieben erhalten. Danach war der Build erfolgreich.
- Die native OpenCode-Konfiguration und alle drei persönlichen OpenCode-Datenbankdateien stimmen nach dem Update mit der Sicherung überein. Die Codex-Konfiguration unterscheidet sich nach der Prüfung im Feld `model` von der Sicherung; der Wert wurde nicht zurückgesetzt. Es laufen weiterhin native Codex-Prozesse; deren Datenbanken wurden nicht gesichert, repariert oder durch eine persönliche Startprüfung geöffnet. Die unabhängige Codeprüfung fand ausschließlich den anschließend behobenen Fall `--server` hinter Unterbefehlen.
- Persönliche Sitzungsfortsetzung, optische Abnahme, Anbieteranmeldungen und OpenCode-1-Plugin-Migration sind mit diesen Versionen nicht abgenommen. Die native JSON-Konfiguration referenziert keine Plugins; lokale Plugins wurden nicht portiert. Die isolierten Tests sind keine Abnahme mit dem persönlichen Datenbestand.

## Separates Wiederherstellungswerkzeug vom 15. November 2026

- Das Wartungswerkzeug wird aus dem Quellprojekt gestartet und nicht installiert. `prepare` prüft Zugriffe, sichert beide Datenbanken einschließlich Begleitdateien und versucht Reparaturen ausschließlich an Kopien. `apply` und `rollback` sind getrennte ausdrückliche Aufrufe.
- Alle 53 Python-Tests einschließlich 46 neuer isolierter Prüfungen bestanden mit Python-SQLite 3.41.2 und der macOS-SQLite-CLI 3.43.2. Nachgewiesen sind Reparatur fehlender Indexeinträge durch `REINDEX`, separate Rettung eines strukturell defekten Indexes mit `.recover`, Einbeziehung von WAL-Daten und Sperre bei nicht vollständig lesbaren Tabellen oder abweichenden Migrationsdaten.
- Geprüft sind unveränderte Originale bei Vorbereitung und Ablehnung, private Sicherungen, Prüfsummenabweichungen, simulierte laufende Prozesse und Docker-Mounts, fehlende Werkzeuge, nicht erreichbares Docker, Wiederholungen sowie Rücknahme nach Unterbrechungen an jedem Austauschschritt und während der Rücknahme. Neue Daten nach einer Übernahme verhindern deren Überschreiben durch die Rücknahme.
- Der Installer-Test installiert zweimal mit temporärem HOME im netzlosen Container und bestätigt die zusätzliche Dokumentationskopie sowie das Fehlen von `tools/` in der Installation. Shell- und Python-Syntax, Dateizeilengrenzen und lokale Markdown-Verweise sind geprüft. Gitleaks v8.30.1 meldet beim schreibgeschützten Verzeichnisscan ohne Netzwerk keine Geheimnisfunde; verwendet wurde das unten bereits dokumentierte Prüfimage.
- Die unabhängige Abschlussprüfung von Rohsicherung, Inhaltsvergleich, Begleitdateien und Rücknahme ergab keine konkreten Codebefunde. Die anschließend übersetzte Kommandohilfe und ihre Fehlermeldung sind durch einen zusätzlichen Test abgedeckt.
- Es wurde kein Wiederherstellungsaufruf gegen den persönlichen Datenbestand ausgeführt. Die Tests verwenden temporäre Verzeichnisse und lokale Testdaten; Prozess- und Containerprüfungen sind simuliert. Persönliche Startfähigkeit, Sitzungsfortsetzung, Verhalten bei Stromausfall und tatsächliche Reparierbarkeit der vorhandenen Verlaufsdatenbank bleiben offen. Die aktive Installation, Images und Agentenversionen wurden nicht geändert.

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
