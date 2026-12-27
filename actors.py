"""NEON FROST - actors: players (the two brothers) and NPCs (AI, elites, cyberpsychos, bosses)."""
import math
import random
import const as C
import data as D
import gfx

T = C.TILE
TAU = math.tau


def ang_diff(a, b):
    return (a - b + math.pi) % TAU - math.pi


def facing_of(ang):
    c, s = math.cos(ang), math.sin(ang)
    if abs(c) > abs(s):
        return 'right' if c > 0 else 'left'
    return 'down' if s > 0 else 'up'


class Actor:
    is_player = False

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.r = 13
        self.hp = self.maxhp = 50
        self.faction = 'civil'
        self.body = 'flesh'
        self.ang = math.pi / 2
        self.kvx = self.kvy = 0.0
        self.flash = 0.0
        self.anim = 0.0
        self.moving = False
        self.stun = self.freeze = self.burn = self.slow = self.sleep = 0.0
        self.chill = 0.0
        self.burn_src = None
        self.dead = False
        self.shield = 0.0
        self.flying = False
        self.name = ''
        self.cloak = 0.0
        self.swing = 0.0        # melee swing animation timer
        self.swing_key = 'fist'
        self.last_hit = -99.0
        self.boss = False
        self.psycho = False
        self.affixes = []
        self.target_mark = False
        self.windup = 0.0
        self.state = 'calm'
        self.weapon = None
        self.st = {'flee': False}
        self.hitstun = 0.0      # B: flinch after a hit

    def knock(self, kx, ky):
        self.kvx += kx
        self.kvy += ky

    def apply_knock(self, g, dt):
        if self.kvx or self.kvy:
            self.x, self.y, hx, hy = g.world.move(self.x, self.y, self.kvx * dt, self.kvy * dt, self.r * 0.8, self.flying)
            f = max(0.0, 1 - 9 * dt)
            self.kvx *= f
            self.kvy *= f
            if abs(self.kvx) + abs(self.kvy) < 8:
                self.kvx = self.kvy = 0.0

    def tick_status(self, g, dt):
        if self.flash > 0:
            self.flash -= dt
        if self.swing > 0:
            self.swing -= dt
        if self.burn > 0:
            self.burn -= dt
            if int((self.burn + dt) * 4) != int(self.burn * 4):
                g.hurt(self, 5, 'fire', self.burn_src, 0, 0, dot=True)
                g.puff(self.x, self.y - 20, (255, 150, 40), 2, glow=True, up=True)
        for k in ('stun', 'freeze', 'slow', 'sleep', 'chill'):
            v = getattr(self, k)
            if v > 0:
                setattr(self, k, v - dt)


