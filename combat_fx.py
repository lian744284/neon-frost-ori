"""NEON FROST - area B: combat feel. Hit reactions, impact particles by body type, hit-stop, death effects,
muzzle flashes + shell casings, reload bar above the brothers, 'VERRIEGELT' feedback, loud-fight alarm with
reinforcements and the silent-mission bonus. game.py calls the on_* functions from its combat functions through
game.cfx (this module); every entry point is guarded so that nothing in here can stop the game loop."""
import math
import random
import sys
import pygame
import const as C
import data as D

T = C.TILE
TAU = math.tau
RAPID = ('smg', 'minigun', 'flamer', 'snowgun')
HEAVY = ('shotgun', 'rocket', 'railgun', 'launcher', 'giftgun')
CASING = ('pistol', 'smg', 'shotgun', 'minigun')


def _safe(fn):
    def w(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:          # never crash the loop because of an effect
            if not getattr(w, 'told', False):
                w.told = True
                print('combat_fx.%s failed: %r' % (fn.__name__, e))
            return None
    w.__name__ = fn.__name__
    return w


def attach(g):
    g.cfx = sys.modules[__name__]
    g.hitstop = 0.0
    g._hitstop_at = -9.0
    g._hitsnd_at = -9.0
    g._lock_msg = {}
    g._mod_ok = 0
    g._alarm_seen = False
    g._reinf_done = False
    g._mdone = 0
    g._loud = 0.0
    g._reinf_wait = None
    orig = g.update

    def update(dt, _o=orig, _g=g):
        hs = getattr(_g, 'hitstop', 0.0)
        if hs > 0:                      # hit-stop: a few frames of near-freeze, counted in real time
            _g.hitstop = hs - dt
            dt *= 0.05
        return _o(dt)
    g.update = update
    g.update_hooks.append(_update)
    g.floor_hooks.append(_floor)
    g.draw_hooks['top'].append(_draw_top)
    g.draw_hooks['ground'].append(_draw_tells)


def _part(g, x, y, vx, vy, life, color, size, glow):
    if len(g.particles) < 380:           # calm pass: a fight has to stay readable at zoom 1.35
        g.particles.append([x, y, vx, vy, life * (0.6 + random.random() * 0.6), life, color, size, glow])


def spray(g, x, y, ang, n, color, speed=220, cone=0.7, life=0.4, size=3, glow=False):
    for _ in range(n):
        a = ang + random.uniform(-cone, cone)
        s = speed * random.uniform(0.35, 1.0)
        _part(g, x, y, math.cos(a) * s, math.sin(a) * s, life, color, size, glow)


def stop(g, t):
    """request a hit-stop of t seconds (never stacks, never more often than every 0.3 s)"""
    if g.time - g._hitstop_at > 0.3:
        g._hitstop_at = g.time
        g.hitstop = max(g.hitstop, t)


def _src_key(src, melee):
    if src is None or not getattr(src, 'is_player', False):
        return None
    if melee:
        return src.melee
    gun = src.gun
    return gun['key'] if gun else None


# --------------------------------------------------------------------------------------------- hits
@_safe
def on_hit(g, n, dmg, mult, dtype, src, kx, ky, melee):
    """an NPC was hit (not damage over time): number, particles, stagger, sound, hit-stop"""
    srcp = src is not None and getattr(src, 'is_player', False)
    k = math.hypot(kx, ky)
    if k > 1:
        ang = math.atan2(ky, kx)
    elif src is not None:
        ang = math.atan2(n.y - src.y, n.x - src.x)
    else:
        ang = random.random() * TAU
    key = _src_key(src, melee)
    rapid = key in RAPID or key == 'chainsaw'
    crit = srcp and getattr(src, 'last_crit', False)
    # ---- damage number: crit / weak spot / resisted look clearly different
    if rapid and not crit:
        n._dn_acc = getattr(n, '_dn_acc', 0.0) + dmg
        if g.time - getattr(n, '_dn_at', -9.0) > 0.3 or n.hp <= 0:
            n._dn_at = g.time
            dmg_show, n._dn_acc = n._dn_acc, 0.0
        else:
            dmg_show = 0.0
    else:
        dmg_show = dmg
    if dmg_show >= 1:
        dmg, dmg_keep = dmg_show, dmg
        if crit:
            g.float_text(n.x, n.y - 50, 'KRIT %d!' % round(dmg), (255, 150, 60), 19)
        elif mult > 1.25:
            g.float_text(n.x, n.y - 46, '%d!' % round(dmg), (255, 235, 90), 17)
        elif mult < 0.75:
            g.float_text(n.x, n.y - 42, '%d' % round(dmg), (135, 140, 155), 11)
        else:
            g.float_text(n.x, n.y - 44, '%d' % round(dmg), (255, 255, 255), 14)
        dmg = dmg_keep
    elif mult < 0.75 and not rapid:
        g.float_text(n.x, n.y - 42, 'ABGEPRALLT', (135, 140, 155), 11)
    # ---- impact particles by body type
    x, y = n.x, n.y - 18
    big = dmg >= 24
    cnt = 1 if rapid else (5 if big else 3)      # calm pass: capped particles per hit
    if n.body == 'flesh':
        spray(g, x, y, ang, cnt, (205, 25, 38), 260 if big else 180, 0.55, 0.45, 3)
        if big:
            spray(g, x, y, ang, 2, (140, 10, 22), 150, 0.9, 0.6, 4)
    elif n.body == 'armor':
        spray(g, x, y, ang + math.pi, cnt, (255, 225, 150), 300, 0.9, 0.22, 2, True)     # sparks fly back off the plate
        spray(g, x, y, ang, 1 + big, (120, 125, 140), 140, 0.8, 0.5, 3)
    else:
        spray(g, x, y, ang + math.pi, cnt, (150, 235, 255), 320, 1.1, 0.25, 2, True)
        spray(g, x, y, ang, 1 + 2 * big, (26, 24, 32), 130, 0.8, 0.7, 3)                 # oil
        if big:
            spray(g, x, y, ang, 2, (255, 210, 110), 240, 1.3, 0.3, 2, True)
    # ---- stagger: a short flinch, at most every 0.6 s per enemy so rapid fire cannot stun-lock
    if not n.boss and g.time - getattr(n, 'stag_at', -9.0) > 0.6:
        dur = 0.07 + min(0.2, dmg / max(1.0, n.maxhp) * 0.35) + (0.07 if melee else 0.0) + min(0.08, k / 5000.0)
        if n.body == 'armor':
            dur *= 0.55
        elif n.body == 'robot':
            dur *= 0.8
        if n.psycho:
            dur *= 0.4
        n.hitstun = max(getattr(n, 'hitstun', 0.0), dur)
        n.stag_at = g.time
    # ---- hit-confirm sound per body type (throttled) and hit-stop for heavy single hits
    if srcp:
        if g.time - g._hitsnd_at > (0.09 if rapid else 0.03):
            g._hitsnd_at = g.time
            g.sfx({'flesh': 'hit_flesh', 'armor': 'hit_armor'}.get(n.body, 'hit_robot'), n.x, n.y, 0.3 if rapid else 0.5)
        if not rapid and n.hp > 0 and (dmg >= 40 or (melee and dmg >= 24)):
            stop(g, 0.04)


@_safe
def pre_kill(g, n, src, melee):
    """before the corpse is stamped: throw the body back along the last knock, death effects, kill confirm"""
    srcp = src is not None and getattr(src, 'is_player', False)
    k = math.hypot(n.kvx, n.kvy)
    ang = math.atan2(n.kvy, n.kvx) if k > 1 else random.random() * TAU
    x0, y0 = n.x, n.y
    if k > 60 and not n.boss:
        d = min(54.0, k * 0.11)
        n.x, n.y, _, _ = g.world.move(n.x, n.y, math.cos(ang) * d, math.sin(ang) * d, n.r * 0.8, n.flying)
    robot = n.body == 'robot'
    key = _src_key(src, melee)
    rapid = key in RAPID or key == 'chainsaw'
    steps = 3
    for i in range(steps):                                   # trail from where he stood to where he lands
        f = i / (steps - 1)
        px, py = x0 + (n.x - x0) * f, y0 + (n.y - y0) * f
        if robot:
            spray(g, px, py - 12, ang, 2, (255, 200, 90), 260, 1.6, 0.4, 2, True)
            spray(g, px, py - 8, ang, 1, (26, 24, 32), 120, 1.4, 0.8, 4)
        else:
            spray(g, px, py - 14, ang, 3, (200, 22, 34), 240, 0.9, 0.55, 3)
    if robot:                                                # robots go up in a proper little explosion (no damage)
        g.light_flash(n.x, n.y - 10, 180, (255, 200, 120), 0.2, 1.3)
        g.ring(n.x, n.y, 44, (255, 215, 130))
        spray(g, n.x, n.y - 14, 0, 9, (255, 230, 150), 340, math.pi, 0.4, 2, True)
        spray(g, n.x, n.y - 14, 0, 4, (80, 78, 84), 110, math.pi, 1.0, 5)
        g.sfx('explosion', n.x, n.y, 0.32)
        g.shake(2.2)
    else:
        spray(g, n.x, n.y - 14, 0, 5, (150, 12, 24), 150, math.pi, 0.7, 4)
        try:
            import gfx
            if not n.flying and (abs(n.x - x0) + abs(n.y - y0)) > 14:
                g.world.stamp(gfx.decal('blood', random.randrange(3)), (x0 + n.x) / 2, (y0 + n.y) / 2 + 4)
        except Exception:
            pass
        if n.body == 'armor':
            spray(g, n.x, n.y - 16, ang + math.pi, 6, (255, 225, 150), 280, 1.2, 0.25, 2, True)
    if srcp:
        g.ring(n.x,n.y-12,30,(255,235,170)); g.light_flash(n.x,n.y-14,120,(255,220,150),0.1,0.8)
        g.sfx('kill_confirm', n.x, n.y, 0.5 if not rapid else 0.38)
        if not rapid:
            stop(g, 0.05 if (melee or key in HEAVY or n.affixes or n.psycho) else 0.03)
            g.shake(1.8)
        if n.psycho:
            g.flash(0.1)


@_safe
def on_fire(g, owner, key, ox, oy, ang, col):
    """muzzle flash particles, shell casings, a small screen kick for heavy guns; loud fights raise the alarm"""
    isp = owner.is_player
    if key in ('tesla', 'railgun', 'tranq', 'snowgun', 'flamer'):
        n = 0
    elif key in HEAVY:
        n = 6
    else:
        n = 2 if key in RAPID else 3
    if n and not isp:
        n = 1                           # calm pass: enemy muzzles only glint
    if n:
        spray(g, ox + math.cos(ang) * 8, oy + math.sin(ang) * 8, ang, n, (255, 235, 170), 420 if key in HEAVY else 300,
              0.32 if key != 'shotgun' else 0.5, 0.11, 3 if key in HEAVY else 2, True)
    if isp:
        # Mündungsstern: kurze, lesbare Linien statt nur Partikelwolke
        for _da,_ln in ((0,26),(-0.45,15),(0.45,15)):
            _a=ang+_da; g.beams.append([ox,oy,ox+math.cos(_a)*_ln,oy+math.sin(_a)*_ln,(255,225,150),0.055,0.055,3])
        g.light_flash(ox,oy,95,col,0.06,0.9)
    if isp and key in CASING and (key != 'minigun' or random.random() < 0.5):
        a = ang + math.pi / 2 * random.choice((-1, 1)) + random.uniform(-0.4, 0.4)
        s = random.uniform(70, 130)
        _part(g, owner.x, owner.y - 20, math.cos(a) * s, math.sin(a) * s - 30, 0.5,
              (225, 60, 50) if key == 'shotgun' else (215, 175, 80), 2, False)
    if not isp:
        return
    if key in HEAVY:
        g.shake(5 if key in ('rocket', 'railgun') else 4.2)
        owner.knock(-math.cos(ang) * (70 if key != 'railgun' else 110), -math.sin(ang) * (70 if key != 'railgun' else 110))
    w = D.WEAPONS[key]
    # a loud fight inside a restricted building calls the house alarm once per floor, with reinforcements
    if w['noise'] >= 380 and g.world.restricted_px(owner.x, owner.y):
        g._loud += min(1.0, 1.5 / max(0.5, w['rate']))      # about 8 s of sustained loud fire
        if g._loud >= 6.0 and not g._reinf_done and not getattr(g, 'boss', None):
            g._reinf_done = True            # one wave per floor, never more
            g.alarm_on(owner.x, owner.y, 'Schüsse im Sperrbereich - ALARM! Verstärkung ist unterwegs.')
            g._reinf_wait = [8.0, owner]    # calm pass: it arrives after a readable delay, through a door


@_safe
def on_swing(g, owner, ang, reach, half, col):
    """a short bright arc of sparks along the edge of every melee swing of a brother"""
    n = 5
    for i in range(n):
        a = ang - half + 2 * half * (i + 0.5) / n
        r = reach * 0.8
        _part(g, owner.x + math.cos(a) * r, owner.y - 14 + math.sin(a) * r * 0.9, math.cos(a) * 90, math.sin(a) * 90, 0.16, col, 3, True)


@_safe
def reinforce(g, p):
    from actors import NPC
    n = 2 + (1 if g.floor >= 6 else 0)
    w = g.world
    # entry point: a door out of sight, 400-800 px away (reinforcements walk in, they do not appear next to the brothers)
    doors = []
    cx, cy = int(p.x // T), int(p.y // T)
    for ty in range(cy - 20, cy + 21):
        for tx in range(cx - 20, cx + 21):
            if w.tile(tx, ty) in (C.T_DOOR, C.T_DOOR_LOCKED):
                x, y = tx * T + T / 2, ty * T + T / 2
                d = math.hypot(x - p.x, y - p.y)
                if 400 < d < 800 and all(math.hypot(x - q.x, y - q.y) > 380 and not w.los(q.x, q.y, x, y) for q in g.players):
                    doors.append((d, x, y))
    doors.sort()
    spots = []
    if doors:
        _, dx_, dy_ = doors[0]
        for i in range(n):
            spots.append(w.free_spot_near(dx_ + random.uniform(-30, 30), dy_ + random.uniform(-30, 30), 10))
    else:
        for i in range(16):
            if len(spots) >= n:
                break
            a = random.random() * TAU
            d = random.uniform(480, 680)
            x, y = w.free_spot_near(p.x + math.cos(a) * d, p.y + math.sin(a) * d, 10)
            if math.hypot(x - p.x, y - p.y) < 400 or any(w.los(q.x, q.y, x, y) for q in g.players):
                continue
            spots.append((x, y))
    for made, (x, y) in enumerate(spots):
        kind = 'guard' if made % 3 != 2 else ('heavy' if g.floor >= 4 else 'drone')
        q = NPC(g, {'kind': kind, 'x': x / T, 'y': y / T, 'behavior': 'wander'})
        q.alerted = q.provoked = True
        q.state, q.goal, q.search_t = 'search', (p.x, p.y), 16.0
        g.npcs.append(q)
    if spots:
        g.toast('Verstärkung ist eingetroffen.', (255, 150, 110))


@_safe
def locked(g, tx, ty, who=None):
    """a locked door shrugged off an attack that cannot open it"""
    t = g._lock_msg.get((tx, ty), -9.0)
    if g.time - t < 1.1:
        return
    g._lock_msg[(tx, ty)] = g.time
    x, y = tx * T + T / 2, ty * T + T / 2
    g.float_text(x, y - 30, 'VERRIEGELT', (255, 120, 120), 14)
    g.sfx('door_locked', x, y, 0.6)
    spray(g, x, y - 10, 0, 3, (255, 220, 150), 160, math.pi, 0.2, 2, True)
    if who is not None and not getattr(g, '_lock_tip', False):
        g._lock_tip = True
        g.toast('Verriegelt: Schlüsselkarte, Hack, Sprengstoff, Türöffner, Abrissbirne - oder lange und laut aufbrechen.', (255, 190, 150))


@_safe
def on_explode(g, x, y, radius):
    """extra body for every explosion: second ring, flying debris, embers, a short white flash for big ones"""
    g.ring(x, y, radius * 0.55, (255, 240, 200))
    spray(g, x, y, 0, 6, (60, 56, 60), radius * 3.2, math.pi, 0.7, 4)
    spray(g, x, y, 0, 6, (255, 150, 50), radius * 3.0, math.pi, 0.55, 3, True)
    if radius > 100:
        g.flash(0.1, (1.0, 0.85, 0.6))
        stop(g, 0.04)


# --------------------------------------------------------------------------------------------- hooks
def _floor(g):
    g._alarm_seen = False
    g._reinf_done = False
    g._mdone = 0
    g._loud = 0.0
    g._lock_msg = {}
    g.hitstop = 0.0
    g._hitstop_at = -9.0            # g.time restarts at 0 on every floor
    g._hitsnd_at = -9.0
    g._reinf_wait = None
    # calm pass: the challenge comes from armour and damage types, on every floor - some gang members wear plates,
    # and on the late floors a few more enemies carry an elite implant (never the speed one)
    cl = D.CALM
    pl = getattr(g, 'players', None) or []
    elite_plus = D.BAL['elite_mods'] * min(D.BAL['mod_max'], sum(len(p.mods) for p in pl) / max(1, len(pl)))
    for n in g.npcs:
        if n.dead or n.psycho or n.boss or getattr(n, 'target_mark', False):
            continue
        if n.kind in ('thug', 'gunner') and not n.affixes and n.body == 'flesh' \
                and random.random() < cl['armor_chance'] + cl['armor_floor'] * g.floor:
            n.body = 'armor'
            n.maxhp = n.hp = n.maxhp * 1.2
            n.name = 'Gepanzerter ' + n.name
        elif g.floor >= 6 and not n.affixes and n.kind in ('guard', 'heavy', 'ninja', 'thug', 'gunner', 'drone', 'elfbot') \
                and random.random() < cl['elite_late'] + elite_plus:
            n.add_affix(random.choice(['panzer', 'schild', 'feuer', 'frost', 'vampir']))
    _early_weapon(g)


@_safe
def _early_weapon(g):
    """B7: floors 1-3 always have one free gun close to the start (the brothers found too few weapons early)"""
    if g.floor > D.BAL['early_floors']:
        return
    have = set()
    for p in g.players:
        have.update(q['key'] for q in p.guns)
    pool = [k for k in (['smg', 'shotgun'] if g.floor == 1 else ['smg', 'shotgun', 'rifle', 'snowgun', 'tesla', 'ricochet']) if k not in have]
    if not pool:
        return
    sx, sy = g.level['start'][0] * T, g.level['start'][1] * T
    w = g.world
    best = None
    a0 = random.random() * TAU
    for i in range(12):
        a = a0 + i * TAU / 12
        for d in (230, 170, 300):
            x, y = sx + math.cos(a) * d, sy + math.sin(a) * d
            if w.box_free(x, y, 12) and w.los(sx, sy, x, y):
                best = (x, y)
                break
        if best:
            break
    if best is None:
        best = w.free_spot_near(sx + 120, sy + 40, 12)
    g.add_pickup(random.choice(pool), best[0], best[1])


def _update(g, dt):
    if g._loud > 0:
        g._loud = max(0.0, g._loud - dt * 0.8)
    rw = getattr(g, '_reinf_wait', None)
    if rw:
        rw[0] -= dt
        if rw[0] <= 0:
            g._reinf_wait = None
            reinforce(g, rw[1])
    if g.alarm > 0 or g.wanted > 0:
        g._alarm_seen = True
    done = sum(1 for m in g.missions if m.get('done'))
    if done > g._mdone:
        if not g._alarm_seen and g.floor not in C.BOSS_FLOORS:
            bonus = (25 + 8 * g.floor) * (done - g._mdone)
            g.credits += bonus
            g.total_credits += bonus
            g.toast('Lautlos erledigt - kein Alarm: +%d Credits Bonus' % bonus, (150, 255, 200))
            for p in g.players:
                if not p.downed:
                    g.float_text(p.x, p.y - 70, 'LAUTLOS +%d' % bonus, (150, 255, 200), 15)
    g._mdone = done


def _draw_top(g, v):
    for p in g.players:
        rt = getattr(p, 'reload_t', 0.0)
        if rt <= 0 or p.downed:
            continue
        x, y = int(p.x - v.camx), int(p.y - v.camy) - 64
        if not (-40 < x < v.vw + 40 and -40 < y < v.vh + 40):
            continue
        w = 36
        fw = int(w * max(0.0, min(1.0, 1 - rt / max(0.01, getattr(p, 'reload_max', 1.0)))))
        v.frame.fill((10, 12, 20), (x - w // 2 - 1, y - 1, w + 2, 6))
        v.frame.fill((255, 205, 95), (x - w // 2, y, fw, 4))
        v.glow.fill((110, 80, 25), (x - w // 2, y, fw, 4))
    # B2: charge of the Polarstern (cyan) and heat of the chainsaw (orange, red while it is locked)
    for p in g.players:
        if p.downed:
            continue
        gun = p.gun
        f = None
        if gun and gun['key'] == 'railgun' and p.spin > 0 and getattr(p, 'reload_t', 0.0) <= 0:
            f = min(1.0, p.spin / max(0.05, D.BAL['rail_charge']))
            col, gc = ((120, 255, 255), (30, 100, 100)) if f < 1.0 else ((255, 255, 255), (90, 160, 160))
        elif getattr(p, 'saw_heat', 0.0) > 0.05 and D.WEAPONS[p.melee]['special'] == 'saw':
            f = min(1.0, p.saw_heat) if p.saw_lock <= 0 else max(0.0, min(1.0, p.saw_lock / max(0.1, D.BAL['saw_lock_s'])))
            col, gc = ((255, 70, 50), (120, 25, 15)) if p.saw_lock > 0 else ((255, 190, 80), (100, 65, 20))
        if f is None:
            continue
        x, y = int(p.x - v.camx), int(p.y - v.camy) - 71
        if not (-40 < x < v.vw + 40 and -40 < y < v.vh + 40):
            continue
        w = 36
        fw = int(w * f)
        v.frame.fill((10, 12, 20), (x - w // 2 - 1, y - 1, w + 2, 6))
        v.frame.fill(col, (x - w // 2, y, fw, 4))
        v.glow.fill(gc, (x - w // 2, y, fw, 4))


# --------------------------------------------------------------------------------------------- tells (calm pass)
def _draw_tells(g, v):
    """every enemy attack is announced on the ground before it lands: aim line for shots, growing arc for blows,
    line / circle / ring for the boss attacks. Drawn into the glow layer under the actors."""
    gl = v.glow
    cx, cy, vw, vh = v.camx, v.camy, v.vw, v.vh
    for n in g.active:
        if n.dead or n.boss or n.windup <= 0 or not n.weapon:
            continue
        x, y = n.x - cx, n.y - cy
        if not (-80 < x < vw + 80 and -80 < y < vh + 80):
            continue
        w = D.WEAPONS.get(n.weapon)
        if w is None:
            continue
        wm = max(0.05, getattr(n, 'windup_max', 0.4) or 0.4)
        f = max(0.0, min(1.0, 1 - n.windup / wm))           # 0 = just announced, 1 = now
        if w['melee']:
            reach = w['reach'] + n.r + 14
            half = math.radians(w['arc']) / 2
            r = int(reach * (0.45 + 0.55 * f))
            col = (int(110 + 120 * f), int(60 - 20 * f), 30)
            pts = [(x, y)]
            for i in range(9):
                a = n.ang - half + 2 * half * i / 8
                pts.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.9))
            pygame.draw.polygon(gl, col, pts, 3)
        else:
            t = n.target
            ln = 300
            if t is not None:
                ln = max(90.0, min(520.0, math.hypot(t.x - n.x, t.y - n.y) + 50))
            col = (int(90 + 150 * f), 30, 30)
            sx, sy = x + math.cos(n.ang) * 22, y - 22 + math.sin(n.ang) * 22
            pygame.draw.line(gl, col, (sx, sy), (sx + math.cos(n.ang) * ln, sy + math.sin(n.ang) * ln), 2 if f < 0.6 else 3)
            pygame.draw.circle(gl, (255, 90, 70), (sx, sy), int(3 + 4 * f))
    b = getattr(g, 'boss', None)
    if b is None or b.dead or not b.aggro:
        return
    x, y = b.x - cx, b.y - cy
    m, t = b.b_mode, b.b_timer
    if m == 'charge' and t < 0.95:
        f = min(1.0, t / 0.95)
        pygame.draw.line(gl, (int(110 + 110 * f), 30, 20), (x, y), (x + math.cos(b.b_ang) * 430, y + math.sin(b.b_ang) * 430), int(8 + 26 * f))
    elif m == 'sweep':
        f = min(1.0, t / 0.85)
        pygame.draw.circle(gl, (int(90 + 90 * f), 40, 15), (x, y), int(150 * f))
        pygame.draw.circle(gl, (210, 90, 30), (x, y), 152, 4)
    elif m == 'volley' and t < 0.9:
        f = t / 0.9
        pygame.draw.circle(gl, (200, 80, 40), (x, y - 10), int(120 - 80 * f), 4)
    elif m == 'spiral' and t < 0.8:
        f = t / 0.8
        for k in range(3 if b.hp < b.maxhp * 0.4 else 2):
            a = b.b_ang + k * TAU / (3 if b.hp < b.maxhp * 0.4 else 2)
            pygame.draw.line(gl, (int(100 + 120 * f), 30, 50), (x, y - 10), (x + math.cos(a) * 260, y - 10 + math.sin(a) * 260), 4)
    elif m == 'laser' and t < 0.9:
        f = t / 0.9
        pygame.draw.line(gl, (40, int(110 + 110 * f), int(110 + 110 * f)), (x, y - 10),
                         (x + math.cos(b.b_ang) * 720, y - 10 + math.sin(b.b_ang) * 720), 3 + int(3 * f))
        a2 = b.b_ang + 0.5                                   # short second line: the direction the beam will sweep
        pygame.draw.line(gl, (25, 70, 70), (x, y - 10), (x + math.cos(a2) * 300, y - 10 + math.sin(a2) * 300), 2)
    elif m == 'chain' and t < 1.05:                          # B5: chain throw - links along the line, bright once it is locked
        lock = t >= 0.7
        col = (235, 235, 250) if lock else (120, 125, 150)
        ca, sa = math.cos(b.b_ang), math.sin(b.b_ang)
        pygame.draw.line(gl, (150, 60, 50) if lock else (70, 50, 60), (x, y), (x + ca * 470, y + sa * 470), 6 if lock else 3)
        for i in range(1, 17):
            pygame.draw.circle(gl, col, (x + ca * i * 28, y + sa * i * 28), 5, 2)
    elif m is None and b.b_rest > 0:
        pygame.draw.circle(gl, (40, 120, 70), (x, y), int(b.r + 14), 3)      # green ring: he recovers - go in
    for mk in b.b_marks:                                     # mortar: the fuse closes in as a shrinking ring
        k = max(0.0, min(1.0, mk[2] / 2.6))
        mx_, my_ = mk[0] - cx, mk[1] - cy
        if -200 < mx_ < vw + 200 and -200 < my_ < vh + 200:
            if len(mk) > 4:                                  # present bomb: calm marker - blast circle, fuse grows from the parcel
                f = 1.0 - max(0.0, min(1.0, mk[2] / max(0.1, mk[4])))
                pygame.draw.circle(gl, (130, 40, 30) if mk[2] > 0.6 else (255, 120, 60), (mx_, my_), 85, 3)
                pygame.draw.circle(gl, (200, 70, 40), (mx_, my_), max(9, int(85 * f)), 1)
                pygame.draw.rect(gl, (200, 50, 50), (mx_ - 7, my_ - 7, 14, 14))
                pygame.draw.line(gl, (240, 220, 120), (mx_, my_ - 7), (mx_, my_ + 6), 2)
            else:
                pygame.draw.circle(gl, (230, 90, 40), (mx_, my_), int(85 + 110 * k), 2)
    for q in getattr(b, 'b_guard', ()):                      # B5: shield elves - a link to the boss shows who protects him
        if not q.dead:
            pygame.draw.line(gl, (60, 110, 210), (x, y - 20), (q.x - cx, q.y - cy - 12), 2)
            pygame.draw.circle(gl, (110, 170, 255), (q.x - cx, q.y - cy - 6), int(q.r + 8), 2)
    if getattr(b, 'b_guard', None):
        pygame.draw.circle(gl, (70, 120, 220), (x, y - 6), int(b.r + 10), 3)
