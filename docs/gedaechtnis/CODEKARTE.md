# CODEKARTE

generiert am 2026-12-26 - nicht von Hand ändern

Erzeugt von `tools_codekarte.py` aus dem Code im Wurzelordner (Python `ast`); maßgeblich bleibt der Code.
Größte Module zuerst. Lange Listen sind gekürzt: die längsten Methoden und Funktionen bleiben, `(+N)` zählt
den Rest. Öffentliche Namen; `Klasse(N)` = N Methoden ohne Liste; `*` = erst zur Laufzeit geladen; `Z.` = Zeilen.

## Spielmodule (25)

### game.py · ~3700 Z.
the game: level setup, combat, missions, weather, rendering of the world.
- nutzt: actors, audio, const, data, gfx, levelgen, music, settings, soundscape, world, combat_fx*, districts*, events*, stadtleben*
- class Weather: set_season, force, update
- class Game: load_floor, fire_weapon, hurt, use_ability, interact, do_interact, update, update_bullets, compute_views, draw_view, draw_actor, draw_overlay (+65)
- weitere Klassen: Bullet, Prop, View
- Funktionen: font, text_surf; 14 interne

### sprites_world.py · ~2900 Z.
procedural environment art (floors, walls, props, decals).
- nutzt: const
- weitere Klassen: _P(13)
- Funktionen: p_neon_sign, p_mainframe, p_car, p_xmas_tree, p_snowman, p_elevator, init (+43); 39 interne

### sprites_chars.py · ~2800 Z.
procedural character / weapon / icon / UI art (no asset files).
- nutzt: const
- class Cv: multi, rect, em, ell, poly, finish (+6)
- Funktionen: init, char, char_glow, hero, hero_corpse, hero_portrait, civilian_variant (+17); 51 interne

### ui.py · ~2300 Z.
UI: title, intro, loadout select, campfire rest stop, pause, game over, victory, HUD.
- nutzt: const, data, inputs, settings, audio*, meta*, sprites_chars*
- weitere Klassen: Skyline, ContinueScreen, TitleScreen, SelectScreen, RestScreen, PauseMenu, VictoryScreen (+7)
- Funktionen: load_secrets, save_secrets, font, text, panel, preload, draw_hud; 42 interne

### events.py · ~2300 Z.
area C: a living world. Event director (vehicles, incidents), wanted stars, services…
- nutzt: actors, const, data, events_gangs, game, gfx, settings
- class Events: reset, on_floor, populate, do_hack, npc_interact, start_incident, update_incident, scan, make_fortresses, update_ambulance, update, draw_top (+58)
- Funktionen: attach; 7 interne

### audio.py · ~2000 Z.
procedural audio (SFX + ambience + music), synthesised with numpy.
- weitere Klassen: _Song(9), _Mix
- Funktionen: pre_init, init, play, music, ambience, set_volume, update (+1); 70 interne

### levelgen.py · ~1900 Z.
procedural level generation (stdlib only).
- nutzt: const
- weitere Klassen: _Fail, _Gen(50)
- Funktionen: blocked_cells, validate, generate; 2 interne

