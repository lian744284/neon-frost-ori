"""NEON FROST - district atmosphere (area D, round 2).

Everything here hangs on the Game extension points (floor/update/draw hooks) and only draws cached surfaces:
light strings between lamps, glowing windows with light falling on the ground, neon reflections on the floor,
embers above fires, steam, and the indoor rule of the Nordpol-Tower (no sky weather).
After the power is back (game.power_on) more windows are lit and all bulbs of the light strings burn."""
import math
import random
import pygame
import const as C

T = C.TILE
# streetlamp light per district: colour, intensity, radius
LAMP = {0: ((255, 190, 130), 0.85, 230), 1: ((255, 130, 100), 0.95, 225), 2: ((255, 166, 70), 0.82, 250),
        3: ((200, 228, 255), 0.8, 250), 4: ((255, 214, 150), 1.0, 250)}
STRING_P = {0: 0.4, 1: 1.0, 2: 0.2, 3: 0.35, 4: 0.9}
BULBS = {0: ((255, 200, 120), (255, 170, 90)), 1: ((255, 80, 200), (90, 230, 255), (255, 200, 80), (120, 255, 140), (255, 90, 80)),
         2: ((255, 170, 70), (255, 210, 140)), 3: ((200, 230, 255), (110, 210, 255)),
         4: ((255, 70, 70), (255, 210, 110), (90, 220, 120))}
WINDOW = {0: (255, 180, 100), 1: (255, 160, 120), 2: (255, 190, 110), 3: (180, 215, 255), 4: (255, 205, 130)}
STEAM_KINDS = {0: ('hydrant', 'dumpster'), 1: ('neon_sign', 'vending', 'hydrant'), 2: ('hydrant', 'generator'), 3: (), 4: ()}
_soft = {}
_puffs = []


def _hash(x, y):
    h = (int(x) * 73856093 ^ int(y) * 19349663) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    return h ^ (h >> 15)


