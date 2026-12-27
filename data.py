"""NEON FROST - game data: classes, weapons, items, cyber-mods, npc stats, texts (German)."""
import const as C

# ---------------------------------------------------------------- damage types
# multipliers [flesh, armor, robot]
DTYPES = {
    'kinetic':   (1.0, 0.6, 0.8),
    'energy':    (1.0, 1.5, 1.0),
    'shock':     (0.8, 0.9, 2.2),
    'fire':      (1.5, 0.8, 0.4),
    'cryo':      (1.0, 1.0, 1.0),
    'explosive': (1.0, 1.0, 1.2),
    'blade':     (1.4, 0.6, 0.7),
    'blunt':     (1.0, 1.0, 1.3),
    'tranq':     (1.0, 0.3, 0.0),
}
DTYPE_COLOR = {
    'kinetic': (255, 230, 150), 'energy': (120, 255, 255), 'shock': (200, 140, 255),
    'fire': (255, 140, 40), 'cryo': (170, 220, 255), 'explosive': (255, 200, 80),
    'blade': (140, 255, 230), 'blunt': (230, 230, 230), 'tranq': (140, 255, 140),
}
DTYPE_NAME = {'kinetic': 'Kinetisch', 'energy': 'Energie', 'shock': 'Schock', 'fire': 'Feuer',
              'cryo': 'Kryo', 'explosive': 'Explosiv', 'blade': 'Klinge', 'blunt': 'Wucht', 'tranq': 'Betäubung'}
BODY = {'flesh': 0, 'armor': 1, 'robot': 2}

# ---------------------------------------------------------------- weapons
# dmg per projectile, rate = shots per second, spread in degrees, speed px/s, ammo = max ammo (None = infinite)
# special: handled in game code. tier 0 = starter, 1..3 = loot quality
def _w(name, dtype, dmg, rate, spread=3, speed=900, pellets=1, ammo=None, rng=620, noise=420,
       special=None, tier=1, auto=True, desc='', color=None, melee=False, arc=90, reach=58, kb=140):
    return dict(name=name, dtype=dtype, dmg=dmg, rate=rate, spread=spread, speed=speed, pellets=pellets,
                ammo=ammo, range=rng, noise=noise, special=special, tier=tier, auto=auto, desc=desc,
                color=color or DTYPE_COLOR[dtype], melee=melee, arc=arc, reach=reach, kb=kb)

WEAPONS = {
    # ---- guns
    'pistol':   _w('Neun-Volt', 'kinetic', 14, 3.6, 3, 950, tier=0, auto=False, noise=380,
                   desc='Treue Dienstpistole. Munition geht nie aus.'),
    'smg':      _w('Summer', 'kinetic', 8, 11, 7, 950, ammo=180, tier=1,
                   desc='Spuckt Blei. Schwach gegen Panzerung.'),
    'shotgun':  _w('Türöffner', 'kinetic', 9, 1.25, 16, 850, pellets=7, ammo=28, rng=330, noise=520, tier=1, auto=False, kb=320,
                   special='breach', desc='7 Schrote, wirft Gegner zurück, zerlegt Türen und Fenster.'),
    'rifle':    _w('Laserkarabiner', 'energy', 22, 4.2, 1, 1500, ammo=60, rng=800, tier=2, special='pierce',
                   desc='Durchschlägt Gegner. Stark gegen Panzerung.'),
    'railgun':  _w('Polarstern', 'energy', 95, 0.75, 0, 0, ammo=12, rng=900, noise=600, tier=3, auto=False, special='rail',
                   desc='Schießt DURCH Wände. Ein Schuss, eine Linie aus Licht.'),
    'rocket':   _w('Knallfrosch', 'explosive', 70, 0.8, 2, 520, ammo=8, rng=900, noise=800, tier=3, auto=False, special='rocket',
                   desc='Rakete. Macht aus Wänden Türen.'),
    'launcher': _w('Kartoffelwerfer', 'explosive', 55, 1.3, 4, 460, ammo=14, rng=520, noise=700, tier=2, auto=False, special='bounce_nade',
                   desc='Granaten, die um Ecken hüpfen.'),
    'minigun':  _w('Schneefräse', 'kinetic', 9, 20, 9, 1000, ammo=400, tier=3, special='spinup', kb=60,
                   desc='Braucht Anlauf, macht langsam, hört nicht auf.'),
    'tranq':    _w('Sandmännchen', 'tranq', 1, 1.6, 1, 800, ammo=14, noise=40, tier=1, auto=False, special='sleep',
                   desc='Lautlos. Schläfert Menschen ein, Roboter lachen nur.'),
    'snowgun':  _w('Schneekanone', 'cryo', 6, 5, 6, 620, ammo=90, rng=420, noise=160, tier=2, special='freeze',
                   desc='Friert Gegner ein. Gefrorene zersplittern im Nahkampf (x3).'),
    'flamer':   _w('Glühweinkocher', 'fire', 4, 30, 12, 420, ammo=300, rng=230, noise=260, tier=2, special='flame',
                   desc='Setzt alles in Brand. Fleisch brennt gut, Stahl weniger.'),
    'tesla':    _w('Lichterkette', 'shock', 20, 2.4, 0, 0, ammo=45, rng=340, noise=300, tier=2, special='chain',
                   desc='Blitz springt auf bis zu 4 Ziele. Roboter-Killer, betäubt.'),
    'ricochet': _w('Querschläger', 'blade', 26, 2.2, 2, 700, ammo=36, rng=1400, noise=200, tier=2, auto=False, special='ricochet',
                   desc='Sägeblätter prallen 4x von Wänden ab.'),
    'giftgun':  _w('Bescherung', 'explosive', 30, 1.5, 5, 500, ammo=24, rng=600, noise=500, tier=3, auto=False, special='gift',
                   desc='Verschießt Geschenke. Inhalt: Überraschung.'),
    # ---- melee (rate = swings per second)
    'fist':     _w('Fäuste', 'blunt', 12, 2.6, tier=0, melee=True, arc=80, reach=46, noise=60, kb=160,
                   desc='Immer dabei.'),
    'bat':      _w('Nagelkeule', 'blunt', 24, 1.9, tier=1, melee=True, arc=110, reach=60, noise=90, kb=380, special='stun',
                   desc='Schleudert Gegner weg und betäubt kurz.'),
    'katana':   _w('Neon-Katana', 'blade', 30, 2.8, tier=2, melee=True, arc=130, reach=66, noise=40, kb=90, special='deflect',
                   desc='Schnell. Wehrt Kugeln im Schwung ab. Hinterhalt = x3.'),
    'hammer':   _w('Abrissbirne', 'blunt', 55, 0.9, tier=2, melee=True, arc=150, reach=70, noise=300, kb=520, special='demolish',
                   desc='Langsam. Reißt Wände ein. Schockwelle.'),
    'baton':    _w('Schockstab', 'shock', 18, 2.4, tier=1, melee=True, arc=90, reach=58, noise=70, kb=120, special='stun',
                   desc='Betäubt. Brät Roboter.'),
    'iceblade': _w('Eiszapfen', 'cryo', 22, 2.3, tier=2, melee=True, arc=110, reach=64, noise=40, kb=100, special='freeze',
                   desc='Friert bei Treffer ein.'),
    'candycane': _w('Zuckerstange', 'blunt', 26, 2.2, tier=3, melee=True, arc=120, reach=66, noise=60, kb=260, special='lifesteal',
                    desc='Süß. Jeder Kill heilt dich.'),
    'chainsaw': _w('Tannenfäller', 'blade', 7, 14, tier=3, melee=True, arc=50, reach=58, noise=420, kb=20, special='saw',
                   desc='Gedrückt halten. Sägt sich durch alles - auch Türen.'),
}
GUNS = [k for k, v in WEAPONS.items() if not v['melee']]
MELEES = [k for k, v in WEAPONS.items() if v['melee']]

