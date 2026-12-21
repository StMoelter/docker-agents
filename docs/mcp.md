# Gemeinsame MCP-Server

`dcodex` und `docode` verwenden denselben MCP-Bestand. Die lokalen Serverprogramme sind im Image installiert und benötigen beim Containerstart weder npm-Cache noch Paketdownloads. Die Anbieter und Linear bleiben Netzwerkdienste.

| Server | Installation | Anmeldung |
| --- | --- | --- |
| Chrome DevTools | `chrome-devtools-mcp@1.13.0` und Chromium | Keine MCP-Anmeldung |
| Stitch | `@_davideast/stitch-mcp@0.9.0` | Vorhandener API-Schlüssel |
| Context7 | `@upstash/context7-mcp@4.7.0` | Vorhandener API-Schlüssel |
| GitLab | `@zereight/mcp-gitlab@2.3.26` | Vorhandener Zugriffstoken |
| Linear | Vorhandener entfernter MCP-Endpunkt | OAuth, getrennt je Agent |

Die npm-Abhängigkeiten einschließlich ihrer Unterabhängigkeiten sind durch `mcp/package-lock.json` festgelegt. Die Pakete werden beim Imagebau mit `npm ci` installiert. Chromium und seine Systembibliotheken stammen aus Debian; ihr Paketstand ist nicht durch einen historischen apt-Snapshot fixiert.

## Konfiguration erzeugen

Voraussetzungen sind die vorhandenen nativen Konfigurationen `~/.codex/config.toml` und `~/.config/opencode/opencode.jsonc`. Die fünf Serverdefinitionen werden aus der Codex-Konfiguration übernommen. Die gemeinsame Codex-Konfiguration bleibt schreibbar; allgemeine Einstellungen beider Agenten bleiben erhalten; vorhandene OpenCode-OAuth-Einstellungen für Linear werden beibehalten.

```sh
cd ~/workspace/docker-agents
docker build -t docker-agents:local .
./install.sh
```

Der Installer führt den Konfigurationsgenerator ohne Netzwerk als Operator im neuen Image aus. Er liest die nativen Dateien ausschließlich lesend und schreibt `private/codex.toml` und `private/opencode.json`. Das private Verzeichnis erhält Modus `0700`, beide Dateien `0600`. Diese Dateien enthalten Zugangsdaten und dürfen nicht veröffentlicht werden. Die Build-Positivliste schließt sie vom Imagebau aus.

Codex verwendet die schreibbar eingebundene native `~/.codex/config.toml`. `mcp/codex-overrides.mjs` liest sie bei jedem Start, verwendet den bestehenden Konfigurationsgenerator und übergibt nur die Linux-Anpassungen als `-c`-Optionen. Die TOML-Werte werden mit der vorhandenen Bibliothek `smol-toml` serialisiert. Die Argumente werden über eine private temporäre Datei ohne Shell-Auswertung gelesen; diese wird vor dem Agentenstart entfernt. Nicht verfügbare native MCP-Server und macOS-App-Plugins sind für diesen Aufruf deaktiviert. Persönliche Einstellungen werden weder kopiert noch überschrieben. Die CLI zerlegt Konfigurationspfade an Punkten; betroffene Server- oder Plugin-Namen mit Punkten werden deshalb mit einer allgemeinen Fehlermeldung abgewiesen. Lokale MCP-Befehle verwenden direkt die Programme unter `/opt/docker-agents/mcp/node_modules/.bin`.

Codex übernimmt Änderungen der nativen MCP-Konfiguration und Schlüsselwechsel bei seinem nächsten Start. Die vom Installer erzeugte Datei `private/codex.toml` bleibt eine Prüfkopie und überlagert die gemeinsame Konfiguration nicht. OpenCode verwendet weiterhin `private/opencode.json` als schreibgeschützte Einzeldatei; nach Änderungen seines MCP-Bestands oder gemeinsam verwendeter Schlüssel `./install.sh` erneut ausführen. Schreibende OpenCode-Konfigurationsbefehle nativ ausführen. Modellvorgaben werden bei jedem Start aus der nativen Konfiguration aktualisiert. OpenCode-Anmeldungen auf dem Mac verwalten.

## Anmeldung erhalten

API-Schlüssel und GitLab-Zugriffstoken werden aus der nativen Codex-Konfiguration in die privaten Kopien übernommen. Sie sind nicht Teil des Images. Schlüssel niemals in Befehlsausgaben, Prüfberichten oder Screenshots veröffentlichen.

