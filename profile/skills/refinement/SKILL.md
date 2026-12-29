---
name: refinement
description: Verfeinert ein Linear-Ticket anhand seiner Kennung zu einem umsetzbaren und testbaren Arbeitsauftrag. Verwende diesen Skill, wenn Codex ein Ticket und das Repository analysieren, fehlende Anforderungen klären, eine deutsche User Story, Akzeptanz- und QA-Testkriterien oder Hinweise für einen KI-Coding-Agenten erstellen und das Ergebnis in Linear dokumentieren soll.
---

# Linear-Ticket-Refinement

Verfeinere jeweils nur ein Linear-Ticket. Linear ist der dauerhafte Ort für Anforderungen, Entscheidungen, Fragen, Antworten und das Refinement-Ergebnis. Schreibe alle Linear-Inhalte und Kommentare auf Deutsch. Ändere beim Refinement niemals Repository-Dateien, Quellcode, Konfiguration oder Dokumentation.

## Blocker-Gate

Prüfe vor dem Status-Gate und vor jeder weiteren Analyse alle direkten Blocker des Tickets einschließlich ihres Status. Ein direkter Blocker ist nur erledigt, wenn er einen abgeschlossenen Status hat; ein abgebrochenes oder Duplikat-Ticket löst die Abhängigkeit nicht automatisch auf.

Wenn mindestens ein direkter Blocker nicht abgeschlossen ist:

1. Melde dem Operator Ticketkennung, Titel und Status jedes offenen Blockers.
2. Überspringe das Refinement vollständig. Ändere weder Ticketinhalt, Workflow-Status, Labels noch Linear-Beziehungen und füge keinen Kommentar hinzu.
3. Behandle einen Workflow-Status wie `Refinement` nicht als Aufhebung eines offenen Blockers. Die Erledigung eines einzelnen von mehreren Blockern entblockt das Ticket nicht.

## Status-Gate

1. Rufe das Ticket vollständig ab: Status, Kommentare, Anhänge, übergeordnete Tickets, Blocker, verknüpfte Tickets und verknüpfte Dokumente.
2. Ermittle die verfügbaren Status des Teams. Vergleiche Statusnamen ohne Beachtung von Groß-/Kleinschreibung, Leerzeichen, Bindestrichen und Unterstrichen.
3. Wende vor jeder Änderung in Linear diese Regeln an:
   - Bei `Backlog`, `ToDo` oder `Refinement` darf der Skill Titel und Beschreibung einschließlich Scope, Akzeptanz- und QA-Kriterien ändern. Verknüpfte Tickets dürfen nur geändert werden, wenn sie ebenfalls einen dieser Status haben.
   - Ab `Ready` bleiben Titel, Beschreibung, Scope, Anforderungen sowie Akzeptanz- und QA-Kriterien unverändert. Das gilt auch für `In Progress`, `Review` und `CI Pipeline`.
   - Kommentare sind ab `Ready` nur für Umsetzungsinformationen erlaubt, etwa Fortschritt, technische Erkenntnisse, Risiken, Validierungsresultate und konkrete Blocker. Kommentare dürfen keine Anforderungen, Scope-Änderungen oder Akzeptanzentscheidungen enthalten.
   - Soll ein Ticket ab `Ready` inhaltlich geändert werden, halte an und fordere den Operator auf, es für eine neue Refinement-Runde selbst nach `Refinement` zurückzusetzen. Ändere den Status nicht selbst.
   - Bei abgeschlossenen, abgebrochenen oder Duplikat-Tickets ändere weder das Ticket noch ein geschlossenes verknüpftes Ticket. Melde, dass das Refinement übersprungen wurde.
4. Ändere im Refinement niemals den Workflow-Status und füge keine Labels hinzu oder entferne sie.

## Fakten erheben

Untersuche bei einem bearbeitbaren Ticket vor dem Schreiben:

