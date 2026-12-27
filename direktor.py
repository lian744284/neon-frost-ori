"""NEON FROST - Stadt-Direktor, Folgen, Brueder, lebende Bosse, feste Orte.

Ein gemeinsames Gedaechtnis (direktor.json, im Web localStorage) steuert, wie die
Stadt auf Lemar (gross) und Lian (klein) reagiert. Alle Effekte sind gedeckelt,
angekuendigt und nie unfair: Hilfe ist sichtbar, Verrat hat Warnzeichen, Bosse
verhandeln/fliehen mit Tell, und jede Entscheidung bleibt im Spiel lesbar.
"""
import json, math, os, random
import const as C

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, 'direktor.json')
DISTRICTS = [d[0] for d in C.DISTRICTS]
LANDMARKS = ('Markt', 'Klinik', 'Bahnhof', 'Festung', 'Schiefer Baum')
CHOICES = [
    dict(id='festung', frage='Festung gefallen. Was wird daraus?', a='Stützpunkt für Bewohner', b='Alles mitnehmen und gehen',
         da='Widerstand wächst, Händler öffnen, Polizei wird nervös.', db='Credits jetzt, Angst später, Gangs wittern Beute.'),
    dict(id='psycho', frage='Ein Cyberpsycho bittet um Hilfe statt Kampf.', a='Klinik statt Knast', b='Der Polizei übergeben',
         da='Er kann später helfen, aber die Stadt bleibt nervös.', db='Sicherer heute, härterer Widerstand morgen.'),
    dict(id='viertel', frage='Das Viertel hat wenig Strom. Wer bekommt ihn?', a='Klinik und Markt', b='Eure Ausrüstung',
         da='Fest, Vertrauen und offene Türen.', db='Stärker im Kampf, Läden schließen früher.'),
    dict(id='gang', frage='Eine Gang bietet Waffenruhe gegen Schutzgeld.', a='Verhandeln', b='Revier zurückholen',
         da='Weniger Kämpfe, aber die Gang wächst.', db='Härter heute, freier morgen.'),
    dict(id='polizei', frage='Die Polizei kennt eure Wege. Neue Route?', a='Durch Bewohner-Hinterhöfe', b='Offen durch die Hauptstraße',
         da='Vertrauen schützt euch, kostet Zeit.', db='Schnell, aber der Direktor lernt mehr.'),
]
BOSS_LINES = {
    'verhandeln': 'Wartet. Wir können das wie Brüder regeln: Ihr geht, ich bleibe König.',
    'fliehen': 'Nicht heute. Die Stadt gehört noch mir!',
    'polizei': 'Polizei! Die Brüder sind hier! Holt sie euch!',
    'drohne': 'Meine Drohnen sehen jeden eurer Schritte.',
    'zurueck': 'Ihr habt mich leben lassen. Fehler. Oder Gnade. Wir werden sehen.',
}

def _district():
    return dict(gang=0, police=0, trust=0, fear=0, shops=1, resistance=0, festival=0, ruin=0,
                fortress='offen', psycho='unbekannt', routes={}, landmark={k: 'normal' for k in LANDMARKS})

def _fresh():
    return dict(version=2, year=1, runs=0, districts={str(i): _district() for i in range(5)},
                brother=dict(trust=50, streit=0, bond=0, revives=0, together=0, choices=[]),
                boss=dict(krampus='unbekannt', nikolaus='unbekannt', returns=0, deals=0),
                endings=[])

def load(path=None):
    base = _fresh()
    try:
        d = json.load(open(path or PATH, encoding='utf-8'))
        if isinstance(d, dict):
            for k in ('year', 'runs'):
                base[k] = int(d.get(k, base[k]) or base[k])
            for i in range(5):
                src = (d.get('districts') or {}).get(str(i)) or {}
                if isinstance(src, dict):
                    for k, v in src.items():
                        if k in base['districts'][str(i)]:
                            base['districts'][str(i)][k] = v
            if isinstance(d.get('brother'), dict): base['brother'].update(d['brother'])
            if isinstance(d.get('boss'), dict): base['boss'].update(d['boss'])
            if isinstance(d.get('endings'), list): base['endings'] = d['endings'][-12:]
    except Exception:
        pass
    return base