Codex verwendet im Container ausdrücklich `cli_auth_credentials_store = "file"` und `mcp_oauth_credentials_store = "file"`. Seine Agentenanmeldung liegt in `~/.codex/auth.json`, die MCP-OAuth-Anmeldung in `~/.codex/.credentials.json`. OpenCode 2 übernimmt beim Start die Einträge der nativen Tabelle `credential` in das jeweilige Docker-Volume. Die alten OpenCode-Anmeldedateien sind dort nicht eingebunden. Die separate Prüfung mit `tests/test_mcp_live.sh` verwendet weiterhin die ältere MCP-Datei und belegt keine Anmeldung im neuen Volume.

Eine ausschließlich im macOS-Schlüsselbund gespeicherte Codex-MCP-Anmeldung steht Linux nicht zur Verfügung. Für Linear einmalig auf dem Mac ausführen:

```sh
codex -c 'mcp_oauth_credentials_store="file"' mcp login linear
opencode mcp auth linear
```

Die Freigabe jeweils im Browser abschließen. Die Rückleitung erfolgt an den Mac, nicht an einen Container; zusätzliche Portfreigaben sind nicht nötig. Danach verwenden neue Container dieselben Dateien. Codex und OpenCode behalten getrennte OAuth-Anmeldungen; ihre Token werden nicht ineinander umgewandelt. Beide MCP-Anmeldedateien müssen Modus `0600` besitzen.

Ein Containerwechsel verlangt keine neue Anmeldung. Für die gemeinsame Abmeldung auf dem Mac `codex logout` oder `codex mcp logout SERVER` verwenden. `dcodex` bindet `.credentials.json` beim Start als Datei ein und legt bei Bedarf einen leeren Speicher mit Modus `0600` an. Nach dem Ersetzen oder Entfernen der Datei auf dem Mac einen neuen Container starten. Widerrufene oder nicht mehr erneuerbare Anbieterzugänge müssen erneut freigegeben werden. Gleichzeitige Änderungen derselben Anmeldedatei sind nicht gesondert abgenommen.

## Eigener Browser

Chrome DevTools startet Chromium ohne grafische Oberfläche mit `--isolated`. Das Browserprofil liegt pro Serverprozess im temporären Container-Dateisystem. Native Chrome-Profile werden nicht verwendet. Zwei Container können dadurch gleichzeitig eigene Browser starten. Webseiten-Anmeldungen und Browserprofile werden nicht dauerhaft übernommen.

Chromium startet wegen der Docker-Laufzeit mit `--no-sandbox`; Nutzungsstatistiken des MCP-Servers sind deaktiviert. Es werden keine Browserports am Mac veröffentlicht. Die Agentenumgebung mit vollständigem Docker-Socket-Zugriff ist weiterhin keine Sicherheitsgrenze gegenüber dem Host.

Die macOS-gebundenen App-Werkzeuge einschließlich `node_repl` sind im Container nicht eingerichtet. Nur die oben aufgeführten Server gehören zum gemeinsamen Bestand.

## Prüfungen

```sh
cd ~/workspace/docker-agents
python3 -B -m unittest discover -s tests -v
bash tests/test_mcp_integration.sh
bash tests/test_integration.sh
bash tests/test_settings_integration.sh
```

Der Einstellungstest verwendet ein isoliertes Hostverzeichnis ohne Netzwerk. Er schreibt Theme und Animationseinstellung über die öffentliche Codex-Konfigurationsschnittstelle und liest sie anschließend in einem neuen Container und auf dem Mac. Native MCP-Definitionen bleiben unverändert. Der MCP-Integrationstest verwendet ausschließlich lokale Testdaten. Er prüft die Konfigurationserzeugung im Image, die offline verfügbare Stitch-Programmdatei und gleichzeitige Offline-Starts von Chrome DevTools, Context7 und GitLab mit zwei eigenen Browsern. Die Werkzeugliste des Stitch-Proxys und Linear benötigen einen erreichbaren Anbieter.

Die folgende optionale Prüfung verwendet die echten vorhandenen Anmeldedateien ausschließlich lesend, ruft Anbieter lesend auf und entfernt jeden Prüfcontainer anschließend. Für Linear wird jeder der beiden OAuth-Speicher in jeweils zwei neuen Containern verwendet. Schlüssel, Tokens und Anbieterinhalte werden nicht ausgegeben.

```sh
bash tests/test_mcp_live.sh
# Zusätzlich einen lesenden Context7-Anbieteraufruf prüfen:
MCP_CHECK_CONTEXT7_READ=true bash tests/test_mcp_live.sh
```

Der Prüfclient verwendet das offizielle MCP-SDK. Die Linear-Prüfung verwendet vorhandene Zugriffstoken ohne sie selbst zu erneuern; sie ersetzt keine gesonderte Abnahme langfristiger Token-Erneuerung. Die Prüfung löst keine Modellanfragen aus.
