"""NEON FROST - Atmosphaeren-Regie.

Eine einzige, ruhige Farb- und Lichtdramaturgie statt Effekt-Stapel:
Viertel, Jahreszeit, Wetter, Gefahr, Hoffnung, Stille und die Naehe der
Brueder werden zu wenigen weichen Werten verdichtet. Diese Werte steuern
Ambient-Farbe, Nebel, Neon-Reflexionen, Pre-baked-Licht, Staub/Blaetter/
Pollen/Atem und die Sound-Dichte. Alles ist deterministisch, gecacht und
an die Grafik-Einstellungen gebunden (Windows/Web gleiche Logik).
"""
import math
import pygame

DISTRICT_MOOD = {
    0: dict(warm=0.42, hope=0.45, dust=0.35, col=(255, 190, 130), counter=(90, 200, 255)),
    1: dict(warm=0.55, hope=0.62, dust=0.25, col=(255, 90, 210), counter=(90, 230, 255)),
    2: dict(warm=0.38, hope=0.40, dust=0.30, col=(255, 170, 70), counter=(90, 220, 210)),
    3: dict(warm=0.22, hope=0.34, dust=0.18, col=(170, 220, 255), counter=(255, 255, 255)),
    4: dict(warm=0.48, hope=0.28, dust=0.42, col=(255, 90, 80), counter=(255, 210, 110)),
}
SEASON_MOOD = {
    'winter': dict(warm=-0.08, hope=0.05, particle=(210, 235, 255), kind='atem'),
    'spring': dict(warm=0.05, hope=0.18, particle=(190, 255, 210), kind='pollen'),
    'summer': dict(warm=0.20, hope=0.14, particle=(255, 215, 150), kind='staub'),
    'autumn': dict(warm=0.02, hope=-0.04, particle=(255, 170, 90), kind='blaetter'),
}
_cache = {}


def _clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _mix(a, b, k):
    return a + (b - a) * _clamp(k)


def _gfx():
    try:
        import settings
        return settings.graphics()
    except Exception:
        return {'atmosphere_mult': 0.8, 'particle_mult': 0.7, 'prebaked_mult': 0.85, 'neon_mult': 1.0}


def _pool(w, h, col, alpha):
    key = (w, h, col, int(alpha))
    s = _cache.get(key)
    if s is None:
        if len(_cache) > 180:
            _cache.clear()
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(9, 0, -1):
            f = i / 9
            a = int(alpha * (1.12 - f) ** 1.6)
            pygame.draw.ellipse(s, (col[0], col[1], col[2], max(0, a)),
                                (w * (1 - f) / 2, h * (1 - f) / 2, w * f, h * f))
        _cache[key] = s
    return s


