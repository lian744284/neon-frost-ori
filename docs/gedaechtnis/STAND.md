# STAND

Stand: 2026-12-26 (Schwächen-, Polizei-, Hacking-, Solo-, Grafik- und Jahreszeiten-Runde, uncommittet). Zeigt der Ordner etwas anderes, gilt der Ordner.

## Was spielbar ist
- Hauptordner = Runde 3, committet, Tag `stabil_v4`. Start: `NEON FROST starten.bat`.
- Geprüft ohne Fenster: Volltest `SIM OK`, Menüs `ALL OK`, Bot 30/30 Ebenen, 68 Prüfungen der neun Review-Korrekturen, Standbilder von sechs Ebenen und dem geteilten Bild.
- NICHT geprüft: Runde 3 hat noch niemand gespielt; `main.py` lief seither nie im echten Fenster; kein Ton, kein Gamepad; Balance nur per Bot.
- Rückfall: Tag `stabil_v3` (Stand nach Partie 2).

## Runde 3 (Haken und Lücken: `plaene/runde-3.md`)
- Nicht drin: Teilung oben/unten, neue Gebäudearten und Themen-Details.
- Schwächen-Runde 2026-12-26 (uncommittet, ungepielt): Heil-Beute 0,45 auf 0,65 und Medkit 45 auf 55 LP, Chips bleiben 2. Pause > Hauptmenü ist kein Ausweg mehr, wenn beide am Boden liegen. Außen-Ereignisse erscheinen auf Ebene 9 nicht mehr in der Lobby. Affix `schnell` entfernt (W-10).
- Polizei-Runde 2026-12-26 (uncommittet, ungepielt, W-46): Sterne steigen langsam über Zeugen bis sechs, jede Ebene minus zwei. Unter fünf Sternen sucht die Polizei nur am letzten Sichtungsort, mit Patrouillen-Präsenz und Razzien ab drei Sternen; ab fünf kennt sie die Position, bei sechs jagt MaxTac mit Terminator-Polizei. Nach vier oder mehr Sternen erscheinen in der nächsten Ebene 1-2 Polizei-Festungen mit Terminator-Wachen, Hochsicherheits-Knast, großer Beute und Cyberpsycho-Gefangenen, deren Flucht Chaos auslösen kann. Festungsräume sind düster/dystopisch mit Knast, Folterkammer, Verhör- und Kontrollraum, kurzer Sicht und automatischem Nahzoom.

- Hacking/Solo/Grafik/Jahreszeiten 2026-12-26 (uncommittet, ungepielt, W-47): Hack-Modi mit X / Steuerkreuz ↑↓ an Terminals und Fernhack, Kosten/Risiko/Cooldown/Trace, Sensoren blind, falsches Signal, Türen, Drohnen/Geschütze, Alarm löschen, Stromausfall, Knast leise. Singleplayer klar wählbar, 3 Klon-Chips, Festungen solo kleiner/schwächer, Hacking schneller/sicherer. Grafik-Presets Niedrig/Mittel/Hoch/Ultra plus Einzeloptionen und Render-Skalierung in Pause, gespeichert in settings.json. Jahreszeit vor Start wählbar; Dynamisch Winter-Frühling-Sommer-Herbst mit Jahr, Wetter/Licht/Dialogen und überspringbarer Zwischensequenz.

- Cyberpsycho/Pre-baked-Runde 2026-12-26 (uncommittet, ungepielt, W-48): Cyberpsychos jagen Bewohner aktiv, Schaden gegen Bewohner erhöht, Panik, Hitze/Sterne-Druck und Polizei-/MaxTac-Antwort beim Wüten; befreite Festungs-Psychos bleiben simuliert und werden nach Flucht zur Stadtgefahr. Im 1v1 etwas mehr Leben/Schaden plus angesagte, unterbrechbare Fähigkeiten Mantis-Klingen, Sandevistan, Schockwelle oder Hack-Konter und Berserker-Phase unter 35 % Leben, W-10 ohne Tempo-Affix. Grafik: kein Raytracing-Hauptweg, sondern pre-baked AO/Wandschatten/Dachkanten, Lichtpools, Neon-Reflexionsstreifen, Split-Tone und 2.5D-Tiefengrade; neue Optionen 2.5D-Tiefe und Vorberechnetes Licht in Presets Niedrig bis Ultra.