def _soft_blob(w, h, col, k=1.0):
    """additive soft ellipse on black (blit with BLEND_RGB_ADD)"""
    key = (w, h, col, round(k, 2))
    s = _soft.get(key)
    if s is None:
        s = pygame.Surface((w, h))
        n = 7
        for i in range(n):
            f = (i + 1) / n
            c = tuple(int(v * k * f * f * 0.5) for v in col)
            rw, rh = int(w * (1 - i / n)), int(h * (1 - i / n))
            pygame.draw.ellipse(s, c, ((w - rw) // 2, (h - rh) // 2, rw, rh))
        _soft[key] = s
    return s


def _make_string(a, b, cols, rng):
    (x0, y0), (x1, y1) = a, b
    ln = math.hypot(x1 - x0, y1 - y0)
    sag = 12 + ln * 0.07
    left, top = min(x0, x1) - 4, min(y0, y1) - 4
    w, h = int(abs(x1 - x0)) + 8, int(abs(y1 - y0) + sag) + 10
    wire = pygame.Surface((w, h), pygame.SRCALPHA)
    ga = pygame.Surface((w, h), pygame.SRCALPHA)
    gb = pygame.Surface((w, h), pygame.SRCALPHA)
    n = max(4, int(ln / 13))
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x0 + (x1 - x0) * t - left, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t) - top))
    pygame.draw.lines(wire, (26, 26, 38), False, pts, 1)
    for i, (px, py) in enumerate(pts[1:-1]):
        c = cols[(i + rng.randrange(2)) % len(cols)] if len(cols) > 2 else cols[i % len(cols)]
        px, py = int(px), int(py)
        wire.fill(tuple(v // 3 + 20 for v in c), (px - 1, py + 1, 2, 3))
        g = ga if i % 2 == 0 else gb
        g.fill(c, (px - 1, py + 1, 3, 3))
        g.fill((255, 255, 255), (px, py + 2, 1, 1))
    return (left, top, w, h, wire, ga, gb)


def _floor(game):
    d = int(getattr(game, 'district', 0)) % 5
    rng = random.Random(getattr(game, 'floor', 1) * 977 + 5)
    st = {'d': d, 'strings': [], 'wins': [], 'refl': [], 'fires': [], 'steam': []}
    game._dz = st
    w = game.world
    if getattr(game, 'indoor', False):
        try:
            game.weather.state = 'klar'
            game.weather.forced = None
        except Exception:
            pass
    lamps = []
    for p in game.props:
        k = p.kind
        if k == 'streetlamp':
            lamps.append(p)
            L = getattr(p, 'light', None)
            if L:
                col, inten, rad = LAMP[d]
                try:            # floor 9: the tower lamps on the snowy forecourt bleached the snow (and the brothers) white
                    if (getattr(game, 'level', None) or {}).get('indoor_rects') and not is_indoor(game, p.x, p.y):
                        inten, rad = inten * 0.5, int(rad * 0.85)
                except Exception:
                    pass
                L[2], L[3], L[4] = rad, col, inten
        elif k in ('neon_sign', 'vending', 'atm'):
            L = getattr(p, 'light', None)
            if L:
                st['refl'].append((p, L[3]))
        elif k == 'fire_barrel':
            st['fires'].append(p)
        if k in STEAM_KINDS[d] and _hash(int(p.x), int(p.y)) % 3 != 0:
            st['steam'].append(p)
    # light strings from lamp to lamp (across the alleys)
    lamps.sort(key=lambda p: (p.x, p.y))
    used = set()
    for i, a in enumerate(lamps):
        if rng.random() > STRING_P[d] or len(st['strings']) >= 40:
            continue
        best = None
        for b in lamps[i + 1:]:
            dx = b.x - a.x
            if dx > 8.5 * T:
                break
            if dx < 2 * T or abs(b.y - a.y) > 3.5 * T or id(b) in used:
                continue
            dd = dx + abs(b.y - a.y)
            if best is None or dd < best[0]:
                best = (dd, b)
        if best:
            b = best[1]
            used.add(id(b))
            try:
                st['strings'].append(_make_string((a.x, a.base - 96), (b.x, b.base - 96), BULBS[d], rng))
            except Exception:
                pass
    # windows whose south face is visible
    tl = w.tiles
    for y in range(1, w.h - 1):
        row = tl[y]
        for x in range(1, w.w - 1):
            if row[x] == C.T_WINDOW and tl[y + 1][x] not in C.TALL_TILES:
                st['wins'].append((x, y, _hash(x // 2, y) % 100))


def is_indoor(game, x, y):
    """round 3: is the world pixel (x, y) under a roof? Whole-floor flag (level['indoor']) or level['indoor_rects']
    (tile rects x, y, w, h - floor 9: forecourt outside, tower inside)."""
    lv = getattr(game, 'level', None) or {}
    rects = lv.get('indoor_rects')
    if not rects:
        return bool(lv.get('indoor', False))
    tx, ty = x / C.TILE, y / C.TILE
    for (rx, ry, rw, rh) in rects:
        if rx <= tx < rx + rw and ry <= ty < ry + rh:
            return True
    return False


def _update(game, dt):
    try:                                        # floor 9: weather only while somebody is still out on the forecourt
        if (getattr(game, 'level', None) or {}).get('indoor_rects'):
            ps = [p for p in game.players if not getattr(p, 'dead', False)]
            game.indoor = bool(ps) and all(is_indoor(game, p.x, p.y) for p in ps)
    except Exception:
        pass
    if getattr(game, 'indoor', False):          # inside the tower: no sky, no weather
        wt = game.weather
        cur = wt.cur
        for k in ('snow', 'rain', 'storm', 'fog', 'clouds', 'sun', 'wind'):
            cur[k] = 0.0
        cur['amb'] = 1.0
        wt.flash = 0.0
        wt.announce = None
        wt.move_mult = wt.sight_mult = wt.noise_mult = 1.0
        if not wt.forced:
            wt.t += dt          # pause the weather clock under the roof (weather.update just took dt off); a pin to 999 froze the state for 16 minutes after a setback or a step back onto the forecourt


def _ground(game, v):
    st = getattr(game, '_dz', None)
    if not st:
        return
    gl = v.glow
    cx, cy, vw, vh = v.camx, v.camy, v.vw, v.vh
    d = st['d']
    on = game.power_on
    # light from windows on the ground
    lim = 78 if on else 34
    col = WINDOW[d]
    patch = _soft_blob(84, 60, col, 0.42 if on else 0.3)
    tiles = game.world.tiles
    for (x, y, h) in st['wins']:
        if h >= lim:
            continue
        sx, sy = x * T - cx, y * T - cy
        if sx < -90 or sx > vw + 40 or sy < -90 or sy > vh + 20 or tiles[y][x] != C.T_WINDOW:
            continue
        gl.blit(patch, (sx - 18, sy + T - 4), special_flags=pygame.BLEND_RGB_ADD)
    # neon mirrored in wet stone / ice / polished floors
    k = (0.5, 0.8, 0.5, 0.65, 0.5)[d]
    for p, c in st['refl']:
        if p.dead or p.disabled > 0:
            continue
        sx, sy = p.x - cx, p.base - cy
        if sx < -60 or sx > vw + 60 or sy < -40 or sy > vh + 40:
            continue
        b = _soft_blob(76, 30, c, k)
        gl.blit(b, (sx - 38, sy - 2), special_flags=pygame.BLEND_RGB_ADD)


def _top(game, v):
    st = getattr(game, '_dz', None)
    if not st:
        return
    fr, gl = v.frame, v.glow
    cx, cy, vw, vh = v.camx, v.camy, v.vw, v.vh
    tm = game.time
    d = st['d']
    on = game.power_on
    # glowing window panes
    lim = 78 if on else 34
    col = WINDOW[d]
    pane = tuple(int(c * (0.5 if on else 0.36)) for c in col)
    tiles = game.world.tiles
    for (x, y, h) in st['wins']:
        if h >= lim:
            continue
        sx, sy = x * T - cx, y * T - cy
        if sx < -T or sx > vw or sy < -T or sy > vh or tiles[y][x] != C.T_WINDOW:
            continue
        gl.fill(pane, (sx + 5, sy + T - C.WALL_H + 5, T - 10, C.WALL_H - 12), special_flags=pygame.BLEND_RGB_ADD)
    # embers above the trash fires
    for p in st['fires']:
        if p.dead:
            continue
        sx, sy = p.x - cx, p.base - cy
        if sx < -40 or sx > vw + 40 or sy < -10 or sy > vh + 110:
            continue
        for i in range(7):
            ph = (tm * (0.35 + 0.05 * i) + i * 0.37 + p.x * 0.01) % 1.0
            ex = sx + math.sin(ph * 7 + i * 2.1) * (5 + ph * 12)
            ey = sy - 34 - ph * 70
            f = 1 - ph
            gl.fill((int(255 * f), int(150 * f * f), int(40 * f * f)), (ex, ey, 2, 2))
    # steam
    if st['steam']:
        if not _puffs:
            for r in (9, 13, 17):
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, (220, 226, 240, 20), (r, r), r)
                pygame.draw.circle(s, (230, 236, 248, 24), (r - 2, r - 2), int(r * 0.6))
                _puffs.append(s)
        for p in st['steam']:
            if p.dead:
                continue
            sx, sy = p.x - cx, p.base - cy
            if sx < -40 or sx > vw + 40 or sy < -10 or sy > vh + 120:
                continue
            for i in range(4):
                ph = (tm * 0.28 + i * 0.25 + p.y * 0.013) % 1.0
                s = _puffs[min(2, int(ph * 3))]
                fr.blit(s, (sx + math.sin(ph * 5 + i) * 7 - s.get_width() // 2 + ph * 10, sy - p.h + 6 - ph * 46 - s.get_height() // 2))
    # light strings
    blink = int(tm * 1.6) % 2
    for (left, top, w, h, wire, ga, gb) in st['strings']:
        sx, sy = left - cx, top - cy
        if sx > vw or sx + w < 0 or sy > vh or sy + h < 0:
            continue
        fr.blit(wire, (sx, sy))
        if on:
            gl.blit(ga, (sx, sy))
            gl.blit(gb, (sx, sy))
        else:
            gl.blit(gb if blink else ga, (sx, sy))


def attach(game):
    game.is_indoor = lambda x, y: is_indoor(game, x, y)
    game.floor_hooks.append(_floor)
    game.update_hooks.append(_update)
    game.draw_hooks['ground'].append(_ground)
    game.draw_hooks['top'].append(_top)
