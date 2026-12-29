# Aufbau und Datenablagen

Der Installer baut `docker-agents-opencode:standalone` und kopiert Wrapper und Compose-Dateien nach `~/.local/share/docode-standalone`. Dort verweist `env-path` auf die private Datei im Klon. Bei einem Umzug des Klons erneut installieren. Der Link `~/.local/bin/docode` zeigt auf den installierten Wrapper.

Der Wrapper verwendet den physischen Projektpfad als Arbeitsverzeichnis und schreibbaren Bind-Mount am gleichen absoluten Pfad. Die ersten 24 Hexzeichen seines SHA-256-Hashes bestimmen die Namen für Compose und die Volumes. Ein Unterverzeichnis oder ein verschobenes Projekt erhält dadurch einen anderen Datenbestand. Symlink-Aliasse desselben Verzeichnisses teilen ihn.

| Ablage | Inhalt |
| --- | --- |
| `docode-standalone_home-<Hash>` | Linux-HOME unter /opt/docode mit OpenCode-Datenbank, Sitzungen, Anbieteranmeldungen und Caches |
| `docode-standalone_tailscale-<Hash>` | Geräteidentität und Tailscale-Zustand |
| Temporäres Verzeichnis im Agentencontainer | MCP-Konfiguration und individueller Dienststatus |
| Klon auf dem Mac | Quellcode und private .env |

Der Start nutzt einen lokalen Docker-Unix-Socket. Das Einstiegsskript richtet die Operator-UID, die primäre Gruppe und die Socket-Gruppe ein und gibt root-Rechte ab. Das schreibbare Projekt und der Docker-Socket erlauben weitreichende Änderungen. Der lokale interaktive Aufruf und `run` verwenden den OpenCode-Automatikmodus. Die native Mac-Konfiguration einschließlich SSH-Schlüsseln wird nicht eingebunden.

Für den mobilen Start reserviert der Wrapper einen Tailscale-Container pro Projekt. Nach der Anmeldung prüft ein kurzlebiger netzloser Node-Container den Verbindungsstatus, MagicDNS und die Zertifikatsdomain. Tailscale Serve leitet HTTPS im Tailnet auf 127.0.0.1:4096 im gemeinsamen Netzwerk-Namespace weiter. Compose veröffentlicht keine Hostports. Die Kopplung verwendet die HTTPS-Adresse des Projektgeräts. Docker-Logging ist für beide Dienste ausgeschaltet.

Der Wrapper kennzeichnet die Container mit einer Aufruf-ID. Bei regulärem Ende oder abgefangenen Signalen bereinigt er eigene Container. Nach einem harten Abbruch können Container zurückbleiben. Bei einem blockierten Zweitstart mit `docker ps -a` prüfen, ob der erste Aufruf noch läuft. Keine laufenden Agenten anderer Aufrufe entfernen.

Für `docode --attach` sucht der Wrapper nach laufenden Agenten des Compose-Projekts mit Aufruf-ID und Startkommando `mobile`. Nur bei genau einem Treffer startet er die Oberfläche per `docker exec` mit der Operator-UID und -GID. Sie verwendet das temporäre Konfigurations- und Statusverzeichnis des laufenden Servers. Fehlender oder mehrdeutiger Dienststatus führt zum Abbruch. Der Aufruf übernimmt keine Containerbereinigung.

`./install.sh --wrapper-only` ersetzt das installierte Skript durch Umbenennen einer neuen Datei im selben Verzeichnis. Ein bereits laufender Wrapper kann seine alte Datei bis zum Ende weiterverwenden.

## Eingebautes OpenCode-Profil

Das Verzeichnis `profile` enthält die veröffentlichten Anweisungen, Agentendefinitionen und Skills. Die Archive `archify.tar.gz` und `superpowers.tar.gz` enthalten die jeweiligen lokalen Quellstände einschließlich Lizenzen und Hilfsdateien. Der Export enthält reguläre Dateien mit normalisierten Rechten und Zeitstempeln. Der absolute macOS-Alias für den bereits vorhandenen Skill `subagent-driven-development` wurde ausgelassen.

Docker entpackt die Archive beim Build. Die Inhalte unter `/opt/docker-agents/profile` gehören root und sind schreibgeschützt. Jeder Start verlinkt Skills, Agenten und globale Regeln im temporären OpenCode-Konfigurationsverzeichnis. Die Oberfläche über `--attach` nutzt dasselbe Verzeichnis. So erreichen Änderungen am Image auch bestehende Projektvolumes. Die Startvorgabe für das Modell wird nur bei fehlender Modelldatei ins Projektvolume kopiert. Die Anmeldungen bleiben projektbezogen.

Der Git-Helfer des Skills `implement-ticket` wird pro autorisiertem Git-Aufruf ausgewählt. Er liest den GitLab-Token aus der eingebundenen MCP-Datei und prüft HTTPS, gitlab.com, den genauen Pflegepraxis-Repositorypfad und den Benutzernamen. Er speichert keine Anmeldedaten. Die Git-Konfiguration des Mac bleibt unverändert. Historische GitLab-Nachweise in den Skill-Referenzen gelten nicht als Abnahme dieser Installation.