## Gedächtnis, Git, Weitergabe
- Gedächtnis vollständig (E-0061), `GEDAECHTNIS OK`. Kaltstart-Test: 20 Fragen, keine falsch, 3 unsicher, Ursachen behoben; zweiter Durchlauf steht aus. Ob Claude Code den Start-Hook wirklich ausführt, ist ungeprüft (`/hooks`).
- Git: lokales Repository, Zweig `main`, Tags `stabil_v1` bis `stabil_v4` (E-0069). Gemeinsames Repository auf GitHub, seit dem 26.12. öffentlich (E-0070); Commit-Texte ohne Sitzungs-Links (W-29). Web-Fassung: Zweig `web`.
- Weitergegeben am 25.12. als ZIP des ganzen Projekts mit `runtime/` (Einzelauftrag, W-35). Im entpackten Paket geprüft (P-15).
- Die alte Sammeldatei PLAN.md liegt nur auf dem Entwicklungsrechner unter `archiv/` (privat, reist nicht mit).

## Web-Fassung (Zweig `web`, E-0071)
- Läuft im Browser mit vollem Bild und Ton; Start: `Web-Version starten.bat`, Aufbau: `web/README.md`.
- Geprüft im unsichtbaren Chromium: Menü, Klassenwahl, Kampf, Pause, Spielstand über Neuladen, fünf Ebenen. Nicht geprüft: von Menschen gespielt, Klang gehört, echter Controller, echtes Handy, Firefox, ganzer Durchlauf.
- Online: https://acktium.github.io/neon-frost/ (jeder Push auf `web` veröffentlicht). Am Handy mit Touch-Steuerung, vorerst Einzelspieler (Chat 26.12.).

## Nächste Schritte
1. Die Brüder spielen Runde 3; danach Protokoll auswerten (P-13) und Balance nachstellen (W-20), zuerst Heilung und Chips.
2. Zweiter Rechner: ZIP entpacken und spielen. Zum Weiterbauen den Ordner mit Claude Code öffnen, ihm vertrauen, Hook prüfen, Kaltstart-Test wiederholen (KALTSTART.md).
3. Die bekannten Schwächen oben, je nach Urteil der Brüder. Danach: mehr Cyber-Mods (W-45), mehr Zerstörbares (W-42).

## Offene Fragen an die Brüder
- AGENTS.md und WUENSCHE.md einmal gegenlesen: stimmt das so?
- Sollen Agenten nach jedem fertigen Schritt von selbst lokal committen? Bis zur Antwort nur auf Bitte (W-29).
- Wie fließen Änderungen zwischen zwei Rechnern zurück? Bis zur Antwort baut immer nur einer.
- Soll die Schneesturm-Böe wieder die Sicht nehmen (W-14)?
- Gilt W-25 (kein Fenster, ein Prozess) auch auf dem zweiten Rechner?

- Audit-Runde 2026-12-26 (uncommittet, ungepielt): nur echte Schwächen behoben. Hack-Modus von Itemwahl getrennt (X / Steuerkreuz ↑↓, Tab/C bleibt Item), Fernhack bleibt, Knast-Hack zahlt Kosten/Risiko/Cooldown, Leer-Hacks kosten nichts, übernommene Geschütze enden nach 25 s, verriegelte Türen halten Gesetz/Konzern kurz auf, Alarm-Hack senkt Sterne wirklich. Fahndung/Festung überleben Spielstand und Ebenen-Neustart, Festungswachen blockieren keine Patrouillen mehr, Polizistenmord zählt, natürliche Cyberpsychos erhöhen die eigene Fahndung nicht. Solo-Chips 3 auch nach Laden/Kauf. Grafikoptionen wirken ehrlich (Sichtdistanz nur Bild, Neon/Schatten/Post/Bloom/Lichtbudget), Lichtpools/Schatten gecacht statt je Frame neu, Wetter bleibt in der Jahreszeit, feste Jahreszeit zählt kein Jahr hoch. UI: Optionen/Auswahl/Karte/Toasts überlagern nichts mehr, lange Wörter umbrechen, Kontrast höher, Solo-Lagerfeuer allein, Story begann Heiligabend und dauert Jahre, LIESMICH aktuell. Geprüft ohne Fenster/Ton: SIM OK, ALL OK, GEDAECHTNIS OK, gezielte Tests, Standbilder angesehen (Software-Fallback, kein echtes GL-Fenster).

