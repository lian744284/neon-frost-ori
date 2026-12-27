# ARCHITEKTUR

Stand: 2026-12-25. Nur, was der Code nicht von selbst sagt: Leitideen, Verträge, Gründe. Die Modulliste
steht in CODEKARTE.md (erzeugt). Am 2026-12-25 am Code nachgelesen. Lücken in den Kennungen sind Absicht.

## Leitideen

**I-01 `const.py` ist der Vertrag** (Auflösung 1280x720, Kachel 48 px, Kachel-IDs, Listen der Klassen,
NPC-Arten, Bezirke). Die Module entstanden parallel und verlassen sich darauf. `const.py` und `data.py`
werden nur erweitert (E-0007).

**I-02 Alles liegt flach im Wurzelordner.** Unterordner brächen die Importe und die Paketregel "alles
außer `tools_*`".

**I-15 Nichts Optionales darf die Spielschleife stürzen.** Ton, Musik, Telemetrie, Profil, Einstellungen,
Erweiterungen, Haken, Sprites und Renderer fangen ihre Fehler ab. Preis: Ausfälle sind still (L-10).

**I-20 Der Modulschnitt ist die Arbeitsteilung.** Phase 1: Die Leitung schrieb Vertrag und Spielkern
(`const`, `data`, `inputs`, `gfx`, `world`, `actors`, `game`, `main`, `music`), je ein Subagent ein
abgeschlossenes Modul (`fx`, `sprites_world`, `sprites_chars`, `audio`, `levelgen`, `ui`); `gfx` ist die
Fassade mit Platzhaltern, damit der Kern ohne fertige Sprites lief. Ab Runde 2: je Bereich ein Modul, das
sich einhängt (`combat_fx` Kampfgefühl, `events` Welt und Fahndung, `districts` Stimmung je Bezirk,
`meta` Profil und Spielstand).

## Bild

**I-03 Vier Ebenen, ein Renderer.** `frame` (Farbe), `glow` (Leuchtendes, additiv, mit Bloom), `ui`
(scharf, 1:1), `occ` (Viertelgröße, Lichtverdecker). `fx.GLRenderer` setzt sie zusammen;
`fx.SoftRenderer` ist der Rückfall ohne OpenGL 3.3.

**I-04 `present.draw_game` ist der eine Weg vom Spiel zu den Ebenen.** `main.py` und `tools_look.py`
nutzen ihn; ein Standbild zeigt deshalb das Bild der Brüder.

**I-05 Ansichts-Vertrag (Zoom, E-0027).** Die Welt wird in einer logischen Ansicht von 1280/zoom x
720/zoom in die linke obere Ecke von `frame` / `glow` gezeichnet und auf der Grafikkarte hochskaliert.
HUD, Namensschilder, Marker, Schadenszahlen und Fadenkreuz bleiben 1:1 auf `ui`.
- Weltpunkt auf `ui`: `((wx - v.camx) * v.z + v.sox, (wy - v.camy) * v.z)`
- Weltpunkt auf `v.frame` / `v.glow`: `(wx - v.camx, wy - v.camy)`
- Umkehrung: `Game.world_at(sx, sy)`. Lichter und `split_x` sind logische Pixel.
- `game.zoom` ist der gewählte Wert, der weich nachgeführte steht in `game._cs`. `game.split` ist während
  der ganzen Überblendung wahr (`split_a` 0..1).

## Erweitern

**I-06 Haken statt Eingriffe in geteilte Funktionen (E-0024).** `game.update_hooks` (`fn(game, dt)`, nach
dem Wetter), `game.floor_hooks` (`fn(game)`, Ende von `load_floor`), `game.draw_hooks['ground']` und
`['top']` (`fn(game, view)`). `Game.__init__` lädt `combat_fx`, `events`, `districts`, falls die Datei
existiert, und ruft `attach(game)` vor der ersten Ebene; `events` lädt `events_gangs`. Ein fehlschlagender
Haken wird einmal gemeldet und entfernt.

**I-07 Drei Arten, sich anzuhängen.** (a) `combat_fx.attach` umhüllt `game.update` an der Instanz
(Treffer-Stopp); ein Aufruf über die Klasse umgeht ihn. (b) `telemetry.attach` und `meta.attach` umhüllen
Methoden an der Klasse, von außen und nur in `main.py` (E-0021, E-0057): `load_floor`, `hurt`, `kill`,
`complete`, `update`, `take_pickup`, `use_ability`, `use_item`, `draw`, `Player.add_mod`, `NPC.__init__`.
Wer eine dieser Signaturen ändert, zieht die Hüllen mit; der Fehler zeigt sich sonst erst beim echten
Start (L-11). (c) Haken.

## Spielregeln im Code

**I-13 Ein `Game` lebt den ganzen Lauf; `load_floor` baut nur die Ebene neu.** `game.time` zählt je
Ebene, `game.total_time` den Lauf (L-60). Nach einem Ebenenwechsel: `load_floor`, dann `update` mit
Haken, dann erst `draw` (L-38).

**I-09 Zahlen stehen an je einer Stelle (E-0040).** Kugeltempo, Leben und Schaden der Gegner in
`data.CALM`, Balance der Runde 3 in `data.BAL`, Welt-Tempo als Konstanten oben in `events.py`, Wetter in
`class Weather`. Ausnahmen: Das Lauftempo der Gegner steht je Art in `data.NPCS` mit Faktoren in
`actors.py`, die Split-Schwellen stehen in `Game.compute_views`. Übersicht mit Ort und Wert:
STELLSCHRAUBEN.md. `data.py` trägt auch alle deutschen Texte (L-73, L-74).

**I-19 Zehn Ebenen, zwei Bosse.** Fünf Bezirke mit je zwei Ebenen (`const.DISTRICTS`); Ebene 6 ist
K.R.A.M.P.U.S., Ebene 10 N.I.K.O.L.A.U.S. (`const.BOSS_FLOORS`). Boss-Ebenen haben keine Cyberpsychos und
eigene Regeln für Split und Welt-Systeme (L-102).

**I-08 Jede Schadensquelle läuft über `Game.hurt`** (Schadenstypen `data.DTYPES`, Widerstände,
Treffer-Effekte, Telemetrie). Nie Leben direkt abziehen.

**I-10 Fraktionen.** `gang` feindlich (benannte Gangs warnen zuerst); `corp` bei Alarm, als Boss oder ab
Ebene 9; `law` nur solange `game.wanted > 0`; `civil` neutral; `ally` nie; `psycho` Feind aller (auch
Zombies; "Cyberpsycho" ist `n.psycho`). Wer provoziert wurde, ist feindlich. Maßgeblich:
`NPC.hostile_to_players`, `Game.npc_enemies`, `Game.bullet_hits`. Fahndung nie direkt setzen, sondern
`game.crime(victim)`. Klon-Chips heißen `game.continues`. Die Schützen-Grenze `NPC.token_free` zählt je
Ziel über alle Fraktionen.

**I-14 Spielstand = Lagerfeuer-Stand des Laufs, nicht die Ebene.** `meta.save_run` schreibt im ersten
Bild jeder Ebene ab 2; Fortsetzen würfelt das Layout neu. Mitgespeichert wird jedes einfache Attribut
(bool, int, float, str) von Game und Player, dessen Name nicht mit `_` beginnt, nicht auf `_t` / `_cd`
endet und nicht in `_SAVE_SKIP` steht.