# ---------------------------------------------------------------- consumable items
ITEMS = {
    'medkit':    dict(name='Medkit', desc='Heilt 60 LP.', price=40),
    'grenade':   dict(name='Splittergranate', desc='Werfen. Bumm. Wände weg.', price=35),
    'emp':       dict(name='EMP-Granate', desc='Legt Roboter, Geschütze, Kameras lahm, öffnet Türen.', price=35),
    'molotov':   dict(name='Molotow', desc='Feuerteppich.', price=30),
    'keycard':   dict(name='Schlüsselkarte', desc='Öffnet eine verschlossene Tür oder einen Safe.', price=45),
    'cookie':    dict(name='Lebkuchen', desc='Heilt 20 LP. Rentiere lieben ihn.', price=10),
    'gluehwein': dict(name='Glühwein', desc='Heilt 35 LP, 20s +40% Schaden, leicht wackelig.', price=25),
    'stim':      dict(name='Stim', desc='15s: schneller, Fähigkeit lädt doppelt so schnell.', price=30),
    'shield':    dict(name='Schildzelle', desc='+50 Schild.', price=45),
}
USABLE = tuple(ITEMS.keys())

# ---------------------------------------------------------------- player classes (= loadouts of the brothers)
CLASSES = {
    'runner': dict(name='Kurier', hp=100, speed=265, gun='smg', melee='fist', items=['medkit'],
                   ability='dash', cd=3.0, aname='Blitzschritt',
                   adesc='Teleport-Sprint durch Gegner und Kugeln, hinterlässt Schockspur.',
                   passive='Schnell. Ausweichrolle lädt 40% schneller.'),
    'hacker': dict(name='Netzläufer', hp=85, speed=235, gun='pistol', melee='baton', items=['emp'],
                   ability='hack', cd=9.0, aname='Fernhack',
                   adesc='Hackt alles in der Nähe: Geschütze + Drohnen wechseln die Seite, Türen + Safes öffnen.',
                   passive='Terminals, Safes und Türen sofort. Sieht Gegner durch Wände.'),
    'tank':   dict(name='Brecher', hp=150, speed=210, gun='shotgun', melee='hammer', items=[],
                   ability='charge', cd=6.0, aname='Rammbock',
                   adesc='Stürmt los - durch Wände, Türen und Leute.',
                   passive='Viel Leben, 25% weniger Schaden. Langsam.'),
    'medic':  dict(name='Straßendoc', hp=100, speed=235, gun='tranq', melee='fist', items=['medkit', 'medkit'],
                   ability='heal', cd=14.0, aname='Nanowolke',
                   adesc='Heilfeld: heilt beide Brüder, belebt Bruder sofort wieder.',
                   passive='Wiederbeleben doppelt so schnell. Regeneriert langsam. Startet mit Pistole + Sandmännchen.'),
    'ghost':  dict(name='Schatten', hp=85, speed=250, gun='pistol', melee='katana', items=[],
                   ability='cloak', cd=11.0, aname='Tarnfeld',
                   adesc='5s unsichtbar. Erster Treffer aus der Tarnung: x3 Schaden.',
                   passive='Leise Schritte. Hinterhalt-Schaden auf ahnungslose Gegner.'),
    'pyro':   dict(name='Feuerwerker', hp=110, speed=230, gun='launcher', melee='fist', items=['grenade', 'molotov'],
                   ability='nade', cd=5.0, aname='Böllerwurf',
                   adesc='Wirft eine Sprengladung. Wände? Welche Wände?',
                   passive='Immun gegen eigenes Feuer, 50% weniger Explosionsschaden.'),
    'santa':  dict(name='Der Alte in Rot', hp=120, speed=235, gun='giftgun', melee='candycane', items=['cookie', 'gluehwein'],
                   ability='gifts', cd=10.0, aname='Bescherung',
                   adesc='Lässt Geschenke regnen: Heilung, Munition ... oder Sprengstoff für die Unartigen.',
                   passive='Ho. Ho. Ho. (Geheim-Klasse)'),
}
CLASS_ORDER = ['runner', 'hacker', 'tank', 'medic', 'ghost', 'pyro']
BROTHERS = {
    'big':   dict(name='Lemar', nick='der Große'),
    'small': dict(name='Lian', nick='der Kleine'),
}