def save(state, path=None):
    try:
        tmp = (path or PATH) + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, path or PATH)
        return True
    except Exception:
        return False

class Direktor:
    def __init__(self, g):
        self.g = g
        self.state = load()
        self.rng = random.Random(getattr(g, 'seed', 1) ^ 0xD12EC7)
        self.reset_floor()

    def d(self):
        return self.state['districts'][str(int(getattr(self.g, 'district', 0)) % 5)]

    def reset_floor(self):
        self.t = 0.0; self.route_t = 0.0; self.plan_done = set(); self.seen_dead = set()
        self.boss_stage = 0; self.boss_t = 0.0; self.negotiate_t = 0.0; self.joint_cd = 0.0
        self.prev_downed = [False, False]; self.prev_acd = [0.0, 0.0]; self.floor_seen = 0

    # ---------------------------------------------------------- Entscheidungen / Enden
    def choice_for_floor(self, floor):
        return CHOICES[(max(1, floor) - 1) % len(CHOICES)]

    def apply_choice(self, choice, votes):
        """votes: Liste 0/1 je Spieler. Einigkeit staerkt Vertrauen, Streit bleibt sichtbar."""
        if not choice: return None
        votes = [1 if v else 0 for v in (votes or [0])]
        agreed = len(set(votes)) == 1
        pick = votes[0] if agreed else (1 if sum(votes) * 2 > len(votes) else 0)
        br = self.state['brother']; d = self.d()
        br['trust'] = max(0, min(100, br['trust'] + (6 if agreed else -5)))
        br['streit'] = max(0, br['streit'] + (0 if agreed else 1))
        br['bond'] = max(0, min(100, br['bond'] + (4 if agreed else 1)))
        br['choices'].append(dict(id=choice['id'], pick=pick, agreed=agreed, floor=int(self.g.floor)))
        br['choices'] = br['choices'][-40:]
        cid = choice['id']; sofort = ''
        def heile(frac):
            for pl in self.g.players:
                if not pl.downed: pl.hp = min(pl.maxhp, pl.hp + pl.maxhp * frac)
        if cid == 'festung':
            if pick == 0:
                d['resistance'] += 2; d['trust'] += 2; d['fortress'] = 'stützpunkt'; d['landmark']['Festung'] = 'widerstand'
                heile(0.30); sofort = ' Sofort: beide Brüder +30% Leben, Festung wird Stützpunkt.'
            else:
                d['gang'] += 3; d['fear'] += 2; d['fortress'] = 'geplündert'; self.g.credits += 160
                sofort = ' Sofort: +160 Credits. Die Gang übernimmt die leere Festung.'
        elif cid == 'psycho':
            d['psycho'] = 'klinik' if pick == 0 else 'knast'
            if pick == 0:
                d['trust'] += 2; d['resistance'] += 1; heile(0.20)
                sofort = ' Sofort: Klinik versorgt euch, +20% Leben. Er schuldet euch etwas.'
            else:
                d['police'] += 2; d['fear'] += 2; self.g.credits += 70
                sofort = ' Sofort: +70 Credits Kopfgeld. Bewohner haben es gesehen.'
        elif cid == 'viertel':
            if pick == 0:
                d['festival'] += 3; d['trust'] += 2; d['shops'] = 1; d['landmark']['Markt'] = 'fest'; heile(0.15)
                sofort = ' Sofort: warmes Essen, +15% Leben, Markt feiert nächste Ebene.'
            else:
                d['shops'] = 0; d['fear'] += 2; self.g.credits += 110
                sofort = ' Sofort: +110 Credits aus dem Stromverkauf. Läden bleiben dunkel.'
        elif cid == 'gang':
            if pick == 0:
                kosten = min(60, self.g.credits); self.g.credits -= kosten
                d['gang'] += 2; d['fear'] = max(0, d['fear'] - 1)
                sofort = ' Sofort: %d Credits Schutzgeld, diese Ebene keine Gang-Welle. Sie wächst.' % kosten
            else:
                d['gang'] = max(0, d['gang'] - 3); d['resistance'] += 2; d['police'] += 1; heile(0.10)
                sofort = ' Sofort: Revier frei, Bewohner bringen Essen (+10% Leben).'
        elif cid == 'polizei':
            if pick == 0:
                d['trust'] += 2; d['routes'] = {}; d['police'] = max(0, d['police'] - 2)
                ev = getattr(self.g, 'events', None)
                if ev is not None: ev.known_t = 0; ev.known_pos = None
                sofort = ' Sofort: Polizei verliert eure Spur komplett, Routen gelöscht.'
            else:
                d['police'] += 3; self.g.credits += 90
                sofort = ' Sofort: +90 Credits Beute von der Hauptstraße. Sie kennen jetzt jeden Schritt.'
        for k in ('gang', 'police', 'trust', 'fear', 'resistance', 'festival', 'ruin'):
            d[k] = max(-5, min(10, int(d.get(k, 0))))
        save(self.state)
        return dict(pick=pick, agreed=agreed, text=(choice['da'] if pick == 0 else choice['db']) + sofort)

    def ending(self):
        ds = list(self.state['districts'].values()); br = self.state['brother']
        trust = sum(d['trust'] + d['resistance'] + d['festival'] for d in ds)
        fear = sum(d['fear'] + d['gang'] + d['ruin'] for d in ds)
        if br['trust'] >= 70 and trust >= fear + 4:
            name, text = 'Licht für alle', 'Lemar und Lian bleiben. Die Viertel feiern, die Festungen werden Kliniken.'
        elif fear > trust + 5:
            name, text = 'Kalte Stadt', 'Das Licht ist zurück, aber Türen schließen, wenn die Brüder kommen.'
        elif br['streit'] >= 4:
            name, text = 'Zwei Wege', 'Sie haben die Stadt gerettet und müssen erst wieder Brüder werden.'
        else:
            name, text = 'Neon-Frühling', 'Nicht perfekt. Aber warm genug, um weiterzumachen.'
        if name not in self.state['endings']:
            self.state['endings'].append(name); save(self.state)
        return name, text

    def dialogue(self):
        br = self.state['brother']; d = self.d()
        if br['streit'] >= 3:
            return [('big', 'Lian, wir streiten zu viel. Die Stadt hört zu.'), ('small', 'Dann hör du zuerst zu, Lemar. ...Okay. Zusammen.')]
        if d['festival'] >= 2:
            return [('small', 'Hörst du das? Musik, kein Alarm.'), ('big', 'Das haben wir möglich gemacht, kleiner Bruder.')]
        if d['gang'] >= 3:
            return [('big', 'Die Gang hat das Viertel genommen, während wir weg waren.'), ('small', 'Dann holen wir es zurück. Ecke für Ecke.')]
        if d['fortress'] == 'stützpunkt':
            return [('small', 'Die alte Festung gibt jetzt Suppe aus.'), ('big', 'Besser als Knast. Viel besser.')]
        return [('big', 'Die Stadt merkt sich alles, Lian.'), ('small', 'Dann geben wir ihr etwas Gutes zu merken, Lemar.')]

    # ---------------------------------------------------------- Ebene / Plan
    def on_floor(self, g):
        # Folgen der vorigen Ebene in Jahre uebersetzen
        if self.floor_seen and g.floor != self.floor_seen:
            self._consequences()
        self.reset_floor(); self.floor_seen = g.floor
        d = self.d(); name = DISTRICTS[int(g.district) % 5]
        self.state['year'] = max(self.state.get('year', 1), int(getattr(g, 'year', 1)))
        g.direktor_dialogue = self.dialogue()
        g.direktor_entscheidung = self.choice_for_floor(g.floor)
        g.direktor_ending = self.ending()
        g.direktor_plan = self.plan()
        ev = getattr(g, 'events', None)
        # Haendler schliessen bei Angst/Gang, oeffnen bei Vertrauen/Fest
        if ev is not None:
            if d['shops'] == 0 or d['fear'] >= 5 or d['gang'] >= 6:
                ev.shop_factor = max(ev.shop_factor, 1.65)
                g.toast('Direktor: Angstpreise in %s: alles +65%%. Eure früheren Entscheidungen.' % name, (255, 170, 120))
            elif d['trust'] >= 5 or d['festival'] >= 3:
                ev.shop_factor = min(ev.shop_factor, 0.72)
                g.toast('Direktor: %s vertraut Lemar und Lian: alles -28%% diese Ebene.' % name, (150, 255, 190))
        self._landmarks(g)
        if d['festival'] >= 3:
            self._spawn_many(('civilian', 'merchant', 'civilian'), 3, 'wander', direktor='fest')
            p0 = g.players[0]; g.add_pickup('medkit', p0.x + 80, p0.y, 0, sure=True)
            g.toast('Direktor: Straßenfest am Markt. Gratis-Medkit liegt bereit, Preise -28%.', (255, 220, 150))
        if d['ruin'] >= 4:
            g.toast('Direktor: Ruinen-Viertel. Gang in den Trümmern, aber ihre Munitionskiste steht offen.', (200, 180, 170))
            self._spawn_many(('thug', 'gunner'), 2, 'guard', direktor='ruine')
            p0 = g.players[0]; g.add_pickup('ammo', p0.x - 80, p0.y, 0, sure=True)
        if d['resistance'] >= 4:
            self._spawn_many(('civilian', 'sani'), 2, 'wander', direktor='widerstand')
            for pl in g.players:
                if not pl.downed: pl.hp = min(pl.maxhp, pl.hp + pl.maxhp * 0.25)
            g.toast('Direktor: Widerstand-Klinik versorgt euch: +25% Leben für beide.', (150, 255, 210))
        if d['gang'] >= 4:
            self._spawn_many(('thug', 'gunner', 'heavy')[:2 if g.solo else 3], 3, 'guard', direktor='gang')
            g.toast('Direktor: Gang hat das Viertel besetzt. Räumt sie, oder sie wächst weiter.', (255, 150, 120))
        if d['psycho'] == 'klinik':
            self._spawn_many(('sani',), 1, 'wander', direktor='psycho_hilfe')
            g.toast('Direktor: Der verschonte Cyberpsycho warnt die Klinik vor euch - im Guten.', (170, 255, 220))
        elif d['psycho'] == 'knast':
            g.toast('Direktor: Knast-Gerüchte machen Bewohner misstrauisch.', (255, 190, 140))
        save(self.state)

    def _landmarks(self, g):
        """Prozedurale Viertel, feste Orte: Markt/Klinik/Bahnhof/Festung/Schiefer Baum
        liegen je Viertel immer an derselben Weltstelle (Anker), nur die Strassen
        drumherum sind prozedural. Ihr Zustand veraendert Schild, Plakat, Hilfe
        und stille Momente ueber Jahre."""
        ev = getattr(g, 'events', None); st = getattr(g, 'stadtleben', None)
        d = self.d(); district = int(getattr(g, 'district', 0)) % 5
        anchors = {'Markt': (0.30, 0.34), 'Klinik': (0.68, 0.30), 'Bahnhof': (0.52, 0.72),
                   'Festung': (0.78, 0.68), 'Schiefer Baum': (0.22, 0.68)}
        cols = {'fest': (255, 220, 140), 'widerstand': (150, 255, 210), 'ruine': (200, 180, 170)}
        g.direktor_landmarks = {}
        for i, (ort, (fx, fy)) in enumerate(anchors.items()):
            # Viertel dreht die Karte leicht, der Ort bleibt wiedererkennbar.
            ax = ((fx + district * 0.07) % 0.82 + 0.09) * g.world.pw
            ay = ((fy + district * 0.05) % 0.82 + 0.09) * g.world.ph
            spot = ev.out_spot(40, 300, around=(ax, ay)) if ev is not None else None
            if not spot:
                continue
            zustand = d['landmark'].get(ort, 'normal')
            if ort == 'Markt' and d['festival'] >= 2: zustand = 'fest'
            if ort == 'Markt' and d['ruin'] >= 3: zustand = 'ruine'
            if ort == 'Festung' and d['fortress'] in ('stützpunkt', 'widerstand'): zustand = 'widerstand'
            g.direktor_landmarks[ort] = (spot[0], spot[1], zustand)
            label = ort.upper() if zustand == 'normal' else '%s: %s' % (ort.upper(), zustand.upper())
            col = cols.get(zustand, (170, 220, 255))
            if ev is not None: ev.signs.append((spot[0], spot[1] - 54, label, col))
            if st is not None:
                if zustand != 'normal': st.posters.append((spot[0], spot[1], label, col))
                if ort in ('Schiefer Baum', 'Klinik') and zustand != 'ruine':
                    st.quiet_spots.append(spot)
                if ort == 'Markt' and zustand == 'fest':
                    st.markets.append((spot[0], spot[1], (255, 220, 140), 'Strassenfest'))

    def plan(self):
        d = self.d(); out = []
        if d['police'] >= 2 and d['routes']: out.append('polizei_lernt_wege')
        if d['gang'] >= 3: out.append('gang_besetzt_viertel')
        if d['shops'] == 0 or d['fear'] >= 4: out.append('haendler_geschlossen')
        if d['trust'] >= 3: out.append('bewohner_helfen')
        if d['fear'] >= 3 and d['trust'] <= 0: out.append('bewohner_verraten')
        if d['festival'] >= 2: out.append('fest')
        if d['ruin'] >= 3: out.append('ruine')
        if d['resistance'] >= 3: out.append('widerstand')
        return out

    def _consequences(self):
        g = self.g; d = self.d(); ev = getattr(g, 'events', None); st = getattr(g, 'stadtleben', None)
        if ev is not None:
            if any(f.get('cleared') for f in getattr(ev, 'fortresses', [])):
                d['fortress'] = 'stützpunkt' if d['trust'] >= 0 else 'widerstand'; d['resistance'] += 1; d['landmark']['Festung'] = 'widerstand'
            elif getattr(ev, 'fortresses', []):
                d['fortress'] = 'offen'; d['police'] += 1; d['fear'] += 1
            if getattr(ev, 'chaos_done', False):
                d['ruin'] += 2; d['gang'] += 1; d['psycho'] = 'chaos'; d['landmark']['Markt'] = 'ruine'
            if getattr(ev, 'peak_stars', 0) >= 4: d['police'] += 1
        if st is not None:
            dm = st.district_mem()
            if dm.get('gerettet', 0) > dm.get('verloren', 0): d['trust'] += 1; d['festival'] += 1
            if dm.get('verloren', 0) >= 3: d['fear'] += 1; d['ruin'] += 1
        # Jahre heilen und verschieben Macht
        if int(getattr(g, 'year', 1)) > int(self.state.get('year', 1)):
            for dd in self.state['districts'].values():
                dd['fear'] = max(0, dd['fear'] - 1); dd['ruin'] = max(0, dd['ruin'] - 1)
                if dd['resistance'] >= 3: dd['gang'] = max(0, dd['gang'] - 1); dd['festival'] += 1
                elif dd['gang'] >= 3: dd['gang'] += 1; dd['shops'] = 0
            self.state['year'] = int(g.year)
        save(self.state)

    def _spot(self, rmin=500, rmax=1100):
        ev = getattr(self.g, 'events', None)
        return ev.out_spot(rmin, rmax) if ev is not None else None

    def _spawn_many(self, kinds, cap, beh='idle', **attrs):
        ev = getattr(self.g, 'events', None); out = []
        if ev is None: return out
        for kind in list(kinds)[:cap]:
            spot = self._spot(520, 1150)
            if spot:
                try: out.append(ev.spawn(kind, spot[0], spot[1], beh, **attrs))
                except Exception: pass
        return out

    # ---------------------------------------------------------- Update
    def update(self, g, dt):
        self.t += dt; self.joint_cd = max(0, self.joint_cd - dt)
        self._learn_routes(dt); self._brothers(dt); self._director_events(dt); self._boss(dt); self._landmark_wirkung(g)

    def _landmark_wirkung(self, g):
        # Feste Orte sind keine Deko: einmal je Ebene, nur wenn ihr Zustand es hergibt.
        for ort, (x, y, zustand) in getattr(g, 'direktor_landmarks', {}).items():
            key = 'landmark:' + ort
            if key in self.plan_done: continue
            if not any(not p.downed and math.hypot(p.x - x, p.y - y) < 240 for p in g.players): continue
            ev = getattr(g, 'events', None); d = self.d()
            if ort == 'Markt' and zustand == 'fest':
                self.plan_done.add(key)
                for pl in g.players:
                    if not pl.downed: pl.hp = min(pl.maxhp, pl.hp + pl.maxhp * 0.15)
                g.float_text(x, y - 80, 'STRASSENFEST +15%', (255, 220, 140), 15)
                g.toast('Markt-Fest: Essen und Musik, beide +15% Leben.', (255, 220, 140))
            elif ort == 'Klinik' and zustand in ('widerstand', 'fest'):
                self.plan_done.add(key)
                for pl in g.players:
                    if not pl.downed: pl.hp = min(pl.maxhp, pl.hp + pl.maxhp * 0.30)
                g.float_text(x, y - 80, 'KLINIK +30%', (150, 255, 210), 15)
                g.toast('Widerstand-Klinik: beide +30% Leben, einmal diese Ebene.', (150, 255, 210))
            elif ort == 'Bahnhof' and ev is not None and int(getattr(ev, 'stars', 0)) >= 2:
                self.plan_done.add(key); d['routes'] = {}; ev.known_t = 0; ev.known_pos = None; ev.search_anchor = None
                g.float_text(x, y - 80, 'SPUR VERLOREN', (170, 220, 255), 15)
                g.toast('Bahnhof: Durch die Gleise, Polizei verliert eure Spur komplett.', (170, 220, 255))
            elif ort == 'Festung' and zustand == 'widerstand':
                self.plan_done.add(key)
                g.add_pickup('ammo', x + 60, y, 0, sure=True); g.add_pickup('medkit', x - 60, y, 0, sure=True)
                g.toast('Stützpunkt-Festung: Munition und Medkit liegen für euch bereit.', (150, 255, 210))
            elif ort == 'Schiefer Baum' and zustand != 'ruine':
                self.plan_done.add(key)
                br = self.state['brother']; br['bond'] = min(100, br['bond'] + 2)
                for pl in g.players:
                    if not pl.downed: pl.hp = min(pl.maxhp, pl.hp + pl.maxhp * 0.10)
                g.float_text(x, y - 80, 'STILLER ORT', (255, 226, 185), 15)
                g.toast('Schiefer Baum: kurz durchatmen, +10% Leben, Brüder-Bond steigt.', (255, 226, 185))

    def _sector(self, x, y):
        w = max(1, self.g.world.pw); h = max(1, self.g.world.ph)
        return '%d,%d' % (min(3, int(x / w * 4)), min(3, int(y / h * 4)))

    def _learn_routes(self, dt):
        self.route_t += dt
        if self.route_t < 2.0: return
        self.route_t = 0.0; d = self.d(); ev = getattr(self.g, 'events', None)
        stars = int(getattr(ev, 'stars', 0)) if ev else 0
        for p in self.g.players:
            if not p.downed:
                k = self._sector(p.x, p.y)
                d['routes'][k] = min(20, int(d['routes'].get(k, 0)) + (2 if stars else 1))
        if stars >= 3: d['police'] = min(10, d['police'] + 0)  # Lernen ja, Eskalation nur ueber Folgen

    def _brothers(self, dt):
        g = self.g; br = self.state['brother']
        if len(g.players) >= 2:
            a, b = g.players[0], g.players[1]
            dist = math.hypot(a.x - b.x, a.y - b.y)
            if dist < 260 and not a.downed and not b.downed:
                br['together'] = min(9999, br['together'] + dt)
                if int(br['together']) % 60 == 0 and self.joint_cd <= 0:
                    br['bond'] = min(100, br['bond'] + 1); self.joint_cd = 20
            for i, p in enumerate(g.players[:2]):
                if self.prev_downed[i] and not p.downed:
                    br['revives'] += 1; br['trust'] = min(100, br['trust'] + 4); br['bond'] = min(100, br['bond'] + 3)
                    g.float_text(p.x, p.y - 72, 'BRUDERHERZ', (255, 200, 220), 14)
                    if br['trust'] >= 75:
                        p.hp = min(p.maxhp, p.hp + p.maxhp * 0.20)
                        g.toast('Bruderherz: Hohes Vertrauen, Aufstehen heilt +20%.', (255, 200, 220))
                self.prev_downed[i] = bool(p.downed)
            # Gemeinsame Faehigkeit: beide Faehigkeiten kurz nacheinander + Naehe = Frostbund
            acd = [p.acd for p in g.players[:2]]
            used = [acd[i] > self.prev_acd[i] + 0.5 for i in range(2)]
            if all(used) and dist < 340 and self.joint_cd <= 0:
                self.joint_cd = 25; br['bond'] = min(100, br['bond'] + 2)
                stark = br['bond'] >= 60 or br['trust'] >= 75
                radius, frost = (340, 2.6) if stark else (260, 1.6)
                cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
                g.ring(cx, cy, radius, (170, 230, 255))
                g.toast('Frostbund%s: Lemar und Lian frieren den Moment ein.' % (' STARK' if stark else ''), (170, 230, 255))
                for n in list(g.active):
                    if not n.dead and not n.boss and n.faction not in ('civil', 'ally') and math.hypot(n.x - cx, n.y - cy) < radius:
                        n.freeze = max(getattr(n, 'freeze', 0), frost); n.stun = max(getattr(n, 'stun', 0), frost * 0.5)
            self.prev_acd = acd
        else:
            br['bond'] = min(100, br['bond'] + dt * 0.002)

    def _director_events(self, dt):
        g = self.g; d = self.d(); ev = getattr(g, 'events', None)
        if ev is None: return
        stars = int(getattr(ev, 'stars', 0))
        # Polizei sagt Route voraus: Hinterhalt am meistgenutzten Sektor, angekuendigt
        if 'polizei_hinterhalt' not in self.plan_done and stars >= 3 and d['police'] >= 4 and d['routes'] and max(d['routes'].values()) >= 10 and self.t > 18:
            self.plan_done.add('polizei_hinterhalt')
            sector = max(d['routes'], key=lambda k: d['routes'][k]); sx, sy = [int(v) for v in sector.split(',')]
            x = (sx + .5) / 4 * g.world.pw; y = (sy + .5) / 4 * g.world.ph
            g.toast('Direktor: HINTERHALT Sektor %s. Polizei kannte eure Route. Raus da oder durch!' % sector, (255, 120, 100))
            ev.known_pos = (x, y); ev.search_anchor = (x, y); ev.known_t = max(ev.known_t, 20)
            for kind in ('cop', 'swat', 'cop'):
                spot = ev.out_spot(420, 760, around=(x, y))
                if spot: ev.spawn(kind, spot[0], spot[1], 'search', ev_cop=True, ev_patrol=True, direktor='hinterhalt')
        # Bewohner helfen oder verraten, einmal je Ebene und lesbar
        if 'bewohner' not in self.plan_done and self.t > 25:
            self.plan_done.add('bewohner')
            if d['trust'] >= 5 or d['festival'] >= 3:
                p = g.players[0]; g.add_pickup('medkit', p.x + 70, p.y, 0, sure=True); g.add_pickup('ammo', p.x - 70, p.y, 0, sure=True)
                g.credits += 60
                g.toast('Bewohner: „Für Lemar und Lian.“ Medkit, Munition und 60 Credits gesammelt.', (150, 255, 190))
            elif d['fear'] >= 5 and d['trust'] <= 0 and stars >= 2:
                ev.known_pos = (g.players[0].x, g.players[0].y); ev.search_anchor = ev.known_pos; ev.known_t = max(ev.known_t, 18)
                self._spawn_many(('cop', 'swat'), 2, 'search', ev_cop=True, direktor='verrat')
                g.toast('VERRAT: Ein Bewohner hat euch gemeldet. Polizei ist unterwegs zu euch.', (255, 120, 100))
        # Gang besetzt freie Strassen, wenn Polizei schwach ist
        if 'gang_welle' not in self.plan_done and d['gang'] >= 6 and stars <= 1 and self.t > 40:
            self.plan_done.add('gang_welle'); self._spawn_many(('thug', 'gunner'), 2, 'guard', direktor='gang_welle')
            g.toast('Direktor: Die Gang nutzt die ruhige Lage und besetzt die Straße.', (255, 170, 120))

    def _boss(self, dt):
        g = self.g; b = getattr(g, 'boss', None)
        if b is None or b.dead or not getattr(b, 'aggro', False): return
        frac = b.hp / max(1, b.maxhp); key = b.kind
        # Rueckkehrer: frueher verschont/gefluechtet = veraendert zurueck
        if self.boss_stage == 0 and self.state['boss'].get(key) in ('geflohen', 'deal'):
            self.boss_stage = 1; b.maxhp = int(b.maxhp * 1.15); b.hp = b.maxhp
            self._spawn_many(('drone',), 1, 'combat', direktor='boss_rueckkehr')
            g.toast(BOSS_LINES['zurueck'] + ' Stärker als letztes Mal, mit Drohne.', (255, 210, 140))
        # Verhandeln bei 55%: Interagieren in Naehe = Deal, Schiessen/Abwarten = Kampf geht weiter
        if self.boss_stage <= 1 and frac <= 0.55:
            self.boss_stage = 2; self.negotiate_t = 8.0; b.b_rest = max(getattr(b, 'b_rest', 0), 2.0)
            g.toast('Boss verhandelt: %s [E in der Nähe = Deal]' % BOSS_LINES['verhandeln'], (255, 230, 160))
        if self.boss_stage == 2:
            self.negotiate_t -= dt
            near = [p for p in g.players if not p.downed and math.hypot(p.x - b.x, p.y - b.y) < 260]
            inp_ok = False
            try: inp_ok = any(g.mgr.get(p.dev).interact_p for p in near)
            except Exception: pass
            if near and inp_ok:
                self.boss_stage = 3; self.state['boss'][key] = 'deal'; self.state['boss']['deals'] += 1
                g.credits += 250; b.aggro = False; b.state = 'calm'; b.hp = max(b.hp, b.maxhp * 0.25)
                d = self.d(); d['gang'] = max(0, d['gang'] - 2); d['trust'] += 1
                g.toast('Deal: +250 Credits, Gang zieht aus dem Viertel ab. Er kommt verändert zurück.', (170, 255, 210)); save(self.state); return
            if self.negotiate_t <= 0:
                self.boss_stage = 3; g.toast('Boss: „Dann eben Krieg.“', (255, 150, 120))
        # Drohnen + Polizei rufen bei 35%
        if self.boss_stage == 3 and frac <= 0.35:
            self.boss_stage = 4; ev = getattr(g, 'events', None)
            g.toast(BOSS_LINES['drohne'], (170, 220, 255))
            if ev is not None:
                self._spawn_many(('drone', 'drone'), 2, 'combat', direktor='boss_drohne')
                if int(getattr(ev, 'stars', 0)) >= 2:
                    g.toast(BOSS_LINES['polizei'], (255, 170, 120)); ev.known_pos = (g.players[0].x, g.players[0].y); ev.known_t = 12
                    self._spawn_many(('cop',), 1, 'search', ev_cop=True, direktor='boss_polizei')
        # Flucht bei 18%, wenn kein Deal: Boss entkommt, kehrt spaeter veraendert zurueck
        if self.boss_stage == 4 and frac <= 0.18:
            self.boss_stage = 5; self.state['boss'][key] = 'geflohen'; self.state['boss']['returns'] += 1
            spot = self._spot(900, 1400)
            if spot: b.x, b.y = spot
            b.aggro = False; b.state = 'flee'; b.hp = max(b.hp, b.maxhp * 0.30)
            d = self.d(); d['fear'] += 1; d['gang'] += 1
            g.toast(BOSS_LINES['fliehen'] + ' Angst im Viertel steigt. Er kehrt stärker zurück.', (255, 190, 130)); save(self.state)

def attach(game):
    d = Direktor(game); game.direktor = d
    game.floor_hooks.append(lambda g: d.on_floor(g))
    game.update_hooks.append(lambda g, dt: d.update(g, dt))
