# MCP-Zugänge

Die Datei `.env` im Installationsklon ist die gemeinsame Schlüsselquelle für alle Projekte. Je Zeile einen Namen und Wert eintragen. Werte mit Leerzeichen oder einem Rautezeichen in einfache Anführungszeichen setzen. Keine Shell-Befehle einsetzen. Die Datei wird mit Node.js als dotenv-Datei gelesen. Die Compose-Konfiguration des Agenten lädt keine .env aus dem Entwicklungsprojekt.

| Dienst | Einstellung |
| --- | --- |
| Chrome DevTools | Immer aktiv, Chromium mit temporärem Profil und ohne Browser-Sandbox |
| Stitch | `STITCH_API_KEY` für den lokalen Stitch-Proxy |
| Context7 | `CONTEXT7_API_KEY` |
| GitLab | `GITLAB_PERSONAL_ACCESS_TOKEN` und optional `GITLAB_API_URL` für eine eigene HTTPS-API |
| Linear | `LINEAR_API_KEY` als Bearer-Token für [Linear MCP](https://linear.app/docs/mcp) |

Ein leerer Schlüssel lässt den jeweiligen Dienst aus. Ein ungültiger Schlüssel kann erst beim Anbieter auffallen. Bei gesetztem GitLab-Token muss die API-Adresse HTTPS verwenden und darf keine eingebetteten Anmeldedaten enthalten. Nur vertrauenswürdige Endpunkte angeben.

Der Wrapper setzt die Dateirechte auf 0600. Die Datei ist in Git ignoriert und vom Imagebau ausgeschlossen. Der Agent erhält sie schreibgeschützt als /run/mcp.env. Der Generator schreibt zur Laufzeit eine private JSON-Datei mit den Serverdefinitionen. OpenCode erhält über OPENCODE_CONFIG deren Pfad. Lokale MCP-Prozesse erhalten ihre jeweiligen Schlüssel als Prozessumgebung. Die Schlüssel stehen dem Agenten im Container zur Verfügung. Niemals Konfigurationsausgaben oder die private Datei veröffentlichen.

Modellanbieter separat je Projekt mit `docode auth login` einrichten. Die Anmeldung verbleibt in der OpenCode-Datenbank. Schlüsseländerungen in der .env erfordern einen neuen Containerstart.
