# NEON FROST - Einstieg für Agenten

Stand: 2026-12-25. Harte Grenze 150 Zeilen; Einzelheiten in `docs/gedaechtnis/` (Wegweiser am Ende).

NEON FROST ist ein eigenes Top-Down-Koop-Spiel für genau zwei Spieler an einem PC, in Python mit pygame-ce, moderngl und numpy. Es gehört zwei Brüdern, die es zusammen spielen; Programmieragenten haben es am 24. und 25.12.2026 gebaut. Was gerade spielbar und geprüft ist, steht in STAND.md.

## Code gewinnt
Der Code im Projektordner ist die Wahrheit, das Gedächtnis ein Hinweis. Widerspricht ein Eintrag dem Code, ist der Eintrag veraltet: sofort korrigieren oder als abgelöst markieren. Auch Kommentare an Zahlen im Code sind teils veraltet; es gilt die Rechenzeile.

## Starten, testen, ansehen
Alle Befehle vom Projektwurzelordner aus. `PY` ist der Interpreter: auf dem Entwicklungsrechner `.venv/Scripts/python.exe` (nicht kopierbar; Neuanlage P-20), sonst das mitgelieferte `runtime/python/python.exe` (P-15).

Ohne Fenster und Ton (die Werkzeuge setzen die Dummy-Treiber selbst):
- Syntax: `PY -m py_compile <geänderte Dateien>`
- Schnelltest nach jeder Änderung (6 bis 15 s): `PY tools_sim.py --quick`. Erfolg: letzte Zeile `SIM OK` UND keine Zeile mit `failed`, `missing`, ` off` oder `unavailable`.
- Menüs: `PY tools_ui_test.py`. Erfolg: `ALL OK`.
- Gedächtnis: `PY tools_gedaechtnis_test.py`. Erfolg: `GEDAECHTNIS OK`. Code-Karte erzeugen: `PY tools_codekarte.py`
- Volltest, Bot, Tempo-Messung, Level-Prüfung, Protokoll einer Partie: ABLAEUFE.md (P-03 bis P-13).
- Eigene Skripte: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy PY skript.py`

Ansehen, ohne zu stören: `PY tools_look.py <AUSGABE.png> floor=3 mode=fight n=3 gap=0.4` rendert das echte Spiel in einem Fenster außerhalb des Bildschirms, ohne Fokus und Ton. AUSGABE außerhalb des Projekts ablegen und die PNGs selbst ansehen (P-08).

Wirklich starten: `start.bat` (Vollbild) oder `start.bat --window`. Das öffnet ein sichtbares Fenster mit Ton, ebenso `main.py` und einige Werkzeuge (Liste: L-13). Nur auf Wunsch der Brüder (W-25).

## Stehende Wünsche und Regeln der Brüder
Einzeiler für die tägliche Arbeit; Herkunft, Anlass und alle übrigen (W-01 bis W-47): WUENSCHE.md.

Das Spiel:
- W-01 Koop für genau zwei an einem PC: einer mit Tastatur+Maus, einer mit einem Gamepad; ein Bild, das sich bei Trennung teilt.
- W-02 2D von oben mit 3D-Anmutung; Grafik detailliert, keine Platzhalter-Optik.
- W-06 Cyberpunk im Winter: düster, mit Hoffnung und schönen Momenten; Weihnachten ist Beiwerk.
- W-07 Die Helden sind zwei coole Brüder: Lemar (der Große, im Code `big`) und Lian (der Kleine, `small`).
- W-09 Herausfordernd, aber nicht unfair.
- W-10 Das ganze Spiel bleibt ruhig und lesbar. Schwerer wird es über Leben, Panzerung, Stellung und Entscheidungen, nie über Tempo, Kugelhagel oder Gleichzeitigkeit. Im Zweifel gewinnt die ruhigere Variante.
- W-11 Das Waffensystem ist das Kernstück: viele Waffen mit eigenen Effekten, Stärken und Schwächen, Nahkampf, Cyber-Mods.
- W-12 Zu starke Waffen gezielt entschärfen, nie langweilig oder schwach machen.
- W-36 Was den Brüdern gefallen hat (Schutzliste in WUENSCHE.md), darf bei Umbauten nicht schlechter werden.
- W-40 Der Splitscreen ist ruhig, eindeutig und einstellbar; das Spiel hält dabei nie an.

Qualität:
- W-17 Keine Fehler abliefern: vor jeder Übergabe testen und validieren.
- W-18 Jeder Bericht trennt, was geprüft ist (und wie) und was nicht. Kein Agent hat das Spiel je gespielt, gehört oder im echten Fenster gesehen.
- W-19 Jeder deutsche Beschreibungstext im Spiel ist ein Versprechen: Mechanik und Text im selben Schritt ändern.
- W-20 Balance folgt echten Partien der Brüder und dem Protokoll in `logs/`; Bot-Zahlen sind nur ein Vergleich.

Zusammenarbeit:
- W-08 Deutsch: Antworten an die Brüder und alle Texte im Spiel.
- W-21 Der Hauptagent leitet die Programmierung; Subagenten für Kreatives und Aufwendiges.
- W-22 Kurze Überblicke statt langer Berichte; nach einer Runde: was drin ist, was nicht, neue Tasten und Optionen.
- W-23 Warten die Brüder auf ein Ergebnis, zählt Tempo: in Minuten etwas Brauchbares liefern, Dauer ehrlich ansagen.
- W-25 Spielende Brüder nie stören. Läuft eine Partie auf diesem Rechner: nur lesen, nichts starten. Sonst: kein Fenster, kein Ton, höchstens ein Python-Prozess je Agent, Volltest nur allein im Code. Nur selbst gestartete Programme beenden.
- W-26 Nie im selben Ordner zugleich bauen und spielen. Gespielt wird der letzte geprüfte Stand; Startsignal erst nach bestandenem Abschlusstest.

Privatsphäre und Grenzen:
- W-28 Die Sprach-Transkripte der Spielabende sind privat: nie zitieren, nie ablegen, nie weitergeben. Ins Projekt kommt nur verdichtetes Spiel-Feedback.
- W-29 Keine Klarnamen, E-Mail-Adressen, absoluten Benutzerpfade oder andere persönliche Angaben im Projekt (die Besitzer heißen "die Brüder"); nichts über sie an externe Dienste. Commit, Push, Versand und schwer Umkehrbares nur auf ausdrückliche Bitte.
- W-33 Alles zum Weiterarbeiten liegt im Projektordner; einziger Dienst ist GitHub (W-46).

## Die teuersten Fallstricke
Symptom, Ursache und Abhilfe: LEKTIONEN.md.
- L-10 Ausfälle sind still: Alles Optionale fängt seine Fehler ab und läuft ohne die Funktion weiter. Testausgabe wirklich lesen (Suchmuster oben).
- L-11 `SIM OK` sagt nichts über Telemetrie, Statistik und Spielstand; die hängt nur `main.py` an. Wer die Signatur einer Methode von `Game`, `Player` oder `NPC` ändert, prüft die Hüllen in `telemetry.py` und `meta.py`.
- L-60 `game.time` beginnt auf jeder Ebene bei 0, `Game` und `Player` leben weiter. Zustand je Ebene in `load_floor` oder einem Ebenen-Haken zurücksetzen; Neues auch auf Ebene 2 prüfen.
- L-73 In `data.py` gilt die letzte Zuweisung (die Datei wird nur durch Anhängen geändert): vor einer Wertänderung die letzte suchen.
- L-35 Seit dem Zoom haben Welt und Oberfläche verschiedene Maßstäbe; die Formeln stehen in ARCHITEKTUR.md (I-05).
- L-01 VSync ist absichtlich aus (mit VSync nur 24 Bilder je Sekunde). Nicht "reparieren".
- L-30 Nie `convert()` oder `convert_alpha()` aufrufen (OpenGL-Fenster); Flächen mit `pygame.SRCALPHA` anlegen.
- L-150 Parallele Agenten überschreiben sich Dateien: ein Besitzer je Datei, kleine exakte Ersetzungen, nie umformatieren (L-07).

## Sitzungsprotokoll
Start:
- STAND.md lesen; mit Git auch `git log -15` (in Claude Code druckt beides der Start-Hook). `git pull`, falls es ein zweites Repository gibt.
- Schnelltest fahren (nicht, während gespielt wird).
- Laut Wegweiser die Dateien lesen, die zur Aufgabe passen.

Während der Arbeit (jederzeit mit Abbruch rechnen):
- Neuer stehender Wunsch: sofort sinngemäß, nie als Zitat, in WUENSCHE.md; ein Einzeiler hier nur, wenn er die tägliche Arbeit betrifft. Entscheidung: sofort als Datei in `entscheidungen/`. Fallstrick: sofort in LEKTIONEN.md.
- Nach jedem abgeschlossenen Schritt STAND.md nachziehen. Größere Vorhaben führen einen Plan in `plaene/`.
- Commit nur, wenn die Brüder darum gebeten haben; dann Code und Gedächtnis zusammen und nur lokal. Sonst am Ende nennen, was uncommittet ist. Gibt es kein Repository: keines anlegen, sondern fragen (W-29).
- Nie ins Gedächtnis: Privates (W-28, W-29), rohe Chats und Tool-Ausgaben, Zwischenstände, was der Code schon sagt, dieselbe Tatsache zweimal. Projektwissen gehört in den Projektordner, nicht in ein Auto-Memory.

Subagenten: Der Auftrag nennt die Pflichtlektüre, mindestens AGENTS.md und STAND.md. Sie liefern ein Kondensat von 1.000-2.000 Tokens mit einem Abschnitt "Gedächtnis-Kandidaten". Nur der Koordinator schreibt ins Gedächtnis.

Vor dem Beenden (in Claude Code: `/sitzung-abschliessen`):
- STAND.md überschreiben, Journal-Eintrag anhängen, Entscheidungen und Lektionen nachtragen.
- Code-Karte neu erzeugen, Schnelltest und `tools_gedaechtnis_test.py` fahren.
- Den Brüdern kurz berichten (W-22, W-18) und sagen, was uncommittet ist.

Vor einer Kompaktierung: Schutz ist das laufende Festhalten oben, kein Hook. Vor einem manuellen `/compact` den Abschluss ausführen.

Diese Datei ändert sich nur bei einem neuen stehenden Wunsch oder einem wiederholt beobachteten Fehler; die Brüder prüfen den Diff.

## Wegweiser
Alle in `docs/gedaechtnis/`.
- STAND.md - was spielbar und geprüft ist, nächste Schritte, Fragen an die Brüder. Bei jedem Start.
- WUENSCHE.md - alle Wünsche und Regeln mit Herkunft, Anlass, Status. Vor Änderungen an Spielgefühl, Balance oder Zusammenarbeit.
- LEKTIONEN.md - Fallstricke nach Thema mit Ursache und Abhilfe. Vor Arbeit an einem Thema.
- ARCHITEKTUR.md - Leitideen, Invarianten, Verträge zwischen den Modulen. Vor Umbauten und neuen Modulen.
- ABLAEUFE.md - Abläufe mit Befehl und Erfolgsbild: testen, messen, Spielabend auswerten, Stand sichern, zweiter Rechner (P-15 spielen, P-20 entwickeln). Bevor einer ansteht.
- STELLSCHRAUBEN.md - wo welcher Balance-, Tempo-, Split- und Welt-Wert steht und was zuletzt gemessen wurde. Vor jedem Nachjustieren.
- CODEKARTE.md - erzeugte Übersicht der Module, Klassen, Funktionen. Zum Orientieren; nie von Hand ändern.
- KALTSTART.md - Testfragen für einen frischen Agenten. Nach größeren Änderungen am Gedächtnis.
- entscheidungen/ - je Entscheidung eine Datei mit Grund (E-xxxx), Übersicht in entscheidungen/INDEX.md. Bevor etwas Entschiedenes angefasst wird.
- plaene/ - ein Plan je größerem Vorhaben. Beim Wiederaufnehmen.
- journal/vorgeschichte.md, journal/2026-12.md - Chronik, nur anhängen. Wenn der Verlauf gefragt ist.
- README.md - für die Brüder: wozu, was nie hinein darf, Weitergabe, Hook abschalten.