# ---------------------------------------------------------------- cyber mods (passive upgrades; pickups + rest-stop choices)
MODS = {
    'hp':        dict(name='Titanknochen', desc='+35 max. Leben, volle Heilung.', color=(255, 90, 90)),
    'speed':     dict(name='Sehnen-Booster', desc='+12% Tempo.', color=(90, 255, 220)),
    'crit':      dict(name='Zielauge Mk.II', desc='20% Chance auf doppelten Schaden.', color=(255, 220, 90)),
    'vamp':      dict(name='Blutfilter', desc='Nahkampf-Kills heilen 10 LP.', color=(220, 60, 90)),
    'armor':     dict(name='Subdermal-Panzer', desc='-20% erlittener Schaden.', color=(160, 170, 200)),
    'ammo':      dict(name='Mag-Schmied', desc='+50% Munition aus allen Quellen, Schuss kostet manchmal nichts.', color=(240, 200, 120)),
    'cool':      dict(name='Kryo-Kühler', desc='Fähigkeit lädt 30% schneller.', color=(120, 200, 255)),
    'ricochet':  dict(name='Smart-Munition', desc='Kugeln prallen einmal von Wänden ab.', color=(200, 255, 120)),
    'regen':     dict(name='Nanoschwarm', desc='Regeneriert 1.5 LP/s außerhalb des Kampfes.', color=(120, 255, 160)),
    'boom':      dict(name='Schwarzpulver-Drüse', desc='Explosionen 35% größer, Kills explodieren manchmal.', color=(255, 150, 60)),
    'frost':     dict(name='Frostkern', desc='Treffer verlangsamen Gegner, 10% Einfrier-Chance.', color=(170, 230, 255)),
    'second':    dict(name='Zweites Herz', desc='1x pro Ebene: statt zu Boden zu gehen, 40% Leben.', color=(255, 120, 180)),
    'magnet':    dict(name='Geldmagnet', desc='Credits fliegen zu dir, +25% Credits.', color=(255, 230, 100)),
    'berserk':   dict(name='Adrenalinpumpe', desc='Unter 35% Leben: +50% Schaden, +20% Tempo.', color=(255, 70, 40)),
    'drone':     dict(name='Begleitdrohne "Wichtel"', desc='Kleine Drohne schießt auf Gegner in der Nähe.', color=(150, 255, 255)),
    'thorns':    dict(name='Tesla-Haut', desc='Nahkampf-Angreifer bekommen einen Schlag (Schock).', color=(200, 150, 255)),
    'dodge':     dict(name='Reflex-Prozessor', desc='Ausweichrolle lädt 35% schneller, Rolle wehrt Kugeln ab.', color=(140, 255, 200)),
    'melee':     dict(name='Gorilla-Arme', desc='+40% Nahkampfschaden und Reichweite.', color=(255, 170, 110)),
    'shield':    dict(name='Schildemitter', desc='25 Schild, lädt sich außerhalb des Kampfes auf.', color=(110, 170, 255)),
    'brother':   dict(name='Bruderherz', desc='In der Nähe deines Bruders: +20% Schaden, -15% erlittener Schaden.', color=(255, 200, 220)),
}

# ---------------------------------------------------------------- npc stats
# body: flesh/armor/robot. faction: civil/gang/law/corp. weapon: key of WEAPONS or None
def _n(name, hp, speed, body, faction, weapon=None, dmg=1.0, sight=380, radius=14, credits=(0, 6), flying=False, flee=False, scale=1.0):
    return dict(name=name, hp=hp, speed=speed, body=body, faction=faction, weapon=weapon, dmg=dmg, sight=sight,
                radius=radius, credits=credits, flying=flying, flee=flee, scale=scale)

NPCS = {
    'civilian':  _n('Passant', 30, 120, 'flesh', 'civil', flee=True),
    'hobo':      _n('Obdachloser', 35, 100, 'flesh', 'civil', flee=True),
    'merchant':  _n('Händlerin', 60, 110, 'flesh', 'civil', flee=True),
    'scientist': _n('Forscher', 30, 125, 'flesh', 'corp', flee=True, credits=(4, 12)),
    'hostage':   _n('Gefangener', 40, 150, 'flesh', 'civil', flee=True),
    'thug':      _n('Schläger', 42, 165, 'flesh', 'gang', 'bat', 0.6, 330, credits=(3, 10)),
    'gunner':    _n('Schütze', 36, 150, 'flesh', 'gang', 'pistol', 0.55, 420, credits=(4, 12)),
    'cop':       _n('Bulle', 60, 155, 'armor', 'law', 'pistol', 0.6, 420, credits=(5, 12)),
    'guard':     _n('Wachmann', 55, 150, 'armor', 'corp', 'smg', 0.5, 420, credits=(6, 14)),
    'heavy':     _n('Schwerer', 150, 105, 'armor', 'corp', 'shotgun', 0.7, 400, radius=17, credits=(12, 25)),
    'ninja':     _n('Klinge', 60, 250, 'flesh', 'corp', 'katana', 0.6, 440, credits=(10, 20)),
    'drone':     _n('Wachdrohne', 34, 170, 'robot', 'corp', 'rifle', 0.35, 460, radius=13, credits=(3, 8), flying=True),
    'elfbot':    _n('Wichtel-Bot', 26, 215, 'robot', 'corp', 'baton', 0.5, 400, radius=10, credits=(2, 6), scale=0.7),
    'reindeer':  _n('Rudi', 220, 230, 'robot', 'civil', None, 1.0, 380, radius=16),
    'krampus':   _n('K.R.A.M.P.U.S.', 1500, 150, 'armor', 'corp', None, 1.0, 900, radius=34, credits=(120, 160)),
    'nikolaus':  _n('N.I.K.O.L.A.U.S.', 2600, 120, 'robot', 'corp', None, 1.0, 1000, radius=42, credits=(0, 0)),
}

