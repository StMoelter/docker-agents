# Arbeitsregeln für Docker-Agenten

## Verantwortung und Ablagen

Dieses Repository verwaltet die persönliche Docker-Umgebung für Codex und OpenCode. Es ist unabhängig von Entwicklungsprojekten, die mit den Agenten bearbeitet werden.

- Änderungen an Quellcode, Tests und Dokumentation erfolgen im Repository. `~/.local/share/docker-agents` enthält die installierte Kopie; Änderungen dort werden nicht zur maßgeblichen Quelle.
- `README.md` beschreibt Entwicklung, Installation und Bedienung. `docs/architecture.md` erklärt Aufbau und Datenablagen, `docs/mcp.md` die MCP-Konfiguration und `docs/verification.md` datierte Prüfnachweise und offene Grenzen.
- Aktualisiere betroffene Dokumentation im selben Change. Beschreibe ausschließlich nachgewiesenes Verhalten und unterscheide aktuelle Nachweise von historischen Ergebnissen.
- Arbeitsartefakte müssen ohne Kenntnis einer Unterhaltung verständlich sein. Allgemeine Regeln gehören hierher; konkrete Fehler, Entscheidungen und Prüfergebnisse in die zuständige Dokumentation.

## Sprache und Umfang

- Kommunikation, Dokumentation und menschenlesbare Meldungen sind Deutsch. Technische Bezeichner, Befehle, JSON-Schlüssel und Tests bleiben Englisch.
- Schreibe präzise und knapp. Jeder Markdown-Fließtextabsatz und Listeneintrag steht in einer physischen Zeile; Tabellen und Codeblöcke behalten ihre Struktur.
- Halte Änderungen klein, gezielt und testbar. Vermeide zusätzliche Abstraktionen, Konfiguration oder Abhängigkeiten ohne aktuellen Bedarf und ändere benachbarten Code nicht beiläufig.
- Neue oder veränderte Logik benötigt deterministische Tests für beobachtbares Verhalten. Nutze vorhandene Bibliotheken und Werkzeuge für Standardaufgaben.
- `AGENTS.md` bleibt unter 200 Zeilen; Code- und Dokumentationsdateien bleiben jeweils unter 300 Zeilen und werden nach Verantwortung gegliedert.

## Laufzeit und Sicherheit

- Erhalte die Trennung zwischen Quellprojekt, Installation, privaten Agentendaten und Docker-Volumes. Private Konfigurationen, Zugangsdaten, Sitzungen, Datenbanken und Sicherungen werden weder übernommen noch versioniert oder in das Image gebaut.
- Gib keine Zugangsdaten in Ausgaben, Logs, Testberichten oder Screenshots aus. Verwende lokale Testdaten und keine echten Anbieterzugriffe für automatische Tests.
- Docker Compose bleibt die lokale Orchestrierung. Bestehende UID-/GID-Behandlung, Argumentgrenzen, Signalweitergabe und Exitcodes müssen erhalten bleiben.
- Die Agenten verfügen bewusst über den Docker-Socket und weitreichende Rechte. Ändere diese Grenze nicht beiläufig und stelle den Container nicht als belastbare Host-Isolation dar.
- Beende keine laufenden Agenten ohne ausdrücklichen Auftrag. Datenbankreparaturen erfolgen erst nach gesondertem ausdrücklichem Startsignal, geprüfter Sicherung und beendetem Zugriff aller betroffenen Programme.
- Führe für Dokumentations- oder Ablageänderungen keine Neuinstallation, Imagewechsel oder Datenbankmigration aus, sofern sie nicht ausdrücklich zum Auftrag gehören.

## Prüfung und Git

- Nutze die in `README.md` beschriebenen Prüfungen passend zur Änderung. Installerprüfungen verwenden ein temporäres HOME und Testkonfigurationen; die aktive Installation bleibt dabei unverändert.
- Dokumentiere ausgeführte Prüfungen, Ergebnisse und verbleibende Grenzen. Erfolgreiche isolierte Tests sind keine Abnahme mit dem persönlichen Datenbestand.
- Prüfe vor Commits den tatsächlichen Diff sowie den gesamten vorgesehenen Dateiinhalt auf Geheimnisse. Commits bleiben atomar und beschreiben die Änderung konkret.
- Veröffentlichungen und neue Remotes benötigen einen entsprechenden Auftrag. Ein lokaler Erstcommit ist Teil der Einrichtung dieses Repositorys.
