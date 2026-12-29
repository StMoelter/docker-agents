# OpenCode auf dem Mac mit Docker und Tailscale

Mit diesem Branch steuerst du OpenCode auf einem zweiten Mac über OpenCode Mobile. Der Mac benötigt Git zum Klonen und ein laufendes Docker Desktop mit Compose. OpenCode, die MCP-Werkzeuge und Tailscale laufen in Containern. Die Variante mit Codex und nativer Mac-Konfiguration findest du auf [main](https://github.com/StMoelter/docker-agents/tree/main).

## Einrichten

Als normaler Benutzer ohne sudo in einem Verzeichnis außerhalb deiner Entwicklungsprojekte ausführen.

```sh
git clone --branch feat/opencode-standalone --single-branch https://github.com/StMoelter/docker-agents.git
cd docker-agents
cp .env.example .env
chmod 600 .env
nano .env
./install.sh
export PATH="$HOME/.local/bin:$PATH"
command -v docode
```

Der letzte Befehl sollte den Pfad unter deinem persönlichen `~/.local/bin` zeigen. Damit neue Terminals ihn ebenfalls finden, die Zeile `export PATH="$HOME/.local/bin:$PATH"` bei Bedarf einmal in `~/.zshrc` ergänzen. Den Klon behalten. Der Start liest die [.env mit deinen MCP-Schlüsseln](docs/mcp.md) dort bei jedem Aufruf. Du kannst alle Schlüssel zunächst leer lassen.

## Ein Projekt verbinden

Im gewünschten Projektverzeichnis einmal beim Modellanbieter anmelden. Nutze eine Methode, die im Container funktioniert, etwa die Eingabe eines API-Schlüssels oder einen Gerätecode, sofern der Anbieter ihn anbietet. Ein Browser-Callback an localhost auf dem Mac erreicht den Container nicht.

```sh
cd /pfad/zum/projekt
docode auth login
docode --tailscale
```

1. In der [Tailscale-DNS-Verwaltung](https://console.tailscale.com/admin/dns) MagicDNS und HTTPS-Zertifikate aktivieren. Bei der Zertifikatsausstellung werden Geräte- und Tailnet-Domain öffentlich protokolliert.
2. Auf dem Handy Tailscale mit demselben Tailnet verbinden. Die Zugriffsregeln müssen TCP-Port 443 zum Projektgerät erlauben.
3. Beim ersten Start von `docode --tailscale` den angezeigten Anmeldelink im Browser öffnen und das Gerät autorisieren. Bei bereits aktivierter Anmeldung entfällt dieser Schritt.
4. Den QR-Code mit [OpenCode Mobile](https://opencode.ai/mobile) scannen. Eine Sitzung öffnen und das Modell auswählen. Beim ersten HTTPS-Aufruf kann die Zertifikatsausstellung etwas dauern.

Das Terminal geöffnet und den Mac wach halten. Strg+C beendet den mobilen Dienst. Beim nächsten Start im selben Verzeichnis genügt `docode --tailscale`. Den neuen QR-Code scannen. Für jedes andere Verzeichnis die Anbieteranmeldung und Tailscale-Kopplung separat durchführen. Mit `docode` kannst du OpenCode auch direkt im Terminal starten.

**Zugriffsschutz** – Nur vertraute Projekte und Geräte verwenden. Kopplungscodes und Anmeldelinks geheim halten. Der Agent hat Schreibzugriff auf das Projekt und über den Docker-Socket weitreichenden Zugriff auf den Mac. Der Container schützt den Mac nicht vor Agentenbefehlen.

## Skills und Agenten

Das Image enthält die fünf Skills `implement-ticket`, `refinement`, `goal-to-linear-backlog`, `archify` und `typesafe-ai` sowie elf Superpowers-Skills. Für ein Pflegepraxis-Ticket den Hauptagenten `implement-ticket` auswählen und den Auftrag mit Ticketnummer erteilen. Die neun weiteren Rollen sind Unteragenten. Die globalen Review-Regeln gelten auch im Container. Projektbezogene Skills können weiterhin unter `.opencode/skills` liegen.

Für die erste Modellauswahl ist `deepseek/deepseek-flash` mit Variante `high` hinterlegt. Die Agenten verwenden eigene Vorgaben für `subq` und `opencode-go`. Die benötigten Anbieter im Projekt mit `docode auth login` anmelden. Bei fehlendem Zugang zu einem Modell kann die betreffende Rolle nicht arbeiten. Die MCP-Schlüssel ersetzen diese Anmeldung nicht.

Bei einem Update im Klon `git pull --ff-only && ./install.sh` ausführen. Anschließend den bisherigen Server im ursprünglichen Terminal mit Strg+C beenden, im Projekt `docode --tailscale` neu starten und das Handy neu koppeln. Das Profil gehört zum Image. Ein reines Wrapper-Update genügt dafür nicht.

## Vom zweiten Terminal aus mitarbeiten

Das Terminal mit `docode --tailscale` geöffnet lassen. Auf demselben Mac im gleichen Projektverzeichnis ein zweites Terminal öffnen und einen der folgenden Befehle wählen.

```sh
docode --attach --continue
docode --attach
docode --attach --session SESSION_ID
```

`--continue` öffnet die zuletzt verwendete Sitzung. Bei mehreren Sitzungen mit `docode --attach` über `/sessions` die Sitzung vom Handy auswählen oder ihre ID mit `--session` angeben. Die zusätzliche Oberfläche läuft mit `--auto`. Wenn du sie beendest, bleibt der mobile Dienst aktiv.

Bei einer bestehenden Standalone-Installation lässt sich diese Funktion während des laufenden Betriebs nachrüsten. Im Klon von docker-agents ausführen.

```sh
git pull --ff-only
./install.sh --wrapper-only
```

Danach ins ursprüngliche Projektverzeichnis wechseln. Der laufende Server braucht weder einen Imagewechsel noch eine neue Kopplung.

## Wartung

Für Updates im Klon `git pull --ff-only` und `./install.sh` ausführen. Änderungen der Schlüssel greifen schon beim nächsten Start. Laufende Sitzungen vorher regulär beenden, falls sie neue Einstellungen übernehmen sollen. Es gibt keinen automatischen Updateauftrag.

Zum Entfernen den eigenen Link `~/.local/bin/docode` und die Installation `~/.local/share/docode-standalone` nach Prüfung löschen. Private .env und Projektvolumes separat behandeln. Das Löschen der Volumes entfernt Sitzungen, Anmeldungen und Geräteidentitäten. Es gibt keine automatische Sicherung.

## Entwicklung

```sh
for f in agent-wrapper install.sh entrypoint.sh tests/*.sh; do bash -n "$f" || exit; done
bash tests/test_installation.sh
python3 -B tests/test_mobile.py
docker build -t docker-agents-opencode:standalone .
python3 -B tests/test_attach.py
bash tests/test_compose.sh
bash tests/test_runtime.sh
bash tests/test_profile.sh
bash tests/test_tailscale.sh
```

Python wird nur für die Pseudoterminaltests benötigt. Details stehen in [Architektur](docs/architecture.md) und [Prüfnachweisen](docs/verification.md).

## Lizenz und KI-Hinweis

StMoelter veröffentlicht die mit OpenAI-Modellen erstellten Projektdateien unter der [MIT-Lizenz](LICENSE). Für Images, Programme, übernommene Skills und npm-Abhängigkeiten gelten die jeweiligen Lizenzen. Die Lizenztexte für Archify und Superpowers liegen in den jeweiligen Quellarchiven, der für TypeSafe AI im Skill-Verzeichnis.