# enemy cyber-mods (elite affixes)
AFFIXES = {
    'schnell':   dict(name='Reflexbooster', color=(90, 255, 220)),     # +45% speed, +30% fire rate
    'panzer':    dict(name='Panzerhaut', color=(170, 180, 210)),       # +80% hp, body -> armor
    'schild':    dict(name='Schildgenerator', color=(110, 170, 255)),  # regenerating shield
    'tarn':      dict(name='Tarnhaut', color=(160, 120, 255)),         # mostly invisible until close
    'sprung':    dict(name='Sprungbeine', color=(255, 220, 90)),       # leaps at the target
    'feuer':     dict(name='Brandsatz', color=(255, 130, 40)),         # fire damage, explodes on death
    'frost':     dict(name='Kryo-Adern', color=(170, 230, 255)),       # attacks slow, freezing nova on death
    'vampir':    dict(name='Blutpumpe', color=(230, 60, 100)),         # heals when hitting
}

# ---------------------------------------------------------------- texts
BARKS = {
    'civil_idle': ['Kalt heute.', 'Seit der Abschaltung friert sogar das WLAN.', 'Früher gab es hier Lichterketten.',
                   'POLARIS sieht alles.', 'Hast du Strom? Nein? Niemand hat Strom.', 'Meine Tochter fragt, ob der Baum wieder leuchtet.',
                   'Schnee ist das Einzige, was hier noch gratis ist.', 'Frohes Fest. Oder so.'],
    'civil_hope': ['Das Licht ist wieder da!', 'Ihr seid die zwei Brüder, oder? Danke.', 'Es ist warm. Zum ersten Mal seit Wochen.',
                   'Frohe Weihnachten, ihr zwei.', 'Seht nur, der Baum!', 'Meine Kinder werden das nie vergessen.'],
    'civil_flee': ['Nicht schießen!', 'Hilfe!', 'Weg hier!', 'Ich hab nichts gesehen!'],
    'hobo': ['Setz dich ans Feuer, Junge.', 'Ein Lebkuchen für einen alten Mann?', 'Hinter mancher Wand liegt mehr als Dämmwolle.',
             'Die im Tower feiern. Wir frieren.', 'Ich hab mal ein Rentier mit roter Nase gesehen. Ich schwör.'],
    'gang': ['Falsches Viertel!', 'Her mit den Credits!', 'Die Brüder! Schnappt sie!', 'Das wird teuer für euch!'],
    'corp': ['Eindringling!', 'Sektor sichern!', 'POLARIS-Eigentum! Stehenbleiben!', 'Ziel erfasst.'],
    'law': ['Keine Bewegung!', 'Waffe fallen lassen!', 'Verstärkung anfordern!'],
    'psycho': ['ES JUCKT UNTER DEM CHROM!', 'ICH HÖRE DIE GLOCKEN!!', 'ZU VIEL METALL, ZU WENIG ICH!', 'HAHAHAHA!', 'ALLE LICHTER AUS!'],
    'robot': ['BZZT.', 'FROHE. FEINDTAGE.', 'UNARTIG.', 'ARTIGKEIT: 0%.'],
    'merchant': ['Schau dich um. Anfassen kostet.', 'Heute alles zum Normalpreis. Ist ja Weihnachten.', 'Gute Ware, kalte Finger.'],
    'hostage': ['Danke! Ich dachte, das war\'s.', 'Ihr schickt der Himmel!', 'Ich erzähle allen von euch.'],
    'rudi': ['*schnaub*', '*Nase blinkt fröhlich*'],
}

# rest-stop dialogues between the brothers (big = older, small = younger). One per completed floor.
CAMPFIRE = [
    [('small', 'Weißt du noch, wie Mama den Baum immer schief aufgestellt hat?'), ('big', 'Absichtlich. Sie sagte, gerade Bäume haben keine Seele.'), ('small', 'Wir holen das Licht zurück. Für sie.')],
    [('big', 'Du hast gut gekämpft da draußen.'), ('small', 'Hab vom Besten gelernt.'), ('big', '...vom Zweitbesten. Der Beste sitzt neben mir.')],
    [('small', 'Die Leute im Basar haben uns zugewinkt.'), ('big', 'Erstes Mal seit Jahren, dass uns jemand nicht anzeigt.'), ('small', 'Fühlt sich gut an, oder?')],
    [('big', 'Vierzehn Jahre Vorsprung und du rennst mir trotzdem davon.'), ('small', 'Einer muss ja auf dich aufpassen, alter Mann.')],
    [('small', 'Glaubst du, da oben im Tower schneit es auch?'), ('big', 'Da oben machen sie den Schnee. Und verkaufen ihn uns.'), ('small', 'Dann schalten wir die Maschine ab.')],
    [('big', 'Krampus ist Schrott. Die halbe Stadt hat wieder Strom.'), ('small', 'Hast du die Fenster gesehen? Überall Kerzen.'), ('big', 'Das ist kein Sieg. Das ist ein Anfang.')],
    [('small', 'Wenn das vorbei ist, will ich einfach nur schlafen. Im Warmen.'), ('big', 'Und ich koch uns was. Echtes Essen. Kein Paste-Zeug.'), ('small', 'Versprochen?'), ('big', 'Versprochen.')],
    [('big', 'Hör mal. Egal was da oben passiert -'), ('small', 'Sag es nicht. Wir gehen zusammen rein, wir gehen zusammen raus.'), ('big', '...Zusammen.')],
    [('small', 'Weißt du noch, wie alles an Heiligabend anfing?'), ('big', 'Jede Jahreszeit seitdem. Und wir stehen noch.'), ('small', 'Dann bringen wir das Licht zu Ende zurück.')],
]