class Atmosphaere:
    def __init__(self, g):
        self.g = g
        self.values = dict(warm=0.45, hope=0.45, tension=0.0, quiet=0.0, wet=0.3, dust=0.3, bond=0.5)
        self.targets = dict(self.values)
        self.mood_name = 'Kalte Stadt, warmes Fensterlicht'
        self.quiet_t = 0.0
        self.last_quiet = -999.0

    def on_floor(self, g):
        # Kein harter Schnitt beim Ebenenwechsel: Werte bleiben, Ziele wandern.
        self.update(g, 0.0)

    def update(self, g, dt):
        d = DISTRICT_MOOD[int(getattr(g, 'district', 0)) % 5]
        season = SEASON_MOOD.get(getattr(g, 'season', 'winter'), SEASON_MOOD['winter'])
        wc = getattr(getattr(g, 'weather', None), 'cur', {}) or {}
        ev = getattr(g, 'events', None)
        stars = int(getattr(ev, 'stars', 0)) if ev else 0
        boss = getattr(g, 'boss', None)
        fighting = getattr(g, 'combat_t', 0.0) > 0 or bool(boss and getattr(boss, 'aggro', False) and not boss.dead)
        direktor = getattr(g, 'direktor', None)
        state = direktor.state if direktor else {}
        dist = {}
        if direktor:
            dist = direktor.d()
        trust = float(dist.get('trust', 0)) if dist else 0.0
        fear = float(dist.get('fear', 0)) if dist else 0.0
        festival = float(dist.get('festival', 0)) >= 2 if dist else False
        ruin = bool(dist.get('ruine')) if dist else False
        fortress = dist.get('fortress') in ('offen', 'widerstand') if dist else False
        brothers = state.get('brother', {}) if isinstance(state, dict) else {}
        bond = _clamp(0.5 + (float(brothers.get('trust', 50)) - 50) * 0.045 + float(brothers.get('bond', 0)) * 0.012
                      - float(brothers.get('streit', 0)) * 0.05)
        players = [p for p in getattr(g, 'players', []) if not getattr(p, 'downed', False)]
        close = 0.5
        if len(players) >= 2:
            close = _clamp(1.15 - math.hypot(players[0].x - players[1].x, players[0].y - players[1].y) / 620.0)
        quiet_spot = False
        stadt = getattr(g, 'stadtleben', None)
        if stadt and players:
            quiet_spot = any(g.near_player(x, y, 270) for x, y in getattr(stadt, 'quiet_spots', []))
        quiet = _clamp((0.75 if quiet_spot else 0.25) - (0.65 if fighting else 0) - stars * 0.08)
        if quiet > 0.62 and not fighting:
            self.quiet_t += dt
        else:
            self.quiet_t = max(0.0, self.quiet_t - dt * 2)
        # Stiller Moment: selten, kein Belohnungsregen, nur ein Satz und weicheres Licht.
        if self.quiet_t > 9.0 and g.total_time - self.last_quiet > 170.0:
            self.last_quiet = g.total_time
            self.quiet_t = 0.0
            lines = {
                'winter': 'Atem in der Kaelte. Lemar und Lian sagen kurz nichts - und das reicht.',
                'spring': 'Regen auf warmem Asphalt. Irgendwo oeffnet ein Markt.',
                'summer': 'Warme Nacht, ferne Musik. Die Stadt wirkt fast freundlich.',
                'autumn': 'Blaetter im Neonlicht. Heisser Tee waere jetzt richtig.',
            }
            for pl in getattr(g, 'players', []):
                if not getattr(pl, 'downed', False):
                    pl.acd = max(0.0, getattr(pl, 'acd', 0) - 3.0)
            g.toast(lines.get(getattr(g, 'season', 'winter'), lines['winter']) + ' Fähigkeiten laden schneller.', (255, 226, 185))
        self.targets = dict(
            warm=_clamp(d['warm'] + season['warm'] + (0.16 if festival else 0) + quiet * 0.13 - stars * 0.025 - (0.08 if ruin else 0)),
            hope=_clamp(d['hope'] + season['hope'] + trust * 0.035 + (0.18 if festival else 0) - fear * 0.025 - (0.12 if fortress else 0)),
            tension=_clamp(stars / 7.0 + (0.45 if fighting else 0) + (0.25 if boss and not boss.dead else 0)),
            quiet=quiet,
            wet=_clamp(float(wc.get('rain', 0)) * 0.85 + float(wc.get('fog', 0)) * 0.45 + (0.25 if getattr(g, 'season', '') == 'spring' else 0)),
            dust=_clamp(d['dust'] + (0.25 if getattr(g, 'indoor', False) else 0) - float(wc.get('rain', 0)) * 0.35),
            bond=_clamp(bond * 0.65 + close * 0.35),
        )
        k = 1.0 - math.exp(-max(0.0, dt) * 0.55) if dt else 0.18
        for key, target in self.targets.items():
            self.values[key] = _mix(self.values[key], target, k)
        v = self.values
        if v['tension'] > 0.62:
            self.mood_name = 'Sirenenlicht, enge Gassen'
        elif v['quiet'] > 0.62:
            self.mood_name = 'Stiller Moment zwischen Neon und Schnee'
        elif v['hope'] > 0.68:
            self.mood_name = 'Die Stadt traut sich wieder zu leuchten'
        elif v['wet'] > 0.62:
            self.mood_name = 'Nasse Strassen, Neon in jeder Pfütze'
        else:
            self.mood_name = 'Kalte Stadt, warmes Fensterlicht'
        g.atmo_values = dict(v)
        g.atmo_mood = self.mood_name

    def render_adjust(self, params):
        """Von Game.draw aufgerufen: nur weiche Skalierung vorhandener Shader-Werte."""
        gfx = _gfx()
        atmo = float(gfx.get('atmosphere_mult', 0.8))
        if atmo <= 0:
            return params
        v = self.values
        amb = list(params.get('ambient', (0.3, 0.32, 0.46)))
        # Warm/Kalt-Balance: Hoffnung waermt Schatten, Spannung kuehlt sie.
        warm_k = (v['warm'] - 0.45) * 0.24 * atmo + (v['hope'] - 0.45) * 0.09 * atmo - v['tension'] * 0.06 * atmo
        amb[0] = _clamp(amb[0] * (1.0 + warm_k), 0.03, 1.0)
        amb[1] = _clamp(amb[1] * (1.0 + warm_k * 0.35), 0.03, 1.0)
        amb[2] = _clamp(amb[2] * (1.0 - warm_k * 0.75), 0.03, 1.0)
        params['ambient'] = tuple(amb)
        params['fog'] = _clamp(float(params.get('fog', 0)) * (0.88 + v['wet'] * 0.28) + v['quiet'] * 0.025 * atmo)
        params['prebaked'] = float(params.get('prebaked', 0.85)) * (0.82 + v['wet'] * 0.34 + v['hope'] * 0.12) * (0.75 + 0.25 * atmo)
        params['neon'] = float(params.get('neon', 1.0)) * (0.92 + v['wet'] * 0.46 + v['tension'] * 0.18 - v['quiet'] * 0.10 + v['hope'] * 0.08)
        params['post'] = float(params.get('post', 0.8)) * (0.98 + v['tension'] * 0.12 + v['quiet'] * 0.05 + v['wet'] * 0.05)
        params['clouds'] = _clamp(float(params.get('clouds', 0)) * (0.9 + v['wet'] * 0.2))
        return params

    def draw_ground(self, g, v):
        gfx = _gfx()
        atmo = float(gfx.get('atmosphere_mult', 0.8))
        pre = float(gfx.get('prebaked_mult', 0.85))
        if atmo <= 0:
            return
        d = DISTRICT_MOOD[int(getattr(g, 'district', 0)) % 5]
        vals = self.values
        # Zwei ruhige, grosse Lichtatem-Pools an festen Weltpunkten: Tiefe ohne Flackern.
        cell = 620
        x0 = int((v.camx - 300) // cell) - 1
        x1 = int((v.camx + v.vw + 300) // cell) + 1
        y0 = int((v.camy - 260) // cell) - 1
        y1 = int((v.camy + v.vh + 260) // cell) + 1
        for gx in range(x0, x1 + 1):
            for gy in range(y0, y1 + 1):
                h = (gx * 73856093) ^ (gy * 19349663) ^ (int(getattr(g, 'district', 0)) * 83492791)
                if h % 3:
                    continue
                wx = gx * cell + (h >> 4) % 360
                wy = gy * cell + (h >> 9) % 360
                px, py = wx - v.camx, wy - v.camy
                col = d['col'] if h % 2 else d['counter']
                breath = 0.82 + 0.18 * math.sin(g.time * 0.45 + (h % 17))
                alpha = (10 + 22 * vals['hope'] + 14 * vals['wet']) * atmo * pre * breath
                pool = _pool(430, 190, col, alpha)
                v.glow.blit(pool, (px - 215, py - 80))
                if vals['wet'] > 0.28:
                    # Gebrochene Reflexionslinie statt Spiegel-Kopie: nass, aber lesbar.
                    for i in range(3):
                        yy = py + 18 + i * 15 + math.sin(g.time * 1.4 + i + h) * 2
                        length = 90 - i * 18
                        c = tuple(int(ch * (0.10 + 0.16 * vals['wet']) * atmo) for ch in col)
                        pygame.draw.line(v.glow, c, (px - length, yy), (px + length, yy), 2)

    def draw_top(self, g, v):
        gfx = _gfx()
        atmo = float(gfx.get('atmosphere_mult', 0.8))
        pm = float(gfx.get('particle_mult', 0.7))
        if atmo <= 0 or pm <= 0:
            return
        season = SEASON_MOOD.get(getattr(g, 'season', 'winter'), SEASON_MOOD['winter'])
        col = season['particle']
        vals = self.values
        # Sparse Luftpartikel in Weltkoordinaten: Staub/Pollen/Blaetter, kein Schneesturm-Ersatz.
        count = int((26 + 42 * vals['dust'] + 24 * vals['quiet']) * pm * atmo)
        if getattr(g, 'indoor', False):
            count = int(count * 1.25)
        wind = float((getattr(getattr(g, 'weather', None), 'cur', {}) or {}).get('wind', 0.2))
        for i in range(max(0, count)):
            seed = i * 2654435761
            spanx, spany = v.vw + 240, v.vh + 180
            speed = 7 + (seed % 13)
            x = ((seed % 1009) / 1009 * spanx + g.time * speed * (0.35 + wind) + math.sin(g.time * 0.7 + i) * 9) % spanx - 120
            y = ((seed >> 8) % 997) / 997 * spany + math.sin(g.time * (0.45 + (i % 5) * 0.08) + i * 1.7) * 14
            if season['kind'] == 'blaetter':
                y = (y + g.time * (10 + i % 7)) % spany - 60
                pygame.draw.ellipse(v.frame, tuple(int(c * 0.55 * atmo) for c in col), (x, y, 5, 3))
            elif season['kind'] == 'pollen':
                pygame.draw.circle(v.glow, tuple(int(c * 0.28 * atmo) for c in col), (int(x), int(y)), 2)
            else:
                pygame.draw.circle(v.glow, tuple(int(c * (0.10 + 0.16 * vals['dust']) * atmo) for c in col), (int(x), int(y)), 1)
        # Atemwolken im Winter, nur wenn es ruhig ist und die Brueder nah sind.
        if getattr(g, 'season', 'winter') == 'winter' and vals['quiet'] > 0.38 and not getattr(g, 'indoor', False):
            for p in getattr(g, 'players', []):
                if getattr(p, 'downed', False):
                    continue
                phase = (g.time * 0.42 + (0.35 if getattr(p, 'brother', '') == 'small' else 0.0)) % 1.0
                if phase > 0.42:
                    continue
                px, py = p.x - v.camx, p.y - v.camy - 42
                if -40 < px < v.vw + 40 and -40 < py < v.vh + 40:
                    r = 8 + phase * 34
                    pool = _pool(int(r * 2.2), int(r * 0.9), (210, 232, 255), int(26 * (1 - phase / 0.42) * atmo))
                    v.frame.blit(pool, (px - r * 1.1 + phase * 18, py - r * 0.45))
        # Sanfte Nebelbank am Bildrand, nicht ueber der Spielfigur-Mitte.
        if vals['wet'] > 0.35 and not getattr(g, 'indoor', False):
            fog_col = DISTRICT_MOOD[int(getattr(g, 'district', 0)) % 5]['counter']
            for i, yy in enumerate((v.vh * 0.16, v.vh * 0.82)):
                xx = math.sin(g.time * 0.11 + i * 2.4) * 90
                pool = _pool(int(v.vw * 0.92), 150, fog_col, int(15 * vals['wet'] * atmo))
                v.frame.blit(pool, (xx - v.vw * 0.18, yy - 75))


def attach(game):
    atmo = Atmosphaere(game)
    game.atmosphaere = atmo
    game.atmo_values = dict(atmo.values)
    game.atmo_mood = atmo.mood_name
    game.floor_hooks.append(lambda g: atmo.on_floor(g))
    game.update_hooks.append(lambda g, dt: atmo.update(g, dt))
    game.draw_hooks['ground'].append(lambda g, v: atmo.draw_ground(g, v))
    game.draw_hooks['top'].append(lambda g, v: atmo.draw_top(g, v))