- Stadtleben-Runde 2026-12-26 (uncommittet, ungepielt, W-49): Neues Modul `stadtleben.py` an Game-Hooks. Stadtgedächtnis in `stadtgedaechtnis.json` je Viertel (Ruf, gerettet/verloren, Chaos, Festung genommen/offen, Psycho-Chaos, letzter Durchgang), sichtbar über Plakate, Preise, Patrouillen-Timing und Hintertür-Hilfe bei gutem Ruf. Polizei-Funk als Text bei Sternwechsel, Sichtkontakt, MaxTac und Festungsfall. Hacking-Vorbereitung je Ebene (solo 1, Koop 2: Patrouillenroute, Festungsplan, Kamera-Netz, falsche Identität, Knast-Akten) mit echten Effekten. Festungs-Übernahme als Stützpunkt-Folge mit Heilung/Credits und Ruf, offene Festung als negative Folge. Jahreszeiten-Ereignisse und Wetter-Zonen Eis/Wasser/Hitze/Nebel. Cyberpsycho-Persönlichkeiten mit Namen und Knast-Akten. Belebte Welt: Märkte, Bewohner-Routinen mit Flucht bei Fahndung/Psycho, kleine Geschichten, stille Momente, Verkehrs-/Polizei-Drohnen mit Suchlicht, Sirenen-Licht. Pre-baked Licht-Dramaturgie je Viertel und Jahreszeit, skaliert über Atmosphäre/Pre-baked-Optionen, Geprüft ohne Fenster/Ton: SIM OK, ALL OK, GEDAECHTNIS OK, gezielter Stadtleben-Test Solo/Koop Ebenen 1/2/3/4/5/7/9, Standbilder Ebene 1/3/5 angesehen und Drohnen-Schatten nachgebessert.
- Windows-Runde 2026-12-26 abends (uncommittet, ungepielt, ohne GitHub): Solo-Downed-HUD sagt ehrlich Klon-Chip statt Bruder und zeigt echten Ladebalken statt Fake-Bleed; Koop-Aufzug wartet, solange ein Bruder liegt, mit Toast; Enter in Pause-Optionen ändert jetzt den Wert; Steuerungseintrag Tab/C/Rad ohne Überlappung; Grafik-Einstellungen gecacht statt tausendfach neu gebaut. Geprüft ohne Fenster/Ton: SIM OK (update 0,94 ms, draw 4,90 ms), UI ALL OK, gezielter Solo/Koop-Test, Standbild Ebene 3 angesehen (Software-Fallback).
- Audit-Fixes 2026-12-26 abends: Polizei sucht unter 5 Sternen am festen letzten Sichtungsort statt magisch um die Spieler; Festungswachen verteidigen ihre Räume auch bei 0 Sternen; Ally-Geschütz bekämpft Polizei bei Fahndung/Festung; Leer-Hacks Türen/Falsches Signal kosten nichts; Festungs-Chaos-Timer auch bei Reihenfolge räumen dann befreien, geräumte Festung per Neustart nicht farmbar; Stadt-Ruf sinkt nur bei Spieler-Tötung von Bewohnern.

- Direktor/Atmosphäre-Runde 2026-12-27 (Zweig `kombiniert`, ungepielt): Brüder heißen Lemar (groß, lightskin/braun mit Locken) und Lian (klein, anderer Look). Neues `direktor.py`: Stadt-Direktor mit Polizei-Routenlernen/Hinterhalt, Gang-Besetzung, geschlossenen Händlern/Angstpreisen, Bewohner-Hilfe/Verrat, Folgen über Jahre, Brüder-Vertrauen/Streit/Bond/Frostbund, gemeinsame Entscheidungen im Rest-Screen, Enden, lebende Bosse mit Verhandlung, Drohnen/Polizei, Flucht und veränderter Rückkehr. Prozedurale Viertel behalten feste Orte Markt/Klinik/Bahnhof/Festung/Schiefer Baum mit veränderlichem Zustand. Neues `atmosphaere.py` als Hauptpriorität: eine Licht-/Farbregie aus Viertel, Jahreszeit, Wetter, Gefahr, Hoffnung, Stille und Brüder-Nähe für Ambient, Nebel, Neon-Reflexionen, Pre-baked-Licht, Luftpartikel, Atemwolken, Nebelbänke, stille Momente und Sound-Dichte. Lokale Koop auch zweite Tastatur-Hälfte Pfeile + , . /; Web lokal mit Touch/Gamepad/Tastatur, echte Online-Koop braucht Server/Signaling. Geprüft ohne Fenster/Ton: SIM OK, UI ALL OK, gezielter Direktor/Atmosphäre/kb2-Test Ebenen 1/2/3/5. Nicht geprüft: echtes Fenster, Ton, Gamepad, Browser-Spielgefühl, Balance.