INTRO = [
    'Neu-Nordheim, 24. Dezember 2099.',
    'Der Konzern POLARIS hat der Unterstadt den Strom abgedreht.',
    'Kein Licht. Keine Heizung. Kein Weihnachten.',
    'Oben im Nordpol-Tower rechnet die KI N.I.K.O.L.A.U.S. aus, wer "artig" genug für Wärme ist.',
    'Es begann mit zwei Brüdern, die genug vom Frieren hatten.',
    'Der Weg durch die Stadt sollte Jahre dauern. Sie gingen ihn trotzdem.',
]
OUTRO = [
    'N.I.K.O.L.A.U.S. ist verstummt.',
    'Ebene für Ebene springt das Netz wieder an.',
    'In der Unterstadt gehen die Lichter an - erst eines, dann tausende.',
    'Irgendwo stellt jemand einen schiefen Baum auf.',
    'Die Sonne geht auf über Neu-Nordheim.',
    'Frohe Weihnachten.',
]
TIPS = [
    'Wände aus Beton lassen sich sprengen, rammen oder einreißen.',
    'Schock-Waffen zerlegen Roboter. Energie durchschlägt Panzerung. Feuer liebt Fleisch.',
    'Gefrorene Gegner zersplittern im Nahkampf.',
    'Liegt jemand am Boden: hingehen und Interagieren halten. Allein rettet dich ein Klon-Chip.',
    'Schlüsselkarten öffnen Türen und Safes. Wachen tragen welche.',
    'Der Weihnachtsbaum auf dem Platz hat jedes Mal etwas für euch.',
    'Cyberpsychos greifen ALLE an. Lasst sie für euch arbeiten.',
    'Explosive Fässer sind Freunde. Aus der Ferne.',
    'Zivilisten nicht verletzen - Zeugen melden Verbrechen, Sterne steigen langsam bis sechs.',
    'Ab fünf Sternen kennt die Polizei eure Position. Darunter sucht sie nur am letzten Sichtungsort.',
    'Bei sechs Sternen jagt MaxTac euch wie Cyberpsychos, mit Terminator-Polizei.',
    'Lebkuchen heilt. Rentiere mögen ihn auch.',
]

# ---------------------------------------------------------------- round 2, area C: living world
NPCS.update({
    'zombie':      _n('Klon-Zombie', 120, 88, 'flesh', 'psycho', 'fist', 1.1, 320, credits=(0, 3)),
    'swat':        _n('SEK', 120, 150, 'armor', 'law', 'shotgun', 0.6, 440, radius=15, credits=(10, 20)),
    'maxtac':      _n('MaxTac', 210, 145, 'armor', 'law', 'rifle', 0.72, 500, radius=16, credits=(25, 45)),
    'terminator':  _n('Terminator-Polizei', 340, 118, 'robot', 'law', 'shotgun', 0.85, 470, radius=19, credits=(40, 70)),
    'sani':        _n('Sanitäterin', 60, 150, 'flesh', 'civil', flee=True),
    'fireman':     _n('Feuerwehrmann', 90, 140, 'flesh', 'civil', flee=True),
    'barkeeper':   _n('Barkeeper', 70, 110, 'flesh', 'civil', flee=True),
    'bouncer':     _n('Türsteher', 160, 130, 'armor', 'civil', 'bat', 0.8, 300, radius=16, credits=(8, 16)),
    'dj':          _n('DJ Frostbeat', 40, 120, 'flesh', 'civil', flee=True),
    'fixer':       _n('Fixerin', 60, 130, 'flesh', 'civil', flee=True),
    'merc':        _n('Söldnerin', 150, 165, 'armor', 'civil', 'rifle', 0.7, 460, credits=(0, 0)),
    'streetdoc':   _n('Straßendoc', 60, 120, 'flesh', 'civil', flee=True),
    'dealer':      _n('Waffenhändler', 80, 120, 'flesh', 'civil', flee=True),
    'drunk_santa': _n('Betrunkener Weihnachtsmann', 80, 70, 'flesh', 'civil', flee=True),
})
BARKS.update({
    'zombie': ['Hrrrrgh ...', 'Kloooon ...', 'Fleeeisch.', '*gurgelt*'],
    'sani': ['Platz da, Sanitäter!', 'Puls? ... Na ja.', 'Den flicken wir wieder zusammen.', 'Nicht anfassen, das ist Kassenleistung.'],
    'fireman': ['Wasser marsch!', 'Zurücktreten!', 'Wer zündet an Heiligabend Mülltonnen an?!', 'Schlauch steht!'],
    'barkeeper': ['Was darf\'s sein?', 'Wer redet, erfährt was. Wer zahlt, erfährt mehr.', 'Heute Glühwein-Spezial.'],
    'bouncer': ['Benehmt euch da drin.', 'Waffen bleiben im Holster.', 'Ich seh alles.'],
    'dj': ['Nächster Track: Stille Nacht, 174 BPM.', 'Hände hoch! ... Nein, zum Tanzen.', 'Bass ist auch Heizung.'],
    'fixer': ['Ich hätte da was für zwei wie euch.', 'Gutes Geld, kurze Arbeit.', 'Diskretion kostet extra.'],
    'merc': ['Für Credits schieße ich in jede Richtung.', 'Ich arbeite auch an Feiertagen.', 'Bezahlt wird vorher.'],
    'streetdoc': ['Tut gleich kurz weh. Also: lang.', 'Chrom rein, Schmerz raus.', 'Garantie? Haha.'],
    'dealer': ['Fällt alles vom Laster. Fast neu.', 'Qualität hat ihren Preis.', 'Keine Fragen, keine Quittung.'],
    'drunk_santa': ['Hohoho-hick!', 'Wo hab ich den Schlitten geparkt?', 'Ihr wart ... hick ... halbwegs artig.',
                    'Rudi! RUDI! Ach, vergiss es.'],
    'singer': ['♪ Stille Nacht ... ♪', '♪ O Tannenbaum ... ♪', '♪ Leise rieselt der Schnee ... ♪', '♪ Alle Jahre wieder ... ♪'],
    'ev_watch': ['Das film ich!', 'Guck mal, da drüben!', 'Schon wieder Blaulicht.', 'Hier ist immer was los.', 'Nicht hinschauen, Kind.'],
    'shakedown': ['Schutzgeld. Heute doppelt, ist ja Weihnachten.', 'Schöner Laden. Wäre schade drum.', 'Kasse auf!'],
    'cop_arrive': ['Aussteigen! Zugriff!', 'Da sind sie!', 'Fahndung läuft - stehenbleiben!'],
    'maxtac': ['MaxTac: Cyberpsycho-Verdacht. Keine Verhandlungen.', 'Ziel als Cyberpsycho einstufen. Zugriff.', 'MaxTac übernimmt die Jagd.'],
    'terminator': ['WIDERSTAND IST ZWECKLOS.', 'ZIEL ERFASST. STILLSTEHEN.', 'MAXTAC-SPEZIALEINHEIT AKTIV.'],
    'cop_calm': ['Weitergehen.', 'Alles ruhig hier?', 'Frohe Weihnachten. Und keine Dummheiten.'],
    'guest': ['Prost!', 'Der DJ ist heute gut.', 'Noch einer geht.', 'Hier drin ist es wenigstens warm.'],
    'informant': ['Ich höre viel. Kostet aber.', 'Psst. Ihr sucht doch was.'],
})