# =====================================================================================================
class Player(Actor):
    is_player = True

    def __init__(self, g, idx, cfg):
        super().__init__(0, 0)
        self.idx = idx
        self.dev = cfg['dev']
        self.brother = cfg['brother']
        self.cls = cfg['cls']
        self.cdef = D.CLASSES[self.cls]
        self.name = D.BROTHERS[self.brother]['name']
        self.color = (80, 230, 255) if idx == 0 else (255, 90, 220)
        self.faction = 'player'
        self.maxhp = self.hp = float(self.cdef['hp'])
        self.guns = [self.new_gun(self.cdef['gun'])]
        if self.cls == 'medic':
            self.guns.insert(0, self.new_gun('pistol'))
        self.gi = 0
        self.melee = self.cdef['melee']
        self.items = {}
        for it in self.cdef['items']:
            self.items[it] = self.items.get(it, 0) + 1
        self.item_sel = next(iter(self.items), None)
        self.mods = []
        self.acd = 0.0              # ability cooldown remaining
        self.fire_cd = self.melee_cd = 0.0
        self.dodge_t = self.dodge_cd = 0.0
        self.dvx = self.dvy = 0.0
        self.vx = self.vy = 0.0
        self.invuln = 0.0
        self.downed = False
        self.revive = 0.0
        self.hurt_t = 0.0
        self.spin = 0.0
        self.buff_wine = self.buff_stim = 0.0
        self.charge_t = 0.0
        self.ambush = False
        self.second_used = False
        self.sx = self.sy = 0.0     # last screen position (for mouse aiming)
        self.prompt = None          # (text, x, y) interaction hint
        self.hold_t = 0.0
        self.hold_target = None
        self.hold_need = 1.0
        self.empty_t = 0.0
        self.step_t = 0.0
        self.drone_cd = 0.0
        self.kills = 0
        self.max_shield = 0.0
        self.reload_t = self.reload_max = 0.0      # B: magazine reload
        self.reload_gun = None
        self.shot_t = 9.0
        self.dash_win = 0.0         # B: window for the dash-strike after a dodge roll
        self.lunge = False
        self.last_crit = False
        self.saw_heat = self.saw_lock = 0.0        # B3: chainsaw overheats (0..1) / seconds it is locked
        self.melee_buf = 0.0        # a melee press shortly before the cooldown ends is not lost
        self.killheal_t = -99.0     # total_time of the last heal-on-kill (Blutfilter / Zuckerstange)
        self.ab_hint = False        # first-use hint of the class ability shown

    @staticmethod
    def new_gun(key):
        return {'key': key, 'ammo': D.WEAPONS[key]['ammo']}

    def has(self, mod):
        return mod in self.mods

    def add_mod(self, g, mod):
        self.mods.append(mod)
        bal = D.BAL
        if mod == 'hp':
            self.maxhp += bal['hp_mod']
            self.hp = min(self.maxhp, self.hp + bal['hp_mod'])
        if mod == 'shield':
            self.max_shield = bal['shield_pool']
            self.shield = max(self.shield, bal['shield_pool'])

    def add_item(self, key, n=1):
        self.items[key] = self.items.get(key, 0) + n
        if self.item_sel is None or self.items.get(self.item_sel, 0) <= 0:
            self.item_sel = key

    def use_up(self, key):
        self.items[key] -= 1
        if self.items[key] <= 0:
            del self.items[key]
            self.item_sel = next(iter(self.items), None)

    @property
    def gun(self):
        return self.guns[self.gi] if self.guns else None

    def dmg_mult(self, g, melee=False):
        m = 1.0
        if self.buff_wine > 0:
            m *= 1.4
        if self.has('berserk') and self.hp < self.maxhp * 0.35:
            m *= 1.5
        if self.has('brother'):
            o = g.other(self)
            if o and not o.downed and math.hypot(o.x - self.x, o.y - self.y) < 260:
                m *= 1.2
        if melee and self.has('melee'):
            m *= 1.4
        self.last_crit = False
        if self.has('crit') and random.random() < 0.2:
            m *= 2.0
            self.last_crit = True
        m = min(m, D.BAL['dmg_cap'])        # B3: stacked bonuses have a ceiling (the ambush bonus comes on top)
        if self.ambush:
            m *= 3.0
        return m

    def speed(self, g):
        s = self.cdef['speed']
        if self.has('speed'):
            s *= 1.12
        if self.has('berserk') and self.hp < self.maxhp * 0.35:
            s *= 1.2
        if self.buff_stim > 0:
            s *= 1.25
        if self.slow > 0 or self.chill > 0:
            s *= 0.6
        if self.spin > 0.3:
            s *= 0.6
        if self.cloak > 0:
            s *= 1.3
        return s * g.weather.move_mult

    # ------------------------------------------------------------------ update
    def update(self, g, inp, dt):
        self.tick_status(g, dt)
        self.prompt = None
        for k in ('fire_cd', 'melee_cd', 'dodge_cd', 'invuln', 'hurt_t', 'buff_wine', 'buff_stim', 'empty_t', 'cloak', 'dash_win'):
            v = getattr(self, k)
            if v > 0:
                setattr(self, k, v - dt)
        if self.cloak <= 0:
            self.ambush = False
        cdr = 1.0
        if self.has('cool'):
            cdr *= 1.43
        if self.buff_stim > 0:
            cdr *= 2.0
        if self.acd > 0:
            self.acd -= dt * cdr
        if self.downed:
            self.moving = False
            return
        # regen / shield recharge out of combat
        # B3: sustain is slow and capped - regeneration never fills the bar, the shield needs a real break
        bal = D.BAL
        quiet = g.time - self.last_hit
        if quiet > bal['regen_delay']:
            if self.has('regen') and self.hp < self.maxhp * bal['regen_cap']:
                self.hp = min(self.maxhp * bal['regen_cap'], self.hp + bal['regen_rate'] * dt)
            if self.cls == 'medic' and self.hp < self.maxhp * bal['medic_cap']:
                self.hp = min(self.maxhp * bal['medic_cap'], self.hp + bal['medic_rate'] * dt)
        if quiet > bal['shield_delay'] and self.max_shield and self.shield < self.max_shield:
            self.shield = min(self.max_shield, self.shield + bal['shield_rate'] * dt)
        # ---- aim
        if inp.mouse is not None:
            dx, dy = inp.mouse[0] - self.sx, inp.mouse[1] - (self.sy - 22)
            if dx * dx + dy * dy > 16:
                self.ang = math.atan2(dy, dx)
        elif inp.has_aim:
            self.ang = math.atan2(inp.ay, inp.ax)
            self.ang = g.aim_assist(self, self.ang, 0.22)
        elif inp.mx or inp.my:
            self.ang = g.aim_assist(self, math.atan2(inp.my, inp.mx), 0.6)
        else:
            self.ang = g.aim_assist(self, self.ang, 0.35)
        if self.buff_wine > 0:
            self.ang += math.sin(g.time * 5 + self.idx) * 0.05
        # ---- movement
        frozen = self.freeze > 0 or self.stun > 0
        sp = self.speed(g)
        mx, my = (0.0, 0.0) if frozen else (inp.mx, inp.my)
        if self.charge_t > 0:
            self.charge_t -= dt
            g.charge_step(self, dt)
        elif self.dodge_t > 0:
            self.dodge_t -= dt
            self.x, self.y, _, _ = g.world.move(self.x, self.y, self.dvx * dt, self.dvy * dt, self.r * 0.8)
        else:
            on_ice = g.world.tile(int(self.x // T), int(self.y // T)) == C.T_ICE
            k = 3.0 if on_ice else 18.0
            f = min(1.0, k * dt)
            self.vx += (mx * sp - self.vx) * f
            self.vy += (my * sp - self.vy) * f
            self.x, self.y, hx, hy = g.world.move(self.x, self.y, self.vx * dt, self.vy * dt, self.r * 0.8)
            if hx:
                self.vx = 0
            if hy:
                self.vy = 0
            if inp.dodge_p and self.dodge_cd <= 0 and not frozen:
                dx, dy = (mx, my) if (mx or my) else (math.cos(self.ang), math.sin(self.ang))
                ln = math.hypot(dx, dy) or 1
                self.dvx, self.dvy = dx / ln * 560, dy / ln * 560
                self.dodge_t = 0.26
                self.dash_win = 0.5
                self.invuln = max(self.invuln, 0.3)
                cd = 0.9
                if self.cls == 'runner':
                    cd *= 0.6
                if self.has('dodge'):
                    cd *= 0.65
                self.dodge_cd = cd
                g.sfx('ability_dash', self.x, self.y, 0.35)
                g.puff(self.x, self.y, (220, 230, 255), 6)
        self.apply_knock(g, dt)
        self.moving = abs(self.vx) + abs(self.vy) > 30 or self.dodge_t > 0
        if self.moving:
            self.anim += dt * (10 if self.dodge_t <= 0 else 20)
            self.step_t -= dt
            if self.step_t <= 0:
                self.step_t = 0.3
                if g.world.outdoor_px(self.x, self.y):
                    g.sfx('step_snow', self.x, self.y, 0.22)
                    if random.random() < 0.5:
                        g.world.stamp(gfx.decal('snow_footprint'), self.x, self.y + 2, 120)
                if self.cls != 'ghost' and self.cloak <= 0:
                    g.noise(self.x, self.y, 70, self, quiet=True)
        else:
            self.anim = 0
        g.open_doors_near(self)
        if frozen:
            return
        # ---- weapons
        if inp.switch_p and len(self.guns) > 1:
            self.gi = (self.gi + 1) % len(self.guns)
            self.spin = 0
            g.sfx('ui_move', self.x, self.y, 0.5)
        gun = self.gun
        if gun and self.charge_t <= 0:
            w = D.WEAPONS[gun['key']]
            msz = w.get('mag') or 0
            if msz:                                 # B: magazine + automatic reload
                if 'mag' not in gun:
                    gun['mag'] = msz if gun['ammo'] is None else max(0, min(msz, gun['ammo']))
                if self.reload_gun is not gun:
                    self.reload_t = 0.0
                    self.reload_gun = gun
                if gun['ammo'] is not None and gun['mag'] > gun['ammo']:
                    gun['mag'] = max(0, gun['ammo'])
                self.shot_t += dt
                left = None if gun['ammo'] is None else gun['ammo'] - gun['mag']
                if self.reload_t > 0:
                    self.reload_t -= dt
                    if self.reload_t <= 0:
                        self.reload_t = 0.0
                        gun['mag'] = msz if gun['ammo'] is None else max(0, min(msz, gun['ammo']))
                        g.sfx('reload_done', self.x, self.y, 0.5)
                elif gun['mag'] < msz and (left is None or left > 0) and (gun['mag'] <= 0 or self.shot_t > 2.2):
                    self.reload_max = self.reload_t = w.get('reload', 1.2) * (0.6 if gun['mag'] > 0 else 1.0)
                    g.sfx('reload', self.x, self.y, 0.5)
            else:
                self.reload_t = 0.0
            if inp.fire:
                if self.reload_t > 0:
                    pass
                elif w['special'] == 'spinup' and self.spin < 0.55:
                    self.spin += dt
                elif w['special'] == 'rail' and self.spin < D.BAL['rail_charge'] and (gun['ammo'] is None or gun['ammo'] > 0):
                    if self.fire_cd <= 0:               # B2: Polarstern charges before every shot (bar above the brother)
                        if self.spin <= 0:
                            g.sfx('reload', self.x, self.y, 0.35)
                        self.spin += dt
                elif self.fire_cd <= 0:
                    if gun['ammo'] is not None and gun['ammo'] <= 0:
                        if self.empty_t <= 0:
                            self.empty_t = 0.4
                            g.sfx('empty_click', self.x, self.y, 0.6)
                            for i, o in enumerate(self.guns):
                                if o['ammo'] is None or o['ammo'] > 0:
                                    self.gi = i
                                    break
                    else:
                        g.fire_weapon(self, gun['key'], self.ang, self.dmg_mult(g))
                        if not (self.has('ammo') and random.random() < 0.2):
                            if gun['ammo'] is not None:
                                gun['ammo'] -= 1
                            if 'mag' in gun:
                                gun['mag'] -= 1
                        self.shot_t = 0.0
                        self.fire_cd = 1.0 / w['rate']
                        if w['special'] == 'rail':
                            self.spin = 0.0
                        self.break_cloak()
            else:
                self.spin = max(0.0, self.spin - dt * 2)
        mkey = self.melee
        mw = D.WEAPONS[mkey]
        saw = mw['special'] == 'saw'
        bal = D.BAL
        if self.saw_lock > 0:                       # B2: the chainsaw cools down - meanwhile a press is a shove with the housing
            self.saw_lock -= dt
            if self.saw_lock <= 0:
                self.saw_heat = 0.0
                if saw:
                    g.float_text(self.x, self.y - 66, 'Säge bereit', (140, 255, 230), 12)
            elif saw:
                mkey = 'fist'
                mw = D.WEAPONS[mkey]
        if getattr(inp, 'melee_p', False):          # B7: a press is remembered for a moment, so it always becomes a blow
            self.melee_buf = max(0.3, self.melee_cd + 0.05)      # also a tap in the middle of the cooldown
        elif self.melee_buf > 0:
            self.melee_buf -= dt
        if (inp.melee or self.melee_buf > 0) and self.melee_cd <= 0 and self.charge_t <= 0:
            self.melee_buf = 0.0
            self.melee_cd = 1.0 / mw['rate']
            if saw and mkey == self.melee:
                self.saw_heat += self.melee_cd / max(0.5, bal['saw_heat_s'])
                if self.saw_heat >= 1.0:
                    self.saw_heat = 1.0
                    self.saw_lock = bal['saw_lock_s']
                    g.float_text(self.x, self.y - 66, 'ÜBERHITZT!', (255, 120, 60), 16)
                    g.sfx('deny', self.x, self.y, 0.6)
                    g.puff(self.x, self.y - 24, (200, 200, 200), 8, up=True)
            mm = self.dmg_mult(g, True)
            if self.ambush:
                g.float_text(self.x, self.y - 66, 'MEUCHELN!', (190, 150, 255), 16)
            if self.dash_win > 0:                   # B: dash-strike - melee during / right after the roll is a lunging blow
                self.dash_win = 0.0
                self.lunge = True
                mm *= 1.8
                self.dodge_t = 0.0
                self.knock(math.cos(self.ang) * 520, math.sin(self.ang) * 520)
                self.invuln = max(self.invuln, 0.2)
                g.float_text(self.x, self.y - 66, 'SPRUNGHIEB!', (255, 220, 120), 15)
                g.ring(self.x + math.cos(self.ang) * 30, self.y + math.sin(self.ang) * 30, 46, (255, 220, 140))
                g.sfx('ability_dash', self.x, self.y, 0.5)
            try:
                g.melee_attack(self, mkey, self.ang, mm)
            finally:
                self.lunge = False
            self.break_cloak()
        elif saw and self.saw_lock <= 0 and self.saw_heat > 0 and not inp.melee:
            self.saw_heat = max(0.0, self.saw_heat - dt * bal['saw_cool'])
        # ---- ability
        if inp.ability_p:
            if self.acd <= 0:
                g.use_ability(self)
            else:
                g.sfx('deny', self.x, self.y, 0.4)
        # ---- items
        if inp.item_next_p and self.items:
            keys = list(self.items)
            i = keys.index(self.item_sel) if self.item_sel in keys else -1
            self.item_sel = keys[(i + 1) % len(keys)]
            g.sfx('ui_move', self.x, self.y, 0.5)
        if inp.item_p:
            if self.item_sel and self.items.get(self.item_sel, 0) > 0:
                g.use_item(self, self.item_sel)
            else:
                g.sfx('deny', self.x, self.y, 0.4)
        # ---- interaction
        g.interact(self, inp, dt)
        # ---- buddy drone mod
        if self.has('drone'):
            self.drone_cd -= dt
            if self.drone_cd <= 0:
                t = g.nearest_enemy(self, 330)
                if t:
                    self.drone_cd = 0.55
                    a = math.atan2(t.y - self.y, t.x - self.x)
                    g.spawn_bullet(self, self.x + math.cos(g.time * 2) * 22, self.y - 34, a, 900, 7, 'energy', 'player', color=(150, 255, 255))
                    g.sfx('turret_shot', self.x, self.y, 0.25)
                else:
                    self.drone_cd = 0.25

    def break_cloak(self):
        if self.cloak > 0:
            self.cloak = 0
        self.ambush = False


# =====================================================================================================
COMBAT_KINDS = ('thug', 'gunner', 'cop', 'swat', 'maxtac', 'terminator', 'guard', 'heavy', 'ninja', 'drone', 'elfbot')


class NPC(Actor):
    def __init__(self, g, spec):
        kind = spec['kind']
        st = D.NPCS.get(kind) or D.NPCS['civilian']
        super().__init__(spec['x'] * T, spec['y'] * T)
        self.kind = kind
        self.st = st
        self.name = st['name']
        self.r = st['radius']
        scale = 1 + 0.08 * (g.floor - 1)
        boss_ = kind in ('krampus', 'nikolaus')
        bal_ = D.BAL
        pl_ = getattr(g, 'players', None) or []
        mods_ = min(bal_['mod_max'], sum(len(p.mods) for p in pl_) / max(1, len(pl_)))
        if not boss_:                   # B: tougher regular enemies that keep up with the brothers' cyber-mods
            scale = (D.CALM['hp_base'] + D.CALM['hp_floor'] * (g.floor - 1)) * (1 + bal_['mod_hp'] * mods_)
        else:                           # B5: a boss stays a climax for a duo full of implants
            scale *= 1 + bal_['boss_mod_hp'] * mods_
        if g.n_players == 1:
            scale *= 0.85
        self.maxhp = self.hp = st['hp'] * (scale if kind in COMBAT_KINDS or kind in ('krampus', 'nikolaus') else 1)
        self.dmg = st['dmg'] * ((1 + 0.05 * (g.floor - 1)) if boss_ else (D.CALM['dmg_base'] + D.CALM['dmg_floor'] * (g.floor - 1)))
        if not boss_:
            self.dmg *= 1 + bal_['mod_dmg'] * mods_
        else:                           # B5: boss hits (all hard-coded in boss_update) scale with the implants of the brothers
            self.b_dmg = bal_['boss_dmg'] * (1 + bal_['boss_mod_dmg'] * mods_)
        self.spd = st['speed']
        if not boss_ and st['weapon']:      # calm pass: enemies walk slower (ranged -15 %, melee rushers -10 %)
            self.spd *= 0.9 if D.WEAPONS[st['weapon']]['melee'] else 0.85
        self.body = st['body']
        self.faction = st['faction']
        self.weapon = st['weapon']
        self.sight = st['sight']
        self.flying = st['flying']
        self.tag = spec.get('tag')
        self.drops = spec.get('drops')
        self.behavior = spec.get('behavior', 'idle')
        self.patrol = [(px * T, py * T) for px, py in (spec.get('patrol') or [])]
        self.pi = 0
        self.home = (self.x, self.y)
        self.room = spec.get('room')
        self.state = 'calm'          # calm / combat / search / flee
        self.target = None
        self.goal = None
        self.path = None
        self.path_t = 0.0
        self.think_t = random.random() * 0.3
        self.atk_cd = 0.6 + random.random()
        self.windup = 0.0
        self.burst = 0
        self.alerted = False
        self.provoked = False
        self.aggro = False
        self.alert_mark = 0.0
        self.bark = None             # (text, time left)
        self.bark_cd = random.random() * 8
        self.wander_t = random.random() * 3
        self.strafe = random.choice((-1, 1))
        self.affixes = []
        self.psycho = False
        self.psycho_ability = ''      # mantis / sandevistan / schockwelle / hackkonter
        self.psycho_cd = 3.0
        self.psycho_tell = 0.0        # telegraphed special: standing still, interruptible (W-10)
        self.psycho_pending = ''
        self.psycho_dodge_t = 0.0
        self.psycho_berserk = False
        self.psycho_kills = 0         # residents killed while rampaging
        self.psycho_rampage = False   # escaped / openly hunting residents
        self.psycho_player_t = -99.0  # last time a brother really hurt him (1v1 focus)
        self.variant = random.randrange(6)
        self.boss = kind in ('krampus', 'nikolaus')
        self.leap_cd = 2.0
        self.shield_max = 0.0
        self.shield_t = 0.0
        self.search_t = 0.0
        self.flee_t = 0.0
        self.ally_t = 0.0
        self.follow = None
        self.hat = (kind in ('civilian', 'hobo', 'merchant') and random.random() < 0.3)
        self.target_mark = False     # mission target
        # boss state
        self.b_t = 2.5
        self.b_mode = None
        self.b_timer = 0.0
        self.b_ang = 0.0
        self.b_summons = 0
        self.b_marks = []
        self.b_rest = 0.0            # calm pass: recovery window after every boss attack (stands still, no contact damage)
        self.b_n = 0
        self.windup_max = 0.0        # calm pass: length of the running tell (for the aim line / swing arc in combat_fx)
        self.aim_lock = None
        self.stepped = False
        self.tok_kind = None         # attack token: 'r' while this npc is one of the few shooting at a brother
        self.tok_until = -9.0
        self.press = False           # melee token: one of the (at most 2) enemies pressing a brother
        self.press_seen = 0.0
        self.react_t = 0.0           # first-sight reaction: stands and stares before the first attack
        self.ally_life = 0.0         # B4: > 0 = hacked robot that burns out when this runs down
        self.ally_fight = 0.0        # B4: Rudi's stamina (seconds of fighting left) / rest timer
        self.ally_rest = 0.0
        self.stun_free = -9.0        # B5: boss - time until which he shrugs off stuns
        self.b_punish = False        # B5: a brother tried to dash through him - answer with a telegraphed stomp
        self.b_guard = []            # B5: Nikolaus phase 3 - shield elves; while one lives he takes little damage
        self.b_p3 = False
        self.b_chain = None          # B5: Krampus chain - locked end point
        if self.boss:
            self.aggro = False
            self.sight = st['sight']

    # ------------------------------------------------------------------ helpers
    def add_affix(self, a):
        if a in self.affixes or a == 'schnell':    # W-10: kein Tempo-Affix mehr, auch nicht aus alten Aufrufen
            return
        self.affixes.append(a)
        if a == 'panzer':
            self.maxhp *= 1.8
            self.hp = self.maxhp
            self.body = 'armor'
        elif a == 'schild':
            self.shield_max = self.shield = 40.0

    def make_psycho(self, g):
        self.psycho = True
        self.faction = 'psycho'
        self.name = 'CYBERPSYCHO'
        # A bit stronger in a duel, still calm: more body/armour and announced specials, no speed affix (W-10).
        self.maxhp = self.hp = (355 + 82 * g.floor) * (0.78 if g.n_players == 1 else 1)
        self.spd *= 1.05      # W-10: Gefahr über Leben/Schaden, nicht Tempo
        self.dmg *= 1.45
        self.sight = 620
        self.behavior = 'wander'
        self.aggro = True
        w = D.WEAPONS.get(self.weapon) if self.weapon else None
        if self.kind == 'heavy' or self.weapon == 'shotgun':
            self.psycho_ability = 'schockwelle'
            self.body = 'armor'
        elif w and w['melee']:
            self.psycho_ability = 'mantis'
        elif self.kind in ('guard', 'gunner') and random.random() < 0.45:
            self.psycho_ability = 'hackkonter'
        else:
            self.psycho_ability = 'sandevistan'
        self.psycho_cd = random.uniform(2.5, 4.5)
        pool = ['vampir', 'feuer', 'schild', 'frost']
        if self.psycho_ability != 'mantis':
            pool.append('sprung')
        for a in random.sample(pool, 2):
            self.add_affix(a)

    def say(self, group, chance=1.0, force=False):
        if (self.bark is None or force) and random.random() < chance:
            lines = D.BARKS.get(group)
            if lines:
                self.bark = [random.choice(lines), 2.6]

    def hostile_to_players(self, g):
        if self.faction == 'ally':
            return False
        f = self.faction
        gang = getattr(self, 'gang', None)      # E: named gangs warn first; a toll or a job makes them friends for the floor
        if gang is not None and not self.psycho:
            try:
                return g.events.gangs.hostile(self)
            except Exception:
                pass
        if f == 'law' and not self.psycho:      # police forget: hostile only while wanted, fortress guards defend their rooms
            fort=getattr(self,'ev_fortress',None)
            if fort is not None:
                import const as _C
                if any(not q.downed and r['rect'][0]*_C.TILE<=q.x<(r['rect'][0]+r['rect'][2])*_C.TILE and r['rect'][1]*_C.TILE<=q.y<(r['rect'][1]+r['rect'][3])*_C.TILE for q in g.players for r in fort['rooms']):
                    return True
            if g.wanted > 0:
                return True
            self.provoked = self.alerted = False
            return False
        if self.psycho or self.provoked or f == 'psycho':
            return True
        if f == 'gang':
            return True
        if f == 'corp':
            if self.st['flee']:
                return False
            return self.alerted or self.kind in ('ninja', 'elfbot') or self.boss or g.floor >= 9 or g.alarm > 0
        if f == 'law':
            return g.wanted > 0 or self.alerted
        return False

    def alert(self, g, pos=None, spread=True):
        if self.dead or self.faction in ('civil', 'ally') or self.st['flee']:
            return
        first = not self.alerted
        self.alerted = True
        if pos and self.state != 'combat':
            self.state = 'search'
            self.goal = pos
            self.search_t = 6.0
            self.path = None
        if first and spread:
            self.alert_mark = 0.9
            for o in g.npcs:
                if o is not self and not o.dead and o.faction == self.faction and not o.alerted \
                        and abs(o.x - self.x) < 380 and abs(o.y - self.y) < 380:
                    o.alert(g, pos, spread=False)

    def on_hit(self, g, src):
        self.sleep = 0
        if src is None or src is self:
            return
        if self.psycho and getattr(src, 'is_player', False):
            self.psycho_player_t = g.time
            if self.psycho_tell > 0:      # counterplay: a solid hit breaks the announced special
                self.psycho_tell = 0.0
                self.psycho_pending = ''
                self.psycho_cd = max(self.psycho_cd, 3.5)
                g.float_text(self.x, self.y - 62, 'FÄHIGKEIT GEBROCHEN', (170, 240, 255), 12)
        if getattr(src, 'is_player', False):
            if self.faction == 'ally':
                return
            if self.st['flee'] or self.faction == 'civil':
                g.crime(self)
                self.state = 'flee'
                self.flee_t = 6.0
                self.goal = None
                self.say('civil_flee', 1.0, True)
                return
            if self.faction == 'law':
                self.crime_hostile = self.hostile_to_players(g)
                if not self.crime_hostile:
                    g.crime(self)
            self.provoked = True
            self.alert(g, (src.x, src.y))
        if isinstance(src, Actor) and not self.st['flee'] and self.target is None and not src.dead:
            if self.state != 'combat':
                self.react_t = max(self.react_t, 0.35)
                self.atk_cd = max(self.atk_cd, 0.5)
            self.target = src
            self.state = 'combat'

    # ------------------------------------------------------------------ AI
    def update(self, g, dt):
        self.tick_status(g, dt)
        if self.bark:
            self.bark[1] -= dt
            if self.bark[1] <= 0:
                self.bark = None
        if self.alert_mark > 0:
            self.alert_mark -= dt
        if self.shield_max and self.shield < self.shield_max and g.time - self.last_hit > 3:
            self.shield = min(self.shield_max, self.shield + 20 * dt)
        self.apply_knock(g, dt)
        bal = D.BAL
        if self.boss:                   # B5: a boss cannot be frozen or put to sleep; a stun is short and then he is immune for a while
            self.freeze = self.sleep = 0.0
            if self.stun > 0:
                if g.time >= self.stun_free:
                    self.stun = min(self.stun, bal['boss_stun_max'])
                    self.stun_end = g.time + self.stun
                    self.stun_free = self.stun_end + bal['boss_stun_cd']
                    g.float_text(self.x, self.y - 84, 'KURZ BETÄUBT', (200, 150, 255), 13)
                else:
                    left = getattr(self, 'stun_end', -9.0) - g.time
                    if left <= 0 and self.stun > 0.25 and g.time - getattr(self, 'immune_msg', -9.0) > 2.5:
                        self.immune_msg = g.time
                        g.float_text(self.x, self.y - 84, 'IMMUN', (170, 170, 185), 13)
                    self.stun = max(0.0, min(self.stun, left))
        elif self.faction == 'ally':    # B4: allies help for a while, they do not carry the fight
            if self.ally_life > 0:
                self.ally_life -= dt
                if self.ally_life <= 0:         # hacked robot: the override burns out
                    self.dead = True
                    g.puff(self.x, self.y - 16, (220, 90, 255), 12, glow=True, speed=150)
                    g.float_text(self.x, self.y - 50, 'DURCHGEBRANNT', (220, 90, 255), 12)
                    g.sfx('robot_death', self.x, self.y, 0.5)
                    return
            if self.kind == 'reindeer':
                if self.ally_rest > 0:
                    self.ally_rest -= dt
                    if self.ally_rest <= 0:
                        self.weapon = 'bat'
                        self.ally_fight = bal['rudi_fight']
                        self.say('rudi', 1, True)
                elif self.weapon:
                    if self.ally_fight <= 0:        # just befriended
                        self.ally_fight = bal['rudi_fight']
                        self.dmg = min(self.dmg, 1.6)
                    if self.state == 'combat':
                        self.ally_fight -= dt
                        if self.ally_fight <= 0:
                            self.ally_fight = 0.0
                            self.ally_rest = bal['rudi_rest']
                            self.weapon = None
                            self.target = None
                            self.state = 'calm'
                            self.windup = 0.0
                            self.bark = ['*schnauft* (Pause)', 3.0]
                            g.float_text(self.x, self.y - 56, 'Rudi braucht eine Pause', (255, 170, 150), 13)
        if self.freeze > 0 or self.stun > 0 or self.sleep > 0:
            self.moving = False
            self.windup = 0
            return
        if self.hitstun > 0:            # B: flinch - no movement, no attack progress for a moment
            self.hitstun -= dt
            self.moving = False
            return
        if self.boss:
            self.boss_update(g, dt)
            return
        self.think_t -= dt
        if self.think_t <= 0:
            self.think_t = 0.22 + random.random() * 0.1
            self.think(g)
        self.atk_cd -= dt
        self.leap_cd -= dt
        if self.psycho:
            self.psycho_cd -= dt
            self.psycho_dodge_t = max(0.0, self.psycho_dodge_t - dt)
            if not self.psycho_berserk and self.hp <= self.maxhp * 0.35:
                self.psycho_berserk = True
                self.shield = max(self.shield, 35.0)
                self.shield_max = max(self.shield_max, 35.0)
                self.dmg *= 1.15
                self.atk_cd = max(self.atk_cd, 0.8)   # announced phase change, then harder hits - never faster
                g.float_text(self.x, self.y - 68, 'BERSERKER-PHASE', (255, 70, 70), 14)
                g.ring(self.x, self.y, 95, (255, 70, 70))
                g.sfx('alarm', self.x, self.y, 0.45)
            if self.psycho_tell > 0:
                self.psycho_tell -= dt
                self.moving = False
                if self.psycho_tell <= 0 and self.psycho_pending:
                    self.psycho_special(g)
                return
        if self.react_t > 0:
            self.react_t -= dt
        mvx = mvy = 0.0
        sp = self.spd * g.weather.move_mult * (0.55 if (self.slow > 0 or self.chill > 0) else 1)
        st = self.state
        if self.windup > 0 and (st != 'combat' or self.target is None):
            self.windup = 0.0           # target lost in the middle of a tell: drop it instead of freezing it
            self.burst = 0
            self.aim_lock = None
        if st == 'combat' and self.target is not None:
            t = self.target
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy) or 1
            see = g.world.los(self.x, self.y, t.x, t.y)
            w = D.WEAPONS.get(self.weapon) if self.weapon else None
            if see:
                self.ang = math.atan2(dy, dx)
                self.goal = (t.x, t.y)
            if see and d < 420:
                self.press_seen = g.time
            if self.psycho and self.windup <= 0 and self.react_t <= 0 and self.psycho_try_special(g, t, d, see):
                self.moving = False
                return
            if self.windup > 0:
                # the tell: stands still; the aim is locked for the last moment so a side step or a roll gets out of it
                self.windup -= dt
                mel = bool(w and w['melee'])
                if self.aim_lock is None and (mel or self.windup <= 0.2):
                    self.aim_lock = self.ang
                if self.aim_lock is not None:
                    self.ang = self.aim_lock
                if mel and not self.stepped and self.windup <= 0.13:      # step into the blow
                    self.stepped = True
                    self.knock(math.cos(self.ang) * 260, math.sin(self.ang) * 260)
                if self.windup <= 0:
                    self.do_attack(g, w, d)
            elif self.react_t > 0:
                pass                    # '!' - noticed the brothers, has not decided yet
            elif w is None:
                if d > 70:
                    mvx, mvy = self.steer(g, t.x, t.y, see and d < 260, dt)
            elif w['melee']:
                reach = w['reach'] + self.r
                if t.is_player and not self.press:
                    # no melee token: hold a spot at medium distance and circle slowly until one of the two pressers falls
                    if not see or d > 235:
                        mvx, mvy = self.steer(g, t.x, t.y, see and d < 300, dt)
                        sp *= 0.8
                    elif d < 150:
                        mvx, mvy = -dx / d, -dy / d
                        sp *= 0.55
                    else:
                        mvx, mvy = -dy / d * self.strafe, dx / d * self.strafe
                        sp *= 0.3
                elif d > reach * 0.8 or not see:
                    mvx, mvy = self.steer(g, t.x, t.y, see and d < 220, dt)
                    if 'sprung' in self.affixes and see and 130 < d < 300 and self.leap_cd <= 0:
                        self.leap_cd = 4.5
                        self.knock(dx / d * 700, dy / d * 700)
                        self.atk_cd = max(self.atk_cd, 0.3)
                        g.sfx('ability_dash', self.x, self.y, 0.5)
                elif self.atk_cd <= 0:
                    self.windup = self.windup_max = 0.36 if (self.kind == 'ninja' or self.psycho) else 0.42
                    self.swing_key = self.weapon
                    self.aim_lock = self.ang
                    self.stepped = False
            else:
                pref = 250 if self.kind != 'heavy' else 170
                if not see or d > pref * 1.35:
                    mvx, mvy = self.steer(g, t.x, t.y, False, dt)
                else:
                    # strafe / keep distance
                    # hold the distance; whoever has an attack token stands and aims, the others drift slowly to one side
                    px, py = -dy / d * self.strafe, dx / d * self.strafe
                    back = -0.6 if d < pref * 0.55 else (0.5 if d > pref else 0)
                    k = 0.0 if self.tok_until > g.time else 0.3
                    mvx, mvy = px * k + dx / d * back, py * k + dy / d * back
                    if 'sprung' in self.affixes and self.leap_cd <= 0 and d < 170:      # ranged elites leap aside
                        self.leap_cd = 4.5
                        self.knock((-dx / d * 0.5 + px * 0.85) * 600, (-dy / d * 0.5 + py * 0.85) * 600)
                        g.sfx('ability_dash', self.x, self.y, 0.5)
                    if self.atk_cd <= 0:
                        if self.token_free(g, 'r'):
                            self.windup = self.windup_max = 0.5
                            self.burst = 3 if self.weapon == 'smg' else 1
                            self.aim_lock = None
                            self.tok_kind = 'r'
                            self.tok_until = g.time + 0.5 + 0.16 * (self.burst - 1) + 1.0
                        else:
                            self.atk_cd = 0.25 + random.random() * 0.25      # no token: wait for a free slot
        elif st == 'search':
            self.search_t -= dt
            if self.goal is None or self.search_t <= 0:
                self.state = 'calm'
                self.path = None
            else:
                gx, gy = self.goal
                if abs(gx - self.x) + abs(gy - self.y) < 30:
                    self.goal = None
                else:
                    mvx, mvy = self.steer(g, gx, gy, False, dt)
        elif st == 'flee':
            self.flee_t -= dt
            if self.flee_t <= 0:
                self.state = 'calm'
                self.goal = None
            else:
                if self.goal is None or abs(self.goal[0] - self.x) + abs(self.goal[1] - self.y) < 30:
                    self.goal = self.random_spot(g, 300)
                    self.path = None
                if self.goal:
                    mvx, mvy = self.steer(g, self.goal[0], self.goal[1], False, dt)
                    sp *= 1.5
        else:
            mvx, mvy, sp = self.calm_move(g, dt, sp)
        ln = math.hypot(mvx, mvy)
        if ln > 0.05:
            if ln > 1:
                mvx, mvy = mvx / ln, mvy / ln
            ox, oy = self.x, self.y
            self.x, self.y, hx, hy = g.world.move(self.x, self.y, mvx * sp * dt, mvy * sp * dt, self.r * 0.75, self.flying)
            self.moving = abs(self.x - ox) + abs(self.y - oy) > 0.2
            if (hx or hy) and not self.moving:
                self.path = None
                self.path_t = 0
                if self.state == 'combat':
                    self.strafe *= -1       # blocked: circle the other way (the only reason to change direction)
            if self.state != 'combat' or self.target is None:
                self.ang = math.atan2(mvy, mvx)
            self.anim += dt * 9
            g.open_doors_near(self)
        else:
            self.moving = False
            self.anim = 0

    def psycho_special(self, g):
        kind = self.psycho_pending
        self.psycho_pending = ''
        t = self.target
        self.psycho_cd = {'mantis': 6.0, 'sandevistan': 7.0, 'schockwelle': 8.0, 'hackkonter': 9.0}.get(kind, 7.0)
        if kind == 'mantis' and t is not None and not t.dead:
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy) or 1
            self.knock(dx / d * 720, dy / d * 720)   # one announced lunge, then a clear pause
            self.atk_cd = max(self.atk_cd, 0.55)
            g.sfx('ability_dash', self.x, self.y, 0.6)
            g.puff(self.x, self.y - 18, (255, 80, 120), 10, glow=True, speed=170)
        elif kind == 'sandevistan':
            side = self.strafe
            if t is not None:
                dx, dy = t.x - self.x, t.y - self.y
                d = math.hypot(dx, dy) or 1
                self.knock(-dy / d * side * 560, dx / d * side * 560)
            self.psycho_dodge_t = 0.85
            self.strafe *= -1
            g.float_text(self.x, self.y - 62, 'SANDEVISTAN', (120, 240, 255), 12)
            g.puff(self.x, self.y - 18, (120, 240, 255), 12, glow=True, speed=190)
            g.sfx('ability_dash', self.x, self.y, 0.5)
        elif kind == 'schockwelle':
            g.ring(self.x, self.y, 145, (255, 170, 70))
            g.puff(self.x, self.y - 14, (255, 170, 70), 18, glow=True, speed=230)
            g.sfx('explosion', self.x, self.y, 0.45)
            for a in list(g.players) + list(g.active):
                if a is self or getattr(a, 'dead', False) or getattr(a, 'downed', False):
                    continue
                if not a.is_player and not g.npc_enemies(self, a):
                    continue
                dx, dy = a.x - self.x, a.y - self.y
                d = math.hypot(dx, dy)
                if d < 145 and g.world.los(self.x, self.y, a.x, a.y):
                    g.hurt(a, 18 * self.dmg, 'shock', self, dx / (d or 1) * 360, dy / (d or 1) * 360)
            self.atk_cd = max(self.atk_cd, 0.9)
        elif kind == 'hackkonter' and t is not None and getattr(t, 'is_player', False):
            t.acd = max(t.acd, 2.2)          # jams the class ability, no damage: break line of sight or interrupt the tell
            t.fire_cd = max(t.fire_cd, 0.45)
            g.float_text(t.x, t.y - 66, 'HACK-KONTER: FÄHIGKEIT GESTÖRT', (220, 120, 255), 12)
            g.puff(t.x, t.y - 24, (220, 120, 255), 12, glow=True, speed=150)
            g.sfx('hack_done', t.x, t.y, 0.5)

    def psycho_try_special(self, g, t, d, see):
        if not self.psycho or self.psycho_cd > 0 or self.psycho_tell > 0 or t is None or not see:
            return False
        kind = self.psycho_ability
        ok = ((kind == 'mantis' and 145 < d < 340) or
              (kind == 'sandevistan' and getattr(t, 'is_player', False) and 150 < d < 440) or
              (kind == 'schockwelle' and d < 155) or
              (kind == 'hackkonter' and getattr(t, 'is_player', False) and d < 320))
        if not ok:
            return False
        self.psycho_pending = kind
        self.psycho_tell = {'mantis': 0.65, 'sandevistan': 0.55, 'schockwelle': 0.8, 'hackkonter': 0.7}.get(kind, 0.65)
        label = {'mantis': 'MANTIS-KLINGEN', 'sandevistan': 'SANDEVISTAN ...',
                 'schockwelle': 'SCHOCKWELLE ...', 'hackkonter': 'HACK-KONTER ...'}[kind]
        g.float_text(self.x, self.y - 66, label, (255, 120, 120), 13)
        g.ring(self.x, self.y, 70, (255, 90, 90))
        return True

    def calm_move(self, g, dt, sp):
        b = self.behavior
        eg = getattr(self, 'ev_goal', None)      # area C: the event director sends this npc somewhere
        if eg is not None and self.follow is None:
            d = abs(eg[0] - self.x) + abs(eg[1] - self.y)
            if d < 26:
                return 0, 0, sp
            mv = self.steer(g, eg[0], eg[1], d < 90 and g.world.los(self.x, self.y, eg[0], eg[1]), dt)
            return mv[0], mv[1], sp * getattr(self, 'ev_speed', 0.8)
        if self.follow is not None:
            f = self.follow
            if f.dead:
                self.follow = None
                return 0, 0, sp
            d = math.hypot(f.x - self.x, f.y - self.y)
            if d > 90:
                mv = self.steer(g, f.x, f.y, d < 200 and g.world.los(self.x, self.y, f.x, f.y), dt)
                return mv[0], mv[1], sp * (1.3 if d > 250 else 1)
            return 0, 0, sp
        if b == 'patrol' and self.patrol:
            gx, gy = self.patrol[self.pi % len(self.patrol)]
            if abs(gx - self.x) + abs(gy - self.y) < 34:
                self.pi += 1
                self.wander_t = 1.0 + random.random() * 1.5
                return 0, 0, sp
            if self.wander_t > 0:
                self.wander_t -= dt
                return 0, 0, sp
            mv = self.steer(g, gx, gy, False, dt)
            return mv[0], mv[1], sp * 0.5
        if b == 'wander':
            if self.goal is None:
                self.wander_t -= dt
                if self.wander_t <= 0:
                    self.goal = self.random_spot(g, 240)
                    self.path = None
                    self.wander_t = 2 + random.random() * 5
                return 0, 0, sp
            gx, gy = self.goal
            if abs(gx - self.x) + abs(gy - self.y) < 30:
                self.goal = None
                return 0, 0, sp
            mv = self.steer(g, gx, gy, False, dt)
            if mv == (0, 0):
                self.goal = None
            return mv[0], mv[1], sp * (0.45 if not self.psycho else 0.9)
        # guard / idle: return to post
        hx, hy = self.home
        if abs(hx - self.x) + abs(hy - self.y) > 40:
            mv = self.steer(g, hx, hy, False, dt)
            return mv[0], mv[1], sp * 0.6
        return 0, 0, sp

    def random_spot(self, g, rad):
        for _ in range(8):
            a = random.random() * TAU
            d = 60 + random.random() * rad
            x, y = self.x + math.cos(a) * d, self.y + math.sin(a) * d
            tx, ty = int(x // T), int(y // T)
            if not g.world.walk_ai(tx, ty) or g.world.tile(tx, ty) in (C.T_DOOR, C.T_DOOR_LOCKED):
                continue
            r0 = g.world.room_px(self.x, self.y)
            r1 = g.world.room_px(x, y)
            if (r0 is None) != (r1 is None) and self.state != 'flee' and not self.psycho:
                continue        # indoor npcs stay indoors, outdoor ones outdoors
            if r1 is not None and r1.get('restricted') and self.faction in ('civil',):
                continue
            return (tx * T + T / 2, ty * T + T / 2)
        return None

    def steer(self, g, gx, gy, direct, dt):
        """unit-ish move vector toward a goal, using A* unless `direct`"""
        if direct:
            dx, dy = gx - self.x, gy - self.y
            d = math.hypot(dx, dy) or 1
            return dx / d, dy / d
        self.path_t -= dt
        if self.path is None or self.path_t <= 0:
            if g.path_budget > 0:
                g.path_budget -= 1
                self.path = g.world.path(self.x, self.y, gx, gy) or []
                self.path_t = 0.7 + random.random() * 0.4
            elif self.path is None:
                return 0, 0
        while self.path:
            px, py = self.path[0]
            if abs(px - self.x) < 12 and abs(py - self.y) < 12:
                self.path.pop(0)
            else:
                break
        if not self.path:
            return 0, 0
        px, py = self.path[0]
        dx, dy = px - self.x, py - self.y
        d = math.hypot(dx, dy) or 1
        return dx / d, dy / d

    def think(self, g):
        # --- civilians & co
        if self.st['flee'] and self.faction != 'ally':
            psycho_near = any(o.psycho and not o.dead and math.hypot(o.x - self.x, o.y - self.y) < 460
                              and g.world.los(self.x, self.y, o.x, o.y) for o in g.active)
            if psycho_near:
                if self.state != 'flee':
                    self.say('civil_flee', 1.0, True)
                self.state = 'flee'
                self.flee_t = max(self.flee_t, 7.0)
                if self.goal is None:
                    self.goal = self.random_spot(g, 420)
            elif self.state != 'flee' and g.violence_near(self.x, self.y, 260):
                self.state = 'flee'
                self.flee_t = 5.0
                self.goal = None
                self.say('civil_flee', 0.5)
            self.bark_cd -= 0.25
            if self.bark_cd <= 0 and self.state == 'calm':
                self.bark_cd = 14 + random.random() * 20
                if g.near_player(self.x, self.y, 220):
                    self.say('hobo' if self.kind == 'hobo' else 'merchant' if self.kind == 'merchant'
                             else ('civil_hope' if g.power_on else 'civil_idle'), 0.6)
            return
        if self.weapon is None and self.faction == 'ally':
            self.state = 'calm'
            self.target = None
            return
        sight = self.sight * g.weather.sight_mult
        best, bd = None, 1e9
        hostile = self.hostile_to_players(g)
        if self.faction != 'ally':
            for p in g.players:
                if p.downed or p.dead:
                    continue
                d = math.hypot(p.x - self.x, p.y - self.y)
                rng = sight if p.cloak <= 0 else 50
                if d > rng or not g.world.los(self.x, self.y, p.x, p.y):
                    continue
                if not hostile:
                    # trespassing check for corp/law: see a player inside a restricted room
                    if self.faction == 'corp' and g.world.restricted_px(p.x, p.y):
                        self.alert(g, (p.x, p.y))
                        self.say('corp', 1.0, True)
                        hostile = True
                    else:
                        continue
                score = d
                if self.psycho:
                    # Duel focus if a brother just hurt him or is close; otherwise residents are in real danger.
                    recent = g.time - self.psycho_player_t < 4.0
                    score = d * (0.55 if recent or d < 300 else 1.2)
                if score < bd:
                    best, bd = p, score
        # npc enemies (faction wars, allies, psychos) - only nearby
        lead = self.follow if (self.faction == 'ally' and self.follow is not None and not getattr(self.follow, 'dead', False)) else None
        leash = D.BAL['ally_leash']     # B4: allies stay with their brother instead of clearing the floor on their own
        for o in g.active:
            if o is self or o.dead or not g.npc_enemies(self, o):
                continue
            if lead is not None and math.hypot(o.x - lead.x, o.y - lead.y) > leash:
                continue
            d = math.hypot(o.x - self.x, o.y - self.y)
            reach = min(sight, 640 if self.psycho else 340)
            score = d
            if self.psycho:
                if o.faction == 'civil' or o.st['flee']:
                    score = d * (0.32 if self.psycho_rampage else 0.48)   # residents first unless duelling / fighting law
                elif o.faction == 'law':
                    score = d * (0.42 if getattr(self, 'ev_freed', False) and not self.psycho_rampage else 0.8)
                else:
                    score = d * 0.9
            if d < reach and score < bd and g.world.los(self.x, self.y, o.x, o.y):
                best, bd = o, score
        if best is not None:
            if self.state != 'combat':
                self.alert_mark = 0.9
                if best.is_player:
                    g.sfx('alert', self.x, self.y, 0.5)
                    self.say('psycho' if self.psycho else 'robot' if self.body == 'robot' else self.faction, 0.5)
                    g.combat_t = 4.0
                    if self.psycho:
                        g.psycho_seen(self)
                    self.alert(g, (best.x, best.y))
                    self.react_t = 0.45 if self.psycho else 0.6 + random.random() * 0.3
                    self.atk_cd = max(self.atk_cd, self.react_t)
            elif best.is_player:
                g.combat_t = 4.0
            self.state = 'combat'
            self.target = best
            self.search_t = 5.0
            self.update_press(g)
        elif self.state == 'combat':
            t = self.target
            if t is None or t.dead or getattr(t, 'downed', False) or (t.is_player and t.cloak > 0) \
                    or (t.is_player and not self.hostile_to_players(g)) or (not t.is_player and not g.npc_enemies(self, t)) \
                    or (lead is not None and math.hypot(t.x - lead.x, t.y - lead.y) > leash * 1.3):
                self.target = None
                self.state = 'search' if self.goal else 'calm'
                self.search_t = 3.0
            else:
                self.search_t -= 0.25
                if self.search_t <= 0:
                    self.target = None
                    self.state = 'calm'
                    self.path = None

    def token_free(self, g, kind):
        """calm pass: at most 2 enemies (3 from floor 7) shoot at one brother at the same time"""
        t = self.target
        if t is None:
            return True
        cap = 2 if g.floor < 7 else 3       # also holds for fights between factions: no bullet storms off to the side
        c = 0
        for o in g.active:
            if o is not self and not o.dead and o.target is t and getattr(o, 'tok_kind', None) == kind \
                    and getattr(o, 'tok_until', -9.0) > g.time:
                c += 1
                if c >= cap:
                    return False
        return True

    def update_press(self, g):
        """calm pass: at most 2 melee enemies press one brother; the rest wait at medium distance (see update)"""
        t = self.target
        w = D.WEAPONS.get(self.weapon) if self.weapon else None
        if t is None or not t.is_player or w is None or not w['melee']:
            self.press = False
            return
        if self.press and g.time - self.press_seen > 4.0 and not self.psycho:
            self.press = False          # lost contact: hand the slot on
            self.press_seen = g.time
            return
        if self.press:
            return
        c = 0
        for o in g.active:
            if o is not self and not o.dead and getattr(o, 'press', False) and o.target is t and o.state == 'combat' \
                    and o.freeze <= 0 and o.sleep <= 0:
                c += 1
        if c < 2 or self.psycho:
            self.press = True
            self.press_seen = g.time

    def do_attack(self, g, w, d):
        t = self.target
        if t is None or w is None:
            return
        fire = 'feuer' in self.affixes
        rate_mult = 1.0    # W-10: kein Affix macht Angriffe schneller
        if w['melee']:
            self.atk_cd = max(0.85, 1.6 / w['rate']) * rate_mult
            self.aim_lock = None
            g.melee_attack(self, self.weapon, self.ang, self.dmg, dtype='fire' if fire else None)
        else:
            g.fire_weapon(self, self.weapon, self.ang, self.dmg, dtype='fire' if fire else None)
            self.burst -= 1
            if self.burst > 0:
                self.windup = 0.16      # short burst along the locked line ...
            else:
                self.aim_lock = None    # ... then a clear pause
                self.atk_cd = (1.5 + random.random() * 0.8) * rate_mult * (1.4 if self.weapon == 'shotgun' else 1)

    # ------------------------------------------------------------------ bosses
    def boss_update(self, g, dt):
        tgt, bd = None, 1e9
        for p in g.players:
            if p.downed:
                continue
            d = math.hypot(p.x - self.x, p.y - self.y)
            if d < bd:
                tgt, bd = p, d
        if tgt is None:
            return
        if not self.aggro:
            if bd < 520 and g.world.los(self.x, self.y, tgt.x, tgt.y) or self.hp < self.maxhp:
                self.aggro = True
                g.boss_intro(self)
            else:
                return
        g.combat_t = 4.0
        self.target = tgt
        dx, dy = tgt.x - self.x, tgt.y - self.y
        d = bd or 1
        frac = self.hp / self.maxhp
        # calm pass: every attack is  announce (tell >= 0.8 s) -> execute -> recovery (1.2-2 s: stands still, harmless).
        # Rage (< 40 % health) means harder hits and one more ring / mark - never shorter pauses.
        rage = frac < 0.4
        dm = (1.2 if rage else 1.0) * getattr(self, 'b_dmg', 1.0)
        kr = self.kind == 'krampus'
        bal = D.BAL
        # B5: nobody walks, rolls or dashes through a boss - the body pushes the brothers out; a roll into him is answered
        for p in g.players:
            if p.downed:
                continue
            qx, qy = p.x - self.x, p.y - self.y
            qd = math.hypot(qx, qy)
            lim = self.r + p.r - 4
            if qd < lim:
                if qd < 1:
                    qx, qy, qd = math.cos(self.ang), math.sin(self.ang), 1.0
                p.x, p.y, _, _ = g.world.move(p.x, p.y, qx / qd * (lim - qd), qy / qd * (lim - qd), p.r * 0.8)
                if p.dodge_t > 0:
                    p.dodge_t = 0.0
                    self.b_punish = True
        if self.b_punish and self.b_mode is None and self.stun <= 0:
            self.b_punish = False           # the answer is a stomp with the usual tell (ring grows for 0.85 s): get out
            self.b_rest = 0.0
            self.b_mode = self.b_last = 'sweep'
            self.b_timer = 0.0
            self.b_n = 0
            g.sfx('boss_roar', self.x, self.y, 0.7)
            g.float_text(self.x, self.y - 90, 'KEIN DURCHKOMMEN!', (255, 150, 90), 15)
        # B5: N.I.K.O.L.A.U.S. phase 3 - shield elves (he takes little damage while one of them lives) and the present carpet
        if self.b_guard:
            self.b_guard = [q for q in self.b_guard if not q.dead and q.faction == self.faction]
            if not self.b_guard:
                g.toast('Schild-Wichtel erledigt - N.I.K.O.L.A.U.S. ist wieder verwundbar!', (160, 255, 190))
                g.sfx('glass', self.x, self.y, 0.8)
        if not kr and not self.b_p3 and frac < bal['boss_p3'] and self.b_mode is None:
            self.b_p3 = True
            self.b_rest = max(self.b_rest, 2.0)
            g.sfx('alarm', None, None, 0.6)
            g.toast('Phase 3: erst die Schild-Wichtel, dann N.I.K.O.L.A.U.S.!', (255, 160, 90))
            for i in range(3 if g.n_players > 1 else 2):
                a = math.atan2(-dy, -dx) + (i - 1) * 1.2
                x, y = g.world.free_spot_near(self.x + math.cos(a) * 190, self.y + math.sin(a) * 190, 10)
                q = NPC(g, {'kind': 'elfbot', 'x': x / T, 'y': y / T, 'behavior': 'idle'})
                q.alerted = q.provoked = True
                q.faction = self.faction
                q.stun = 2.0 + 0.3 * i
                q.summoned = True
                q.name = 'Schild-Wichtel'
                q.maxhp = q.hp = q.maxhp * 1.5
                g.npcs.append(q)
                self.b_guard.append(q)
                g.ring(x, y, 44, (110, 170, 255))
        # summons: rare, announced, never while more than 3 adds are alive, never in the middle of an attack
        need = 1 if kr else 2
        if self.b_summons < need and frac < 1 - (self.b_summons + 1) / (need + 1) and self.b_mode is None:
            adds = sum(1 for o in g.active if not o.dead and not o.boss and o.state == 'combat' and o.faction != 'ally')
            if adds <= 3:
                self.b_summons += 1
                g.boss_summon(self, 2 if kr else 3)
                self.b_rest = max(self.b_rest, 1.5)
        # contact damage (not while he recovers: that is the window to get close)
        if self.b_rest <= 0:
            for p in g.players:
                if not p.downed and math.hypot(p.x - self.x, p.y - self.y) < self.r + p.r + 4 and g.time - getattr(p, 'boss_touch_t', -9.0) > 0.8:
                    p.boss_touch_t = g.time
                    g.hurt(p, 24 * dm, 'blunt', self, (p.x - self.x) * 12, (p.y - self.y) * 12)
        # explosive marks (nikolaus mortar)
        for m in self.b_marks[:]:
            m[2] -= dt
            if m[2] <= 0:
                self.b_marks.remove(m)
                g.explode(m[0], m[1], 85, 42 * dm, self, hurt_tiles=len(m) < 4)      # carpet presents leave the walls alone
        mode = self.b_mode
        self.moving = False
        if mode is None:
            self.ang = math.atan2(dy, dx)
            if self.b_rest > 0:
                self.b_rest -= dt           # recovery window: vulnerable, does nothing
                return
            if d > 150:
                ox, oy = self.x, self.y
                self.x, self.y, _, _ = g.world.move(self.x, self.y, dx / d * self.spd * dt, dy / d * self.spd * dt, self.r * 0.7, True)
                self.moving = True
                self.anim += dt * 6
                g.boss_crush(self)
            self.b_t -= dt
            if self.b_t <= 0:
                if kr:
                    opts = ['charge', 'charge', 'volley']
                    if d < 190:
                        opts += ['sweep', 'sweep', 'sweep']
                    elif d < 450:
                        opts += ['chain', 'chain']                  # B5: punishes standing still at range
                elif self.b_p3:
                    opts = ['carpet', 'carpet', 'mortar', 'laser', 'volley', 'spiral']
                else:
                    opts = ['spiral', 'mortar', 'laser', 'volley']
                last = getattr(self, 'b_last', None)
                if not kr or last in ('volley', 'chain'):           # N.: never the same attack twice; K.: never two volleys / chains in a row
                    opts = [o for o in opts if o != last] or opts
                self.b_mode = self.b_last = random.choice(opts)
                self.b_timer = 0.0
                self.b_n = 0
                self.b_ang = self.ang
                g.sfx('boss_roar', self.x, self.y, 0.8 if self.b_mode in ('charge', 'sweep') else 0.45)
        elif mode == 'charge':
            self.b_timer += dt
            if self.b_timer < 0.65:
                self.b_ang = math.atan2(dy, dx)
                self.ang = self.b_ang
            elif self.b_timer < 0.95:
                pass                        # line is locked: now it can be side-stepped
            elif self.b_timer < 1.65:
                sp = 580
                self.x, self.y, hx, hy = g.world.move(self.x, self.y, math.cos(self.b_ang) * sp * dt, math.sin(self.b_ang) * sp * dt, self.r * 0.7, True)
                g.boss_crush(self)
                self.anim += dt * 14
                self.moving = True
                for p in g.players:
                    if not p.downed and math.hypot(p.x - self.x, p.y - self.y) < self.r + 22 and g.time - getattr(p, 'boss_touch_t', -9.0) > 0.8:
                        p.boss_touch_t = g.time
                        g.hurt(p, (46 if kr else 40) * dm, 'blunt', self, math.cos(self.b_ang) * 700, math.sin(self.b_ang) * 700)
                if hx or hy:
                    g.shake(8)
                    g.sfx('boss_stomp', self.x, self.y, 1.0)
                    self.end_mode(2.0)          # rammed a wall: the longest recovery window (was a self-stun)
            else:
                self.end_mode(1.6)
        elif mode == 'chain':
            # B5: K.R.A.M.P.U.S. throws his chain along a line that locks after 0.7 s; whoever still stands on it at 1.05 s is
            # dragged in front of him and gets the stomp (again with its own 0.85 s tell). A step to the side is enough.
            self.b_timer += dt
            if self.b_timer < 0.7:
                self.b_ang = math.atan2(dy, dx)
                self.ang = self.b_ang
            elif self.b_timer >= 1.05:
                ca, sa = math.cos(self.b_ang), math.sin(self.b_ang)
                L = 470.0
                ex, ey, _, _ = g.world.raycast(self.x, self.y, self.b_ang, L)
                g.beams.append([self.x, self.y - 20, ex, ey - 20, (200, 205, 225), 0.3, 0.3, 5])
                g.sfx('boss_stomp', self.x, self.y, 0.7)
                caught = False
                for p in g.players:
                    if p.downed or p.dodge_t > 0:
                        continue
                    qx, qy = p.x - self.x, p.y - self.y
                    t_ = qx * ca + qy * sa
                    if 0 < t_ < L and abs(-qx * sa + qy * ca) < 28 and g.world.los(self.x, self.y, p.x, p.y):
                        caught = True
                        g.hurt(p, 14 * dm, 'blade', self)
                        if not p.downed:
                            pull = max(0.0, t_ - (self.r + 40))
                            for _ in range(8):
                                p.x, p.y, _, _ = g.world.move(p.x, p.y, -ca * pull / 8, -sa * pull / 8, p.r * 0.8)
                            p.vx = p.vy = 0.0
                            g.float_text(p.x, p.y - 62, 'HERANGEZOGEN!', (220, 225, 240), 15)
                if caught:
                    self.b_mode = 'sweep'
                    self.b_timer = 0.0
                else:
                    self.end_mode(1.6)
        elif mode == 'carpet':
            # B5: N.I.K.O.L.A.U.S. phase 3 - three rows of marked present bombs roll through the arena one after the other
            # (2.0 / 2.7 / 3.4 s fuse, circles show the exact blast, rows are offset): stand in a gap or step back out of it
            self.b_timer += dt
            if self.b_timer > 0.6 and self.b_n == 0:
                self.b_n = 1
                g.sfx('shoot_rocket', self.x, self.y, 0.8)
                ca, sa = math.cos(self.b_ang), math.sin(self.b_ang)
                for row in range(3):
                    fwd = 170 + row * 180
                    for k_ in range(3):
                        lat = (k_ - 1) * 270 + (row % 2) * 135 - 67
                        x, y = self.x + ca * fwd - sa * lat, self.y + sa * fwd + ca * lat
                        if not g.world.solid_px(x, y):
                            self.b_marks.append([x, y, 2.0 + row * 0.7, 'gift', 2.0 + row * 0.7])
            if self.b_timer > 1.0:
                self.end_mode(2.0)
        elif mode == 'sweep':
            self.b_timer += dt
            if self.b_timer >= 0.85:
                g.sfx('boss_stomp', self.x, self.y, 1.0)
                g.shake(7)
                g.ring(self.x, self.y, 150, (255, 120, 60))
                for p in g.players:
                    pd = math.hypot(p.x - self.x, p.y - self.y)
                    if not p.downed and pd < 155:
                        g.hurt(p, 42 * dm, 'blunt', self, (p.x - self.x) / (pd or 1) * 650, (p.y - self.y) / (pd or 1) * 650)
                self.end_mode(1.5)
        elif mode == 'volley':
            # two rings (three in rage) of slow, big orbs with walkable gaps
            self.b_timer += dt
            rings = 3 if rage else 2
            if self.b_n < rings and self.b_timer >= 0.9 + 0.75 * self.b_n:
                cnt = 10 if kr else 12
                off = self.b_ang + self.b_n * math.pi / cnt
                for i in range(cnt):
                    a = off + i / cnt * TAU
                    g.spawn_bullet(self, self.x, self.y - 10, a, 170, 18 * dm, 'fire' if kr else 'energy', self.faction,
                                   color=(255, 120, 50) if kr else (255, 80, 80), life=3.2, r=7)
                g.sfx('enemy_shot', self.x, self.y, 0.8)
                self.b_n += 1
            if self.b_timer > 0.9 + 0.75 * (rings - 1) + 0.3:
                self.end_mode(1.7)
        elif mode == 'spiral':
            # a slow two-armed spiral (three arms in rage): walk with the gap
            self.b_timer += dt
            if self.b_timer >= 0.8:
                self.b_ang += dt * 1.5
                arms = 3 if rage else 2
                if self.b_n < 15 and self.b_timer >= 0.8 + 0.16 * self.b_n:
                    self.b_n += 1
                    for k in range(arms):
                        g.spawn_bullet(self, self.x, self.y - 10, self.b_ang + k * TAU / arms, 170, 14 * dm, 'energy', self.faction,
                                       color=(255, 70, 90), life=3.2, r=7)
                    g.sfx('turret_shot', self.x, self.y, 0.3)
            if self.b_timer > 0.8 + 0.16 * 15 + 0.2:
                self.end_mode(1.8)
        elif mode == 'mortar':
            self.b_timer += dt
            if self.b_timer > 0.5 and not self.b_marks:
                g.sfx('shoot_rocket', self.x, self.y, 0.8)
                for p in g.players:
                    if p.downed:
                        continue
                    for i in range(3 if rage else 2):
                        a = random.random() * TAU
                        rr = (60 + random.random() * 70) if i else 0
                        self.b_marks.append([p.x + math.cos(a) * rr, p.y + math.sin(a) * rr, 1.6 + i * 0.5])
                self.end_mode(2.0)
        elif mode == 'laser':
            # the line shows where the sweep starts; then a slow sweep to one side
            self.b_timer += dt
            if self.b_timer < 0.65:
                self.b_ang = math.atan2(dy, dx) - 0.8
            elif self.b_timer < 0.9:
                pass
            else:
                self.b_ang += dt * 0.75
                if self.b_n < 32 and self.b_timer >= 0.9 + 0.07 * self.b_n:
                    self.b_n += 1
                    g.spawn_bullet(self, self.x, self.y - 10, self.b_ang, 420, 13 * dm, 'energy', self.faction, color=(120, 255, 255), life=1.9, r=5)
                    if self.b_n % 2:
                        g.sfx('shoot_rifle', self.x, self.y, 0.3)
            if self.b_timer > 0.9 + 0.07 * 32 + 0.1:
                self.end_mode(1.6)

    def end_mode(self, pause):
        self.b_mode = None
        self.b_rest = max(1.2, min(2.0, pause))     # recovery: stands still, no contact damage
        self.b_t = 0.6                              # then a short approach before the next announcement


# ===================================================================================================== C: savegame
# Everything a brother carries through a run. Unknown simple attributes that other modules add later are saved too
# ('extra'), except the per-frame / per-floor ones listed here.
_SAVE_SKIP = frozenset((
    'acd', 'ambush', 'ang', 'anim', 'body', 'boss', 'boss_touch_t', 'brother', 'buff_stim', 'buff_wine', 'burn', 'burn_src',
    'charge_t', 'chill', 'cloak', 'cls', 'dash_win', 'dead', 'dev', 'dodge_cd', 'dodge_t', 'downed', 'drone_cd', 'dvx', 'dvy',
    'empty_t', 'faction', 'fire_cd', 'flash', 'flying', 'freeze', 'gi', 'hitstun', 'hold_need', 'hold_t', 'hold_target', 'hp',
    'hurt_t', 'idx', 'invuln', 'item_sel', 'kills', 'kvx', 'kvy', 'last_crit', 'last_hit', 'lunge', 'max_shield', 'maxhp',
    'melee', 'melee_cd', 'moving', 'name', 'prompt', 'psycho', 'r', 'reload_gun', 'reload_max', 'reload_t', 'revive',
    'second_used', 'shield', 'shot_t', 'sleep', 'slow', 'spin', 'state', 'step_t', 'stun', 'swing', 'swing_key', 'sx', 'sy',
    'target_mark', 'vx', 'vy', 'weapon', 'windup', 'x', 'y'))


def _player_export(self):
    d = {'dev': self.dev, 'brother': self.brother, 'cls': self.cls, 'hp': round(float(self.hp), 1), 'maxhp': round(float(self.maxhp), 1),
         'shield': round(float(self.shield), 1), 'max_shield': float(self.max_shield),
         'guns': [{k: v for k, v in gun.items() if k in ('key', 'ammo', 'mag')} for gun in self.guns], 'gi': int(self.gi),
         'melee': self.melee, 'items': dict(self.items), 'item_sel': self.item_sel, 'mods': list(self.mods), 'kills': int(self.kills)}
    extra = {}
    for k, v in self.__dict__.items():
        if k in _SAVE_SKIP or k.startswith('_') or k.endswith(('_t', '_cd')):
            continue
        if isinstance(v, (bool, int, float, str)):
            extra[k] = v
    d['extra'] = extra
    return d


def _player_restore(self, d):
    """apply a saved brother (same brother / class as the one this Player was created with); bad values are skipped"""
    def num(key, default):
        v = d.get(key, default)
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else float(default)
    self.mods = [m for m in (d.get('mods') or []) if m in D.MODS]      # no add_mod(): maxhp / shield come from the save
    self.maxhp = max(1.0, num('maxhp', self.maxhp))
    self.hp = max(1.0, min(self.maxhp, num('hp', self.maxhp)))
    self.max_shield = max(0.0, num('max_shield', 25.0 if 'shield' in self.mods else 0.0))
    self.shield = max(0.0, min(max(self.max_shield, 0.0) or 999.0, num('shield', 0.0)))
    guns = []
    for q in (d.get('guns') or [])[:2]:
        if not isinstance(q, dict) or q.get('key') not in D.WEAPONS or D.WEAPONS[q['key']].get('melee'):
            continue
        am = q.get('ammo')
        gun = {'key': q['key'], 'ammo': None if am is None else max(0, int(am))}
        if isinstance(q.get('mag'), (int, float)):
            gun['mag'] = max(0, int(q['mag']))
        guns.append(gun)
    if guns or 'guns' in d:
        self.guns = guns
    self.gi = max(0, min(len(self.guns) - 1, int(num('gi', 0))))
    if d.get('melee') in D.WEAPONS and D.WEAPONS[d['melee']].get('melee'):
        self.melee = d['melee']
    if isinstance(d.get('items'), dict):
        self.items = {k: int(v) for k, v in d['items'].items() if k in D.ITEMS and isinstance(v, (int, float)) and v > 0}
    self.item_sel = d.get('item_sel') if d.get('item_sel') in self.items else next(iter(self.items), None)
    self.kills = int(num('kills', 0))
    for k, v in (d.get('extra') or {}).items():
        if isinstance(k, str) and k not in _SAVE_SKIP and not k.startswith('_') and isinstance(v, (bool, int, float, str)):
            setattr(self, k, v)
    self.downed = False
    self.reload_t = self.reload_max = 0.0
    self.reload_gun = None


Player.export_state = _player_export
Player.restore_state = _player_restore