1. Ticket, Diskussion, Anhänge, verknüpfte Dokumente, Projektkontext und direkt verknüpfte Tickets. Werte eingebettete Bilder aus, wenn sie Anforderungen enthalten.
2. Die Repository-Anweisungen, besonders das nächstgelegene `AGENTS.md`, sowie relevante READMEs, Architektur-Dokumentation und `docs/GLOSSARY.md`.
3. Den vorhandenen Code und die Tests, welche die betroffene Domäne, Schnittstelle oder das Verhalten besitzen. Verwende nur lesende Suche und Inspektion; führe keine Generatoren, Formatierer, Migrationen oder Befehle aus, die versionierte Dateien ändern.

Bewerte Umsetzbarkeit anhand der Architektur, Abhängigkeiten, Datenhoheit, öffentlichen Schnittstellen, deterministischen Testbarkeit, Dokumentationsauswirkungen und Projektregeln. Erfinde keine APIs, Dateien, Bibliotheken, Framework-Versionen, Exchange-Funktionen oder Geschäftsregeln. Nenne geprüfte Pfade und Fakten nur, wenn sie dem KI-Coding-Agenten helfen.

Prüfe direkt verknüpfte Tickets auf Abhängigkeiten, Duplikate, fehlende Vorarbeiten und widersprüchlichen Umfang. Ändere ein verknüpftes Ticket nur, wenn es in `Backlog`, `ToDo` oder `Refinement` ist und die Änderung für Konsistenz nötig ist. Beachte dafür ebenfalls dieses Status-Gate und diese Vorlage.

## Zielerhaltungs-Gate

Ermittle vor jeder Scope-Entscheidung das übergeordnete Ziel aus Ticket, Projekt, Architekturentscheidungen, Roadmap und direkt verknüpften Tickets. Ein kleinerer erster Umfang, ein Testdatensatz oder ein technischer Zwischenschritt darf dieses Ziel nicht stillschweigend ersetzen.

Wenn eine Anforderung verkleinert, verschoben, aufgeteilt oder aus dem aktuellen Ticket entfernt wird:

1. Halte fest, welche Fähigkeit, Qualitätsanforderung oder welches fachliche Ergebnis weiterhin erreicht werden muss und warum sie im aktuellen Ticket nicht umgesetzt wird.
2. Kläre mit dem Auftraggeber, ob das übergeordnete Ziel unverändert bleibt oder bewusst angepasst wird. Behandle dies als wesentliche Entscheidung und wende das Rückfrage-Gate an.
3. Bleibt das Ziel unverändert, erstelle ein neues Folge-Ticket in Linear oder verknüpfe ein bereits vorhandenes passendes Ticket. Das Folge-Ticket muss den verschobenen Umfang, überprüfbare Akzeptanz- und QA-Kriterien sowie seine Abhängigkeiten enthalten. Verknüpfe die Tickets so, dass Reihenfolge und verbleibende Gesamtfunktionalität nachvollziehbar sind.
4. Wird das Ziel bewusst angepasst, dokumentiere Entscheidung, Begründung und Datum im ursprünglichen Ticket. Prüfe alle direkt abhängigen und verknüpften offenen Tickets auf widersprüchlichen Umfang und aktualisiere sie nur, wenn ihr Status dies erlaubt. Architekturentscheidungen oder andere projektweite Vorgaben werden in einem dafür vorgesehenen Umsetzungs-Ticket aktualisiert; ersetze sie nicht nur durch Tickettext.
5. Nenne einen reduzierten Umfang nie "produktiv", "vollständig" oder als Erfüllung des Gesamtziels, wenn das Folge-Ticket noch offen ist. Kennzeichne ihn eindeutig als Test-, Zwischen- oder erste Lieferstufe.

Ein Refinement ist nicht umsetzbar, wenn eine verschobene, für das Gesamtziel erforderliche Fähigkeit weder durch ein verknüpftes Folge-Ticket gesichert noch als ausdrücklich geändertes Ziel dokumentiert ist.

## Verbindliches Rückfrage-Gate

Stelle präzise, entscheidungsrelevante Fragen, wenn Umsetzbarkeit, Umfang, Verhalten, Verantwortung, Abnahme oder Testbarkeit weder aus Ticket noch Repository eindeutig hervorgehen. Bündele zusammengehörige Fragen.