# ---------------------------------------------------------------- B (Runde 2): Magazine, Nachladen, Balance, wahre Texte
# magazine size, reload seconds. gun['ammo'] stays the TOTAL (magazine + reserve); gun['mag'] = rounds in the magazine
_MAG = {'pistol': (12, 0.9), 'smg': (30, 1.2), 'shotgun': (6, 1.5), 'rifle': (20, 1.3), 'railgun': (3, 1.8), 'rocket': (2, 1.9),
        'launcher': (4, 1.6), 'minigun': (120, 2.2), 'tranq': (5, 1.2), 'snowgun': (40, 1.3), 'flamer': (50, 1.5),
        'tesla': (12, 1.4), 'ricochet': (8, 1.3), 'giftgun': (6, 1.5)}
for _k, (_m, _r) in _MAG.items():
    WEAPONS[_k]['mag'] = _m
    WEAPONS[_k]['reload'] = _r
# flamethrower: short range, strong only up close, drinks fuel, burn over time instead of instant kills
WEAPONS['flamer'].update(dmg=3, range=150, ammo=250,
                         desc='Kurze Reichweite, säuft Sprit. Aus der Nähe brutal, zündet Fässer und Kisten. Stahl und Türen halten stand.')
WEAPONS['tranq']['desc'] = 'Lautlos. Schläfert Menschen ein (Gepanzerte nur kurz), Roboter lachen nur.'
WEAPONS['shotgun']['desc'] = '7 Schrote, wirft Gegner zurück, zerlegt Türen - auch verriegelte.'
WEAPONS['hammer']['desc'] = 'Langsam. Reißt Wände und verriegelte Türen ein.'
WEAPONS['railgun']['desc'] = 'Schießt DURCH Wände, Gegner und Kisten. Passanten bleiben verschont.'
WEAPONS['tesla']['desc'] = 'Blitz springt auf bis zu 4 Ziele, verschont Passanten. Roboter-Killer, betäubt.'
WEAPONS['katana']['desc'] = 'Schnell. Wehrt Kugeln im Schwung ab. Hinterhalt = x3.'
WEAPONS['chainsaw']['desc'] = 'Gedrückt halten. Sägt sich durch alles - auch verriegelte Türen.'
ITEMS['emp']['desc'] = 'Legt Roboter, Geschütze, Kameras lahm, öffnet verriegelte Türen.'
ITEMS['grenade']['desc'] = 'Werfen. Bumm. Wände und verriegelte Türen weg.'
CLASSES['hacker'].update(cd=7.0, adesc='Datenstrahl auf alles im Umkreis: Roboter, Drohnen und Geschütze wechseln die Seite, '
                                        'Kameras aus, Türen + Safes auf, Automaten spucken Credits.')
CLASSES['ghost'].update(cd=9.0, adesc='6s unsichtbar und 30% schneller. Erster Treffer aus der Tarnung: x3 Schaden.',
                        passive='Leise Schritte. Hinterhalt x3 auf ahnungslose Gegner (alle anderen x2).')
MODS['ammo']['desc'] = '+50% Munition aus allen Quellen, Schuss kostet manchmal nichts.'
TIPS += [
    'Verriegelte Türen: Schlüsselkarte, Hack, Sprengstoff, Türöffner oder Abrissbirne - Kugeln prallen ab.',
    'Ausweichrolle + Nahkampf = Sprunghieb mit Extra-Schaden und Wucht.',
    'Ahnungslose Gegner trifft man doppelt so hart. Leise lohnt sich.',
    'Wer im Sperrbereich laut schießt, ruft Verstärkung. Aufträge ohne Alarm geben Bonus-Credits.',
    'Große Zahl = Magazin, kleine Zahl = Reserve. Nachgeladen wird automatisch.',
    'Cyber-Mods sind selten: Cyberpsychos und Bosse tragen welche.',
    'Vorsicht: Kugeln und Explosionen treffen auch den Bruder (25% Schaden).',
]

