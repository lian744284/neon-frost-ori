# ABLAEUFE

Stand: 2026-12-25. Abläufe mit Befehl und Erfolgsbild. Befehle vom Projektwurzelordner aus, Git Bash.
Klammer am Ende: `L` = an diesem Tag ausgeführt, `C` = am Code nachgelesen, nicht ausgeführt.
Lücken in den Kennungen sind Absicht.

`PY` = `.venv/Scripts/python.exe` (Entwicklungsrechner) oder das mitgelieferte `runtime/python/python.exe`
(P-15). PowerShell: `$env:SDL_AUDIODRIVER='dummy'; & .venv/Scripts/python.exe skript.py`.

Vor jedem Lauf: Spielt gerade jemand, dann nur lesen (W-25). Welches Werkzeug ein Fenster öffnet: L-13.
Nur ein Python-Prozess gleichzeitig (L-02). Ausgabedateien auf einen Pfad außerhalb des Projekts legen.
Nach jedem Lauf die Ausgabe nach `failed|missing| off|unavailable` durchsuchen (L-10).

**P-01 Spiel starten** (sichtbares Fenster, Ton; nur auf Wunsch der Brüder). `start.bat` (Vollbild) oder
`start.bat --window`; gleichwertig `PY main.py [--window] [--vsync]`. Erfolg: Titelbild, Konsole ohne
Zeile aus L-10. Ein Absturz schreibt `crash.log`. Ohne OpenGL 3.3 greift von selbst der Software-Renderer
(erzwingen: `NEONFROST_SOFT=1`). [2026-12-25 C, nie von einem Agenten ausgeführt]

**P-02 Schnelltest nach jeder Änderung.**
```
PY -m py_compile <geänderte Dateien>
PY tools_sim.py --quick
```
Erfolg: eine Zeile `['tank', 'hacker'] update X ms  draw Y ms`, letzte Zeile `SIM OK`. Eine Ausnahme
bricht mit Traceback ab. Spielt die Ebenen 1 und 3 mit Zufallseingaben; schreibt `_preview_game.png` ins
aktuelle Verzeichnis. Sagt nichts über Telemetrie und Spielstand (L-11). [2026-12-25 L: `SIM OK` nach 6 s
allein, 14 s neben anderen Läufen]

**P-03 Volltest.** `PY tools_sim.py`: 10 Ebenen x 4 Klassenkombinationen, 8-10 Minuten, Erfolg wie P-02.
Nur, wenn sonst niemand im Code arbeitet oder spielt. **P-04** Ersatz bei knappem Speicher:
`PY tools_final.py` (letzte Zeile `FINAL OK`). **P-05** Menüs: `PY tools_ui_test.py`, am Ende `ALL OK`,
sonst `FAILED: ...`. [2026-12-25 C]

**P-06 Bot-Lauf.**
```
PY tools_bot.py --floors 1-10 --seeds 1,2 --cfg duo --budget 600
```
`--floors` (`1-3` oder `1,6,10`), `--cfg duo|solo|klasse+klasse`, `--out DATEI`, `--budget` Sekunden
Wanduhr für den ganzen Prozess (Vorgabe 70, danach `SKIPPED floor ...`). Je Ebene und Seed eine
JSON-Zeile mit `result`, `sim_s`, `downs`, `continues_used`, `missions_done`; letzte Zeile `BOT RUN END`.
Erfolg: überall `"result": "done"`. Als Stichprobe genügen 2-3 Ebenen. Aussagekraft: L-17; der Bot
zeichnet nichts (L-18). [2026-12-25 C]

**P-07 Tempo messen** (wie hektisch ist ein Kampf, W-10).
```
PY tools_calm.py --floors 1,3,5 --seed 1 --limit 200 --budget 80
```
Je Ebene Mittel / 90. Perzentil / Maximum, unter anderem Gegnerkugeln im Bild, Angreifer, Gegner im Kampf,
Kugeltempo. `--who`: Kugeln je Gegnerart. `--build a|b|c`: feste Ausrüstung. `--ttk EBENE`: nur die
Waffentabelle. Letzte Zeile `CALM END <n>s`. Erfolg: Die Zahlen sind nicht höher als beim selben Aufruf
auf dem Stand davor (in `stabil_vN/` mit `../.venv/Scripts/python.exe`). Misst auch das schnellste
Lauftempo (`fastest enemy`), aber nichts am Bild: Für Split-Wechsel gibt es kein Werkzeug (L-18).
[2026-12-25 C]

**P-08 Standbild, ohne jemanden zu stören.**
```
PY tools_look.py AUSGABE.png floor=3 mode=fight weather=regen n=3 gap=0.4
```
Das echte Spiel in einem Fenster außerhalb des Bildschirms, ohne Fokus und Ton (I-04); ein Bot spielt
beide Brüder. Optionen als `name=wert`, alle im Kopf von `tools_look.py`; wichtig: `mode`
(`walk|fight|apart|tree|still`), `zoom`, `screen` (`dyn|split|never`), `every=1` (jedes Bild zeichnen,
nötig für Überblendungen). Erfolg: Bilder selbst ansehen; Spiel zu sehen, nicht schwarz, kein Magenta.
Braucht echtes OpenGL, läuft also nicht mit `SDL_VIDEODRIVER=dummy`. [2026-12-25 C]

