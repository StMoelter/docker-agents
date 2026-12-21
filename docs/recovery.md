# Codex-Datenbanken separat wiederherstellen

Das Repository enthält ein Wartungswerkzeug für `state_5.sqlite` und `thread_history_1.sqlite`. Es läuft auf dem Mac außerhalb von Codex und verändert weder Installation noch Image oder Agentenversion. Eine Installation des Werkzeugs ist nicht erforderlich. Die Reparatur des persönlichen Datenbestands ist erst nach dessen gesonderter Abnahme nachgewiesen; isolierte Tests ersetzen sie nicht.

## Voraussetzungen und Startsignal

Alle nativen Codex-Sitzungen, Codex-App-Hintergrundprozesse und Container mit Zugriff auf das Codex-Verzeichnis geordnet beenden. Das betrifft auch die Sitzung, die das Werkzeug vorbereitet hat. Während des gesamten Ablaufs keine dieser Anwendungen neu starten. Andere Programme mit geöffneten Datenbankdateien ebenfalls schließen. Das Werkzeug beendet selbst keine Programme.

Ein separates Mac-Terminal verwenden, ohne `sudo`. Benötigt werden Python 3 mit SQLite ab 3.37, `ps`, `lsof`, Docker CLI und SQLite CLI mit `.recover`. Auf dem Mac prüft das Werkzeug Version und Verfügbarkeit von `.recover` mit `/usr/bin/sqlite3` im Stapelbetrieb, auch beim Aufruf aus einem interaktiven Terminal. Docker Desktop muss für die vollständige Containerprüfung erreichbar sein; ein nicht prüfbarer Docker-Zustand führt zum Abbruch. Der gewählte Docker-Endpunkt muss ein lokaler Unix-Socket sein. Die Auswahl folgt `DOCKER_HOST`, danach `DOCKER_CONTEXT`, danach dem gespeicherten Kontext.

Die folgenden Befehle gelten für das Standardverzeichnis `~/.codex`, sofern `CODEX_HOME` nicht gesetzt ist. Für ein anderes Datenverzeichnis vor dem Unterbefehl `--codex-home /absoluter/pfad` angeben und denselben Wert bei allen Schritten verwenden. Andere Datenbankversionen werden nicht automatisch migriert.

```sh
cd ~/workspace/docker-agents
python3 -B tools/recover_codex_db.py prepare
```

Der ausdrückliche Aufruf von `prepare` startet Sicherung und Reparaturversuche an Kopien. Die Originaldateien werden dabei ausschließlich gelesen. Das Werkzeug prüft Prozesse, offene Dateien und Docker-Mounts mehrfach. Diese Prüfungen verhindern keinen späteren Start anderer Anwendungen; der Nutzer muss die Programme bis zum Abschluss geschlossen halten.

## Sicherung, Bericht und Übernahme

`prepare` gibt die neue Ablage unter `~/.local/share/docker-agents-backups/codex-db-<UTC>-<Zufallsanteil>` aus. Ihr Verzeichnis hat Modus `0700`; die erzeugten Dateien haben Modus `0600`. Das Unterverzeichnis `original` enthält unveränderte Kopien beider Datenbanken einschließlich vorhandener `-wal`, `-shm` und `-journal`-Dateien. Das Manifest hält SHA-256-Prüfsummen, Größen, Dateirechte, Eigentümer sowie Python- und SQLite-Versionen fest. Die geprüfte Rohsicherung wird nicht mit SQLite geöffnet.

`report.json` enthält Integritätsbefunde, Schema- und Inhaltsprüfsummen, Tabellenzählungen und die Entscheidung je Datenbank. Gesprächsinhalte werden nicht ausgegeben. Arbeitskopien und insbesondere `work/**/recovery.sql` sowie `sqlite.log` können dagegen private Sitzungsdaten enthalten; die gesamte Ablage privat halten und nicht versionieren oder ungeprüft weitergeben.

| Ergebnis | Bedeutung |
| --- | --- |
| `unchanged` | Datenbank besteht die Prüfungen und wird nicht ausgetauscht. |
| `repaired` | Kandidat besteht Integritäts-, Fremdschlüssel- und vollständigen Inhaltsvergleich. |
| `blocked` | Vollständigkeit oder Integrität ist nicht nachgewiesen; kein Austausch freigegeben. |

