# Prüfstand vom 29. Dezember 2026

Die Prüfungen gelten für den eigenständigen OpenCode-Branch. Sie verwenden ausschließlich Testdaten. Die persönliche Installation wurde nicht ersetzt.

| Prüfung | Ergebnis |
| --- | --- |
| Shellsyntax und test_installation.sh | Bestanden mit temporärem HOME, simuliertem Docker, erneuter Installation, Projektwechsel und Argument mit Leerzeichen |
| test_mobile.py | Bestanden im Pseudoterminal mit simulierten Docker-Aufrufen, SIGTERM und Bereinigung nach Aufruf-ID |
| Imagebau | Erfolgreich mit OpenCode 2.6.4 |
| test_compose.sh | Installierter Wrapper mit Docker Compose, Testdatei statt Socket und deaktiviertem Netzwerk startete Versionsabfrage und Sitzungsliste |
| test_runtime.sh | Drei MCP-Tests, Schlüsselwechsel, Operator-UID, private Datei, getrennte Volumes, synthetische Sitzungs- und Anmeldezeilen sowie mobiler Dienst mit Testadresse und Exitcode 130 nach SIGINT bestanden |
| test_tailscale.sh | Tailscale v1.98.4 erreichte offline NeedsLogin. Doppelstart wurde abgewiesen. Volumemarker überdauerte den Neustart. Netzwerk-Namespace, lokale HTTP-Antwort und Kopplung mit Testadresse bei deaktiviertem OpenTunnel geprüft |

Ein separater Offline-Aufruf von OpenCode mit einer synthetischen MCP-Definition bestätigte das Einlesen über OPENCODE_CONFIG. Der Zustandstest kontrolliert ausschließlich die Persistenz von Testzeilen in einer temporären Datenbank. Die Tests verwenden keine persönlichen Zugangsdaten.

## Offene Abnahme

Auf dem Ziel-Mac einen frischen Klon einrichten, den Anbieter anmelden und eine Sitzung anlegen. Mit dem Handy im Tailnet koppeln, eine Anfrage stellen und die konfigurierten MCP-Dienste einzeln prüfen. Nach Strg+C erneut starten und Anmeldung, Sitzung, Modellauswahl und Geräteidentität kontrollieren. Die echte HTTPS-Zertifikatsausstellung, der Zugriff über Mobilfunk, die Erneuerung von Anbieterzugängen und die Arbeit mit persönlichen Daten wurden hier nicht geprüft.

## Nachträgliche Verbindung am 29. Dezember 2026

Der Test `python3 -B tests/test_attach.py` öffnete mit `--attach --continue` die OpenCode-Oberfläche über ein Pseudoterminal im bereits laufenden, netzlosen Testcontainer mit OpenCode 2.6.4. Nach dem Beenden der Oberfläche war der Dienst auf Port 4096 erreichbar und die Prüfsumme seiner Statusdatei unverändert. Ohne Server, bei mehreren passenden Servern und bei widersprüchlichen Optionen brach der Wrapper ab. Die Auswahl einer echten Handy-Sitzung wurde nicht geprüft.

Shellsyntax, Installer-Test und der Pseudoterminaltest des mobilen Starts bestanden. Der Installer-Test prüfte den Austausch des Wrappers ohne Docker-Aufruf und den unveränderten Inhalt der alten Datei.

## Eingebautes Profil am 29. Dezember 2026

Das Standalone-Image mit OpenCode 2.6.4 wurde neu gebaut. Der netzlose Profiltest fand über `opencode api skill.list` lokal und im mobilen Dienst alle 16 erwarteten Skills. `opencode debug agents` meldete in beiden Fällen die zehn zusätzlichen Agenten mit den vorgegebenen Rollen, Modellen und Varianten. Die Registrierung kann bei der ersten Abfrage noch unvollständig sein. Der Test prüft außerdem die eingebundene globale Regeldatei, die Modellvorgabe und den Git-Helfer mit einem synthetischen Token.

Shellsyntax, Installer, simulierter Mobilstart, Compose, MCP, Laufzeit, Tailscale und Attach bestanden mit Testdaten. Die Laufzeitprüfung behielt eine vorhandene Modelldatei bei. Beim ersten Durchlauf traf das Testsignal bereits vor dem Ende der Kopplung ein. Nach einem zweiten Signal endete der Testdienst. Der angepasste Test wartet mit Zeitlimit auf den Überwachungsprozess und bestand anschließend ohne Eingriff.

Offen bleiben die Verfügbarkeit der Modelle beim jeweiligen Anbieter, die Ausführung der einzelnen Skill-Workflows, echte GitLab- und Linear-Zugriffe und die Anzeige auf dem Handy am Ziel-Mac.