# ---------------------------------------------------------------- RUHE-DURCHGANG (calm pass, 24.12. late)
# Difficulty comes from health, armour, damage per landed hit - never from speed or bullet count.
# All pace numbers of the enemies in one place (actors.py / game.py / combat_fx.py read them).
CALM = dict(
    proj_range=430,                     # enemy bullets die after this distance (was 560): fewer strays crossing the screen
    proj_mult=0.34, proj_cap=285,       # enemy bullets: about 60 % of the old 470 px/s (brothers' guns: 420-1500, unchanged)
    turret_speed=270, turret_cd=0.55,   # sentry guns: slower single shots instead of a stream
    hp_base=1.6, hp_floor=0.09,         # enemy health = base + per floor (was 1.35 + 0.035; 0.06 was too soft on floors 7-9 in play)
    dmg_base=1.45, dmg_floor=0.09,      # enemy damage per landed hit (was 1.15 + 0.04)
    armor_chance=0.25, armor_floor=0.02,    # share of thugs / gunners wearing plates, on every floor
    elite_late=0.06,                    # extra elite chance on floors 6+
)
NPCS['krampus'].update(hp=2100, speed=128)      # was 1500 / 150
NPCS['nikolaus'].update(hp=3100, speed=104)     # was 2600 / 120

# ---------------------------------------------------------------- RUNDE 3, Bereich B: Balance nach Partie 2
# Condensed feedback after play session 2: Polarstern too strong, healing too plentiful, reindeer ally too strong,
# Nikolaus too easy, too many clone chips.
# Harder, never more hectic: nothing in here makes an enemy faster or adds bullets.
CHIPS_MAX = 2            # clone chips per run: start value and cap
SETBACKS_MAX = 2         # both down without a chip: thrown back one floor - at most this often per run, then game over
CHIP_PRICE = 600         # suggested price for game.buy_chip(price) (works once per run)
BAL = dict(
    # ---- sustain of the brothers
    shield_pool=20, shield_delay=8.0, shield_rate=2.5,      # Schildemitter: was 25, after 5 s, 6 per second
    regen_delay=8.0, regen_rate=0.8, regen_cap=0.6,         # Nanoschwarm: was 1.5/s up to full health
    medic_rate=0.5, medic_cap=0.5,                          # Straßendoc passive: was 0.8/s up to full health
    vamp_heal=5, lifesteal_heal=4, killheal_cd=2.0,         # Blutfilter 10 -> 5, Zuckerstange 8 -> 4, one kill-heal per 2 s
    heal_medkit=45, heal_cookie=12, heal_wine=20, heal_ability=30, shield_cell=35, shield_cell_cap=60,
    heal_loot_keep=0.45,     # share of the free healing pickups that really appear (the rest turns into ammo / credits)
    hp_mod=25,               # Titanknochen: +25 max health and 25 healed (was +35 and a full heal)
    dr_cap=0.42,             # class armour + Subdermal-Panzer + Bruderherz together never take off more than this
    dmg_cap=2.6,             # all damage bonuses of a brother multiplied (without the ambush / cloak bonus)
    # ---- enemies keep up with the implants (average mods of both brothers): health and damage per hit, never speed
    mod_hp=0.03, mod_max=16, mod_dmg=0.012, boss_mod_hp=0.035, boss_dmg=1.12, boss_mod_dmg=0.02,
    elite_mods=0.006,        # extra elite chance per average mod on floors 6+
    # ---- allies help, they do not carry
    ally_dmg=0.55, ally_stun=0.3, ally_leash=340, hack_life=25.0, rudi_fight=30.0, rudi_rest=40.0,
    # ---- outlier weapons
    rail_charge=0.45, rail_falloff=0.6, rail_max=3, rail_wall=0.6,
    saw_heat_s=3.2, saw_lock_s=2.2, saw_cool=0.45,
    # ---- bosses
    boss_stun_max=0.5, boss_stun_cd=9.0, boss_guard_dr=0.3, boss_p3=0.35,
    # ---- early floors: a little more ammo from kills, one free weapon near the start
    early_floors=3, early_ammo=0.27,
)
CALM.update(elite_late=0.10)
NPCS['krampus'].update(hp=2500)                  # was 2100: the fight was over in half a minute against a late build
# Polarstern: still one line of light through everything - but it has to charge, holds two shots and reloads slowly;
# every further body and every wall on the line takes power out of the beam.
WEAPONS['railgun'].update(dmg=110, rate=1.1, ammo=12, mag=2, reload=2.2,
                          desc='Lädt kurz auf, 2 Schuss, lädt lange nach. Strahl durch Wände und bis zu 3 Gegner - jeder weitere bekommt weniger ab.')