**P-09 Level prüfen.**
```
PY -c "import levelgen as L; print(sum(bool(L.validate(L.generate(f, s, 2))) for f in range(1, 11) for s in range(1, 4)), 'von 30 fehlerhaft')"
```
Erfolg: `0 von 30 fehlerhaft`. [2026-12-25 L]

**P-12 Bildzeit messen.** Ohne Fenster: `SDL_AUDIODRIVER=dummy PY tools_hitch.py` (schlechteste Bilder).
Mit sichtbarem Fenster: `PY main.py --window --demo` (endet mit `frame ms median X  p95 Y`). Nur gegen
einen Vergleichsstand (L-04). [2026-12-25 C]

**P-13 Sitzungsprotokoll lesen und Spielabend auswerten.** Jeder Start über `main.py` schreibt
`logs/session_<datum>_<zeit>.jsonl`: eine JSON-Zeile je Ereignis mit `t` (Sekunden seit Start) und `ev`:
`start`, `floor`, `floor_end`, `down`, `revive`, `chip`, `mission`, `kill`, `pickup`, `mod`, `item`,
`snap` (alle 10 s), `hitch`. Fähigkeiten zählt nur das Feld `abil` in `snap`; die Ereignisse `ability`
und `end` aus dem Kopf von `telemetry.py` gibt es nicht. Auswerten je Ebene: Dauer, Niederschläge (wer,
wodurch, am Boss), Chips, Mods, übrige Credits, Fähigkeiten, Zeitanteil mit Fahndung und Split, Ruckler
(lange Lücken sind meist Pausen). Dann mit dem Feedback der Brüder abgleichen (W-20; Transkripte bleiben
privat, W-28). [2026-12-25 L: Ereignisse in `logs/` gezählt]

**P-15 Portables Paket: der Projektordner mit eigenem Python** (Windows-Rechner ohne Python, E-0047).
Zielform seit 25.12.: Der kopierte Projektordner ist das Paket.
```
runtime/python/            Python 3.11.5 "embeddable"; Lib/site-packages mit pygame-ce 2.5.9,
                           moderngl 5.13.0, glcontext, numpy 2.4.6
runtime/python/python311._pth   python311.zip / . / Lib\site-packages / ..\..  (= Projektwurzel)
NEON FROST starten.bat     dazu "NEON FROST im Fenster.bat" und "Fehlersuche (mit Konsole).bat"
LIESMICH.txt               Steuerung und Start für die Brüder
```
Die drei Startdateien nehmen `runtime\python\python.exe`, falls vorhanden, sonst `.venv`; `start.bat`
nimmt immer `.venv`. Die Standardbibliothek steht im Suchpfad vor dem Spielordner (L-75). `runtime/` ist
von Git ausgeschlossen und reist nur mit der Ordnerkopie. Vor der Weitergabe: P-02 und P-08 mit
`runtime/python/python.exe` fahren. Erfolg: `SIM OK`, ein richtiges Standbild, beim echten Start kein
`profile off`. Nie mitgeben: PLAN.md, Rohchats und Transkripte (W-28). Entbehrlich: `.venv/`, `stabil_v*/`,
`_next/`; ob `logs/`, `profile.json` und `savegame.json` dieses Rechners mitgehen, entscheiden die Brüder.
ZIP bauen: `git clone . <ZIEL>`, dort `git remote remove origin`, `runtime/` und `.cache/audio/loop_*.npy`
hineinkopieren, die vier Prüfungen im ZIEL fahren, dann packen. Ein Bauskript für `runtime/` gibt es nicht.
[2026-12-25 A: im entpackten Paket mit dem mitgelieferten Python P-02, P-05, P-08 und der Gedächtnis-Test]
Früher: Das Paket vom 24.12. (168 MB, gezippt etwa 140 MB, auf dem Entwicklungsrechner geprüft) hatte
`python/` neben `game/` und keine `tools_*`. Diese Form gilt nicht mehr.

**P-16 Stabilen Stand sichern** (E-0069). Erst nach P-17 und nur, wenn die Brüder um Commits gebeten haben:
committen, dann `git tag stabil_vN`. Alten Stand spielen oder messen: `git worktree add ../nf_alt stabil_v3`.
Die Ordner `stabil_v1/` bis `stabil_v3/` auf dem Entwicklungsrechner sind die alte Form (E-0023): nie
bearbeiten, weiter Vergleichsstand für P-07 und P-12. [2026-12-25 A: Tags `stabil_v1` bis `stabil_v4` gesetzt]

**P-17 Prüfkette nach einer Entwicklungsrunde** (ein Agent allein im Code; Arbeitsmodell: E-0026).
Alle `.py` kompilieren; P-02, P-03; P-06 auf allen Ebenen mit 2-3 Seeds; P-05; Spielstand speichern und
fortsetzen mit Telemetrie und Statistik (L-11); P-08 von mehreren Ebenen, einzeln und geteilt, bei Zoom
1,0 und 1,7; P-12 und P-07 gegen den Stand davor. Dann P-16 und ein kurzer Bericht: was drin ist, was
nicht, neue Tasten, was ungeprüft blieb. Dauer zuletzt rund 40 Minuten. [2026-12-25 Erfahrung]

**P-20 Umgebung auf einem zweiten Rechner anlegen** (mit Quellcode, L-05). Python 3.11 installieren, dann
`python -m venv .venv`, `PY -m pip install pygame-ce==2.5.9 moderngl==5.13.0 numpy==2.4.6`, danach P-02.
[aus dem Inhalt der `.venv` abgeleitet, nicht ausgeführt]