Bei einer wesentlichen offenen Entscheidung gilt ausnahmslos:

1. Stelle die Frage dem Auftraggeber im Chat. Verwende dafür das verfügbare Rückfrage-Werkzeug, wenn es vorhanden ist.
2. Halte das Refinement an und warte auf die Antwort des Auftraggebers.
3. Triff bis zur Antwort keine unbelegte technische oder fachliche Entscheidung und schreibe keine solche Entscheidung in Titel, Beschreibung, Akzeptanzkriterien, QA-Kriterien oder Agentenhinweise. Dazu zählen insbesondere Befehlsnamen, APIs, Datenformate, Dateien, Datenquellen, Schemas und Geschäftsregeln.
4. Liegt das Ticket in `Backlog`, `ToDo` oder `Refinement`, speichere Frage, Antwort und Entscheidung anschließend in der Ticketbeschreibung.
5. Liegt das Ticket ab `Ready`, darf eine offene Frage nur als Umsetzungsinformation kommentiert werden. Würde ihre Antwort Scope, Anforderungen oder Akzeptanzkriterien ändern, fordere zuvor die Rücksetzung nach `Refinement`.

Wenn die Antwort vorliegt, setze das Refinement fort. Offene, aber nicht wesentliche Fragen dürfen nur während `Backlog`, `ToDo` oder `Refinement` in der Ticketbeschreibung stehen; formuliere sie als Fragen mit Owner und nicht als implizite Anforderungen.

## Ticketinhalt

Aktualisiere bei einem Ticket in `Backlog`, `ToDo` oder `Refinement` den Titel, wenn er unklar oder nicht deutsch ist. Halte ihn kurz, konkret und für nichttechnische Stakeholder verständlich. Ersetze oder vervollständige die Beschreibung mit genau dieser Struktur; bewahre relevante Fakten und Links:

```markdown
## User Story

Als [Rolle] möchte ich [Funktion], damit [Business Value].

## Akzeptanzkriterien

- [Beobachtbares, eindeutiges Ergebnis]

## QA-Testkriterien

- [Deterministisches Testszenario und erwartetes Ergebnis]

## Hinweise für den KI-Coding-Agenten

- [Geprüfte Umsetzungsbedingung, relevanter Pfad, Schnittstelle, Abhängigkeit oder Dokumentationsauswirkung]

## Abhängigkeiten und Scope

- Abhängigkeiten: [Ticket oder keine]
- Nicht Bestandteil: [Explizite Grenze]

## Refinement-Entscheidungen

- [Entscheidung, Beleg und gegebenenfalls Datum]

## Offene Fragen

- [Frage und Owner oder "Keine"]
```

Schreibe User Story, Akzeptanzkriterien, QA-Kriterien und Umfang in einfachem Deutsch. Interne Rollen sind zulässig. Akzeptanzkriterien beschreiben, was für Operator oder System wahr sein muss. QA-Kriterien nennen ein deterministisches Testszenario mit Eingabe, Aktion und erwartetem Ergebnis, soweit zutreffend. Hinweise für den KI-Coding-Agenten enthalten ausschließlich geprüfte technische Einschränkungen, betroffene Grenzen, relevante Tests und notwendige Dokumentationsänderungen. Mache aus Vermutungen keine Anforderungen.

Verwende die Domänensprache aus `docs/GLOSSARY.md`, wenn das Repository ein Glossar besitzt. Halte ticketbezogene Entscheidungen, Fragen, Antworten und Abnahmeentscheidungen in Linear, nicht im Repository.

## Abschlussnachweis

Halte das Refinement-Ergebnis in Titel und Beschreibung fest, nicht in einem Abschlusskommentar. Nenne ein Ticket nur dann `umsetzbar`, wenn User Story, Umfangsgrenzen, Akzeptanzkriterien, QA-Kriterien, Abhängigkeiten und Agentenhinweise die Umsetzung und Prüfung ohne wesentliche Produktentscheidung erlauben. Melde dem Auftraggeber Ticketkennung und verbleibende Blocker.
