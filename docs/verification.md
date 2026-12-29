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