Zunächst wird `REINDEX` versucht. Bleiben Fehler bestehen, erzeugt `.recover --ignore-freelist` eine separate Rettungsdatenbank. Eine erfolgreiche Rettung allein genügt nicht: Schema, Migrationsdaten und alle Tabelleninhalte einschließlich SQLite-Datentypen, Häufigkeiten und vorhandener Zeilenkennungen müssen dem vollständig lesbaren Ausgangsbestand entsprechen. Virtuelle Tabellen werden nicht unterstützt. Bei unlesbaren Ausgangstabellen oder Abweichungen bleiben auch möglicherweise brauchbare Rettungsdaten für eine gesonderte Untersuchung liegen. [SQLite beschreibt die Grenzen der Rettung](https://www.sqlite.org/recovery.html).

Nur wenn beide Datenbanken freigegeben oder gesund sind, ist der Gesamtstatus `ready`. Vor der Übernahme `report.json` ansehen und den ausgegebenen Ablagepfad vollständig einsetzen:

```sh
python3 -B tools/recover_codex_db.py apply --run-dir '/absoluter/pfad/zur/ausgegebenen/ablage'
```

Dieser Aufruf ist das gesonderte Startsignal zum Austausch. Das Werkzeug prüft Sicherung, Kandidaten, Zugriffe und unveränderte Originale erneut. Gesunde Datenbanken bleiben unverändert. Bei reparierten Datenbanken wird die Hauptdatei durch einen eigenständigen Kandidaten ersetzt; zugehörige alte WAL-, SHM- und Journaldateien werden entfernt. Dateirechte und Eigentümer werden erhalten. Die Sicherung bleibt bestehen. Geänderte Originale erfordern eine neue Vorbereitung; frühere Sicherungen werden niemals automatisch eingesetzt.

## Unterbrechung und Rücknahme

Der Austausch mehrerer Dateien ist keine gemeinsame atomare Operation. `journal.json` dokumentiert vor dem ersten Austausch den Ausgangs- und Zielzustand. Nach jedem Fehler oder Abbruch während `apply` vor einem Codex-Start zuerst die Rücknahme mit derselben Ablage ausführen:

```sh
python3 -B tools/recover_codex_db.py rollback --run-dir '/absoluter/pfad/zur/ausgegebenen/ablage'
```

`rollback` stellt den gesicherten Ausgangszustand einschließlich Begleitdateien wieder her; dieser Zustand kann weiterhin beschädigt sein. Es funktioniert auch nach einem unterbrochenen Austausch oder einer unterbrochenen Rücknahme. Unbekannte Änderungen und neue Sitzungsdaten werden nicht überschrieben. Wiederholte abgeschlossene Aufrufe sind bei unveränderten Dateien unschädlich. Eine unterbrochene Übernahme oder Rücknahme sperrt eine neue Vorbereitung desselben Datenverzeichnisses innerhalb der Sicherungsablage.

Exitcode `0` bedeutet erfolgreicher Abschluss des jeweiligen Schritts, `1` verweigerte oder fehlgeschlagene Ausführung, `2` eine abgeschlossene Vorbereitung mit gesperrter Übernahme und `130` einen Tastaturabbruch. Bei Abbruch während `prepare` bleiben die Originale unverändert; unvollständige Ablagen sind nicht übernehmbar. Bei verweigerter Rücknahme die Ablage und aktuellen Daten erhalten und den Fall gesondert untersuchen.

## Persönliche Abnahme und Entwicklung

Nach erfolgreichem `apply` Codex separat starten und eine bekannte alte Sitzung mit `codex resume SESSION_ID` fortsetzen. Die Datenbankprüfungen weisen weder Startfähigkeit noch die Vollständigkeit einer konkreten Unterhaltung nach. Das Werkzeug setzt keinen Backfill-Status zurück und baut keine Verläufe aus JSONL-Dateien neu auf. Ein fortbestehender Startfehler benötigt eine eigene Diagnose.

Codex `0.174.0` stellte in einem isolierten Versuch beim Fortsetzen einer künstlichen Sitzung deren Verlauf aus JSONL wieder her. Für den persönlichen Datenbestand ist dieser Weg noch zu prüfen. Der Prüfstand hält die Diagnose und den Versuch fest. [Prüfstand vom 10. Dezember 2026](verification.md#erneute-diagnose-der-codex-sitzungsdatenbanken-vom-10-dezember-2026)

Vor der persönlichen Abnahme die native und die containerisierte Version prüfen. Eine ältere Version zunächst mit Kopien des Datenbestands testen. Das Werkzeug ändert beide Versionen nicht.

Die automatischen Prüfungen verwenden ausschließlich temporäre Datenverzeichnisse, künstliche Beschädigungen und lokale Testdaten. Prozess- und Docker-Zustände werden in diesen Tests simuliert; die SQLite-Reparaturen laufen mit den echten lokalen SQLite-Werkzeugen. Ausführen:

```sh
python3 -B -m unittest discover -s tests -v
```