WEAPONS['chainsaw']['desc'] = 'Gedrückt halten. Sägt sich durch alles - überhitzt aber nach 3 s und braucht dann 2 s Pause.'
WEAPONS['candycane']['desc'] = 'Süß. Kills heilen dich ein wenig.'
WEAPONS['giftgun'].update(dmg=36)                                  # was the weakest tier-3 gun by far
WEAPONS['minigun'].update(dmg=8)
WEAPONS['rifle'].update(dmg=19)                                    # was 22: 1.3 s per floor-8 guard, far ahead of every other gun
ITEMS['medkit']['desc'] = 'Heilt 45 LP. Selten - gut überlegen, wann.'
ITEMS['cookie']['desc'] = 'Heilt 12 LP. Rentiere lieben ihn.'
ITEMS['gluehwein']['desc'] = 'Heilt 20 LP, 20s +40% Schaden, leicht wackelig.'
ITEMS['shield']['desc'] = '+35 Schild (höchstens 60).'
MODS['hp']['desc'] = '+25 max. Leben, heilt 25 LP.'
MODS['vamp']['desc'] = 'Nahkampf-Kills heilen 5 LP (höchstens alle 2 s).'
MODS['regen']['desc'] = 'Nach 8 s ohne Treffer: regeneriert langsam bis 60% Leben.'
MODS['shield']['desc'] = '20 Schild. Lädt sich erst nach 8 s ohne Treffer langsam wieder auf.'
MODS['armor']['desc'] = '-20% erlittener Schaden (alle Panzerungen zusammen höchstens -42%).'
MODS['drone']['desc'] = 'Kleine Drohne schießt auf Gegner in der Nähe. Hilft, trägt aber keinen Kampf.'
# class abilities: one plain sentence that says what the ability is FOR (the courier's was understood after 35 minutes)
CLASSES['runner'].update(adesc='Blitzschritt: springt ein Stück in Blickrichtung - DURCH Gegner und Kugeln hindurch. Alle auf der Linie '
                               'bekommen einen Schock. Zum Entkommen oder um hinter Gegner zu kommen. Bosse lassen dich abprallen.')
CLASSES['hacker'].update(adesc='Fernhack: alles Elektronische im Umkreis gehorcht dir - Türen und Safes auf, Kameras aus, Roboter kämpfen 25 s. '
                               'An Terminals hackt jede Klasse taktisch mit X-Modus, Kosten und Risiko.')
CLASSES['tank'].update(adesc='Rammbock: stürmt geradeaus durch Wände, Türen und Gegner. Macht eigene Eingänge und wirft alles um.')
CLASSES['medic'].update(cd=17.0, adesc='Nanowolke: heilt alle im Kreis um 30 LP und stellt einen Gefallenen sofort wieder auf.',
                        passive='Wiederbeleben doppelt so schnell. Regeneriert langsam bis 50% Leben. Startet mit Pistole + Sandmännchen.')
CLASSES['ghost'].update(adesc='Tarnfeld: 6 s unsichtbar und schneller - Gegner verlieren dich. Der erste Treffer aus der Tarnung macht x3 Schaden.')
CLASSES['pyro'].update(adesc='Böllerwurf: wirft eine Sprengladung, die Wände, Türen und Gruppen wegräumt. Abstand halten!')
CLASSES['santa'].update(adesc='Bescherung: wirft Sprenggeschenke nach vorn und legt drei Päckchen (Heilung, Munition ...) hinter dich.')
# first-use hint per class (toast the first time a brother presses the ability in a run; split-screen shows ~60 characters)
ABILITY_HINT = {
    'runner': 'Blitzschritt: Sprung DURCH Gegner und Kugeln, schockt.',
    'hacker': 'Fernhack: Türen, Kameras, Roboter im Kreis gehorchen.',
    'tank': 'Rammbock: geradeaus durch Wände, Türen und Gegner.',
    'medic': 'Nanowolke: heilt beide im Kreis, stellt den Bruder auf.',
    'ghost': 'Tarnfeld: 6 s unsichtbar - erster Treffer dreifach.',
    'pyro': 'Böllerwurf: prallt ab, sprengt Wände. Abstand halten!',
    'santa': 'Bescherung: Sprenggeschenke nach vorn, Päckchen hinter dir.',
}
TIPS += [
    'Klon-Chips retten euch, wenn niemand mehr steht. Koop: zwei, Singleplayer: drei.',
    'Heilung ist knapp: ein Medkit ist eine Entscheidung. Schild und Regeneration brauchen 8 s Ruhe.',
    'Bosse lassen sich nicht einfrieren und kaum betäuben. Grüner Ring = er erholt sich, jetzt ran.',
    'Verbündete helfen nur kurz: gehackte Roboter brennen nach 25 s durch, Rudi braucht Pausen.',
]

# ---------------------------------------------------------------- round 3, area E: people who sell things, gangs
NPCS.update({
    'armorer':     _n('Panzerschmiedin', 90, 115, 'flesh', 'civil', flee=True),
})
BARKS.update({
    'armorer': ['Platten halten, was Haut nicht hält.', 'Kevlar ist auch nur Stoff mit Abitur.', 'Einmal festschnallen - hält bis zum nächsten Treffer.'],
    'cop_leave': ['Einsatz beendet. Abrücken.', 'Zurück zum Wagen.', 'Hier ist nichts mehr.'],
})

# ---------------------------------------------------------------- Schwächen-Runde 2026-12-26
# Heilung war halbiert und nur 2 Chips: auf Ebene 5/10 laut Bot zu hart. Chips bleiben 2 (Wunsch der Brüder),
# aber Heil-Beute erscheint öfter und ein Medkit trägt weiter. Weiter knapp, nur nicht mehr unfair (W-09/W-20).
BAL.update(heal_loot_keep=0.65, heal_medkit=55)
ITEMS['medkit']['desc'] = 'Heilt 55 LP. Selten - gut überlegen, wann.'
AFFIXES.pop('schnell', None)    # W-10: schwerer über Leben/Panzerung/Stellung, nie über Tempo

# ---------------------------------------------------------------- Cyberpsycho-Runde 2026-12-26
TIPS += [
    'Cyberpsychos jagen Bewohner. Wer sie befreit, muss sie danach stoppen, sonst wüten sie in der Stadt.',
    'Cyberpsycho-Fähigkeiten sind angesagt: Treffer bricht die Ansage. Mantis springt, Sandevistan weicht aus, Schockwelle braucht Abstand.',
    'Gepanzerte Cyberpsychos: Schock und Explosion wirken besser als normale Kugeln.',
]