### actors.py · ~1600 Z.
actors: players (the two brothers) and NPCs (AI, elites, cyberpsychos, bos…
- nutzt: const, data, gfx
- class Player(Actor): add_mod, dmg_mult, speed, update (+6)
- class NPC(Actor): update, calm_move, think, boss_update (+14)
- weitere Klassen: Actor(3)
- Funktionen: ang_diff, facing_of; 2 interne

### fx.py · ~1100 Z.
GPU post-processing (moderngl) with a plain-pygame fallback.
- nutzt: const
- class GLRenderer(_Base): toggle_fullscreen, render, screenshot
- class SoftRenderer(_Base): to_internal, toggle_fullscreen, render, screenshot
- weitere Klassen: _Base(3)
- Funktionen: create; 2 interne

### meta.py · ~730 Z.
persistent profile (profile.json) and savegame (savegame.json), both next…
- nutzt: actors, const, data
- Funktionen: continue_game, end_run, pages, attach (+21); 11 interne

### stadtleben.py · ~630 Z.
Stadtgedaechtnis, belebte Welt und Atmosphaere (Runde Stadtleben).
- nutzt: const, game, settings
- class Stadtleben: on_floor, update, draw_ground, draw_top (+5)
- Funktionen: load_memory, save_memory, attach; 4 interne

### events_gangs.py · ~610 Z.
area E: gangs that live. Named gangs with colours per street district, a h…
- nutzt: const, game, gfx
- class Gangs: hangout_spots, tick, start_war, update_war (+20)
- Funktionen: 2 interne

### combat_fx.py · ~530 Z.
area B: combat feel. Hit reactions, impact particles by body type, hit-sto…
- nutzt: actors, const, data, gfx
- Funktionen: on_hit, pre_kill, on_fire, reinforce (+6); 8 interne

### world.py · ~480 Z.
tile world: collision, destruction, doors, line of sight, pathfinding, lay…
- nutzt: const, gfx
- class World: los, path, damage_tile, draw_occ (+19)
- Funktionen: 1 interne

### data.py · ~450 Z.
game data: classes, weapons, items, cyber-mods, npc stats, texts (German).
- nutzt: const
- Funktionen: 2 interne

### main.py · ~360 Z.
entry point and state machine. Start with start.bat (or: .venv\Scripts\pyt…
- nutzt: actors, audio, const, data, fx, game, gfx, inputs, meta, music, present, settings, telemetry, ui
- Funktionen: snd, hush, main

### inputs.py · ~290 Z.
Eingabegeräte: Tastatur+Maus und Gamepads, als PlayerInput-Schnappschüsse.
- class InputManager: label, rumble, update, menu (+3)
- weitere Klassen: PlayerInput, _Repeat

### districts.py · ~280 Z.
district atmosphere (area D, round 2).
- nutzt: const
- Funktionen: is_indoor, attach; 7 interne

### gfx.py · ~270 Z.
sprite facade: wraps sprites_world / sprites_chars with caching + safe fal…
- nutzt: const, sprites_chars, sprites_world
- Funktionen: wall_face, weapon_rot, icon_tinted, marker (+25); 4 interne

### telemetry.py · ~230 Z.
session log ("black box"). Wraps Game methods from outside and writes one…
- Funktionen: log, attach; 4 interne

### soundscape.py · ~200 Z.
living district soundscape on top of the soundtrack.
- nutzt: audio
- class Soundscape: reset, stop, update

### music.py · ~160 Z.
soundtrack switchboard.
- nutzt: audio
- Funktionen: rescan, play; 5 interne

### settings.py · ~140 Z.
small persisted player settings (settings.json next to the game). Never ra…
- Funktionen: set, cycle, zoom_step, graphics (+8); 1 interne

### const.py · ~120 Z.
shared constants. This file is the CONTRACT between all modules.

### present.py · 19 Z.
the ONE place that turns a Game into the layers for fx (used by the main l…
- nutzt: ui
- Funktionen: draw_game

## Werkzeuge (20)

| Werkzeug | Erste Docstring-Zeile |
|---|---|
| tools_audio_test.py | Audio self-test for NEON FROST: renders every SFX + music/ambience loop… |
| tools_bot.py | Goal-directed headless playtest bot for NEON FROST. |
| tools_calm.py | pace meter ("how hectic is a fight?"). Headless, bot duo plays single f… |
| tools_char_sheet.py | throwaway preview tool: renders all sprites_chars art into _preview_cha… |
| tools_codekarte.py | Erzeugt docs/gedaechtnis/CODEKARTE.md und entscheidungen/INDEX.md aus d… |
| tools_final.py | Shorter all-floor check on the final code, with peak memory. |
| tools_flow.py | Integration test of main.py's state machine with a scripted input manag… |
| tools_fx_test.py | Synthetic test scene for fx.py - renders ~120 frames, prints ms/frame,… |
| tools_gedaechtnis_test.py | Doku-Test des Projektgedächtnisses (Größen, Pfade, Befehle, Links, Kenn… |
| tools_hitch.py | (kein Docstring) |
| tools_levelgen_test.py | Independent validation of levelgen.generate(): floors 1-10 x 30 seeds.… |
| tools_look.py | Look at the real game without disturbing anyone: renders through the re… |
| tools_music_levels.py | Measure loudness + length of the files in music/ and write music/levels… |
| tools_prof.py | (kein Docstring) |
| tools_quickcut.py | Quick trailer cut: record real bot gameplay off-screen, pick the most a… |
| tools_shot.py | Scripted combat + split-screen screenshots in a real window. |
| tools_sim.py | Headless smoke test: plays the game with random inputs across all floor… |
| tools_trailer_audio.py | Analyse music/trailer.* : length, loudness curve, drop, tempo, beat gri… |
| tools_ui_test.py | Headless UI test: drives every ui.py screen with a scripted fake input… |
| tools_world_sheet.py | Throwaway: contact sheet of all environment art -> _preview_world.png (… |
