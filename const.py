"""NEON FROST - shared constants. This file is the CONTRACT between all modules.

Top-down 2.5D co-op roguelite, cyberpunk winter city. pygame-ce + moderngl.
All modules live flat in the project root. Never call Surface.convert()/convert_alpha()
(the display is an OPENGL window) - create surfaces with pygame.SRCALPHA instead.
"""

# ---------------------------------------------------------------- screen
W, H = 1280, 720          # internal render resolution (all game drawing happens here)
TILE = 48                 # tile size in px
WALL_H = 30               # visual height of walls in px (pseudo 3D: top is shifted up by this)
FPS = 60

# ---------------------------------------------------------------- tiles
T_VOID = 0          # outside map. solid, indestructible, drawn black
T_STREET = 1        # asphalt, lane markings, snow patches
T_SIDEWALK = 2      # paving stones, snow
T_SNOW = 3          # deep snow (parks, yards, alleys)
T_ICE = 4           # frozen pond, slippery
T_FLOOR_HOME = 5    # apartment: worn wood / carpet
T_FLOOR_BAR = 6     # bar/club: dark tiles with neon reflections
T_FLOOR_SHOP = 7    # shop: checker tiles
T_FLOOR_OFFICE = 8  # corp office: grey carpet tiles
T_FLOOR_LAB = 9     # lab: white/teal hex tiles
T_FLOOR_VAULT = 10  # vault / server room: steel plates
T_FLOOR_FACTORY = 11  # factory/warehouse: concrete with hazard stripes
T_RUBBLE = 12       # floor left after a wall was destroyed
T_WALL = 20         # concrete/brick wall. solid, DESTRUCTIBLE
T_WALL_STEEL = 21   # reinforced wall. solid, indestructible (vaults, map border)
T_WINDOW = 22       # glass wall. solid, see-through, shatters easily
T_DOOR = 23         # closed door. opens automatically for anyone
T_DOOR_LOCKED = 24  # locked door. needs keycard / hack / can be bashed or blown up
T_DOOR_OPEN = 25    # open door, walkable

FLOOR_TILES = (T_STREET, T_SIDEWALK, T_SNOW, T_ICE, T_FLOOR_HOME, T_FLOOR_BAR, T_FLOOR_SHOP,
               T_FLOOR_OFFICE, T_FLOOR_LAB, T_FLOOR_VAULT, T_FLOOR_FACTORY, T_RUBBLE, T_DOOR_OPEN)
SOLID_TILES = (T_VOID, T_WALL, T_WALL_STEEL, T_WINDOW, T_DOOR, T_DOOR_LOCKED)
TALL_TILES = (T_WALL, T_WALL_STEEL, T_WINDOW, T_DOOR, T_DOOR_LOCKED)   # drawn as raised blocks
OUTDOOR_TILES = (T_STREET, T_SIDEWALK, T_SNOW, T_ICE)

# ---------------------------------------------------------------- characters
# sprite names for sprites.char(name, facing, frame)
PLAYER_CLASSES = ('runner', 'hacker', 'tank', 'medic', 'ghost', 'pyro', 'santa')
NPC_KINDS = (
    'civilian',   # neutral, flees from violence. winter coats, some variety
    'hobo',       # neutral, sits at fire barrels
    'merchant',   # shop keeper, neutral
    'scientist',  # corp, white coat, flees, may carry keycard
    'thug',       # gang, melee (bat / pipe), punk look, neon mohawk
    'gunner',     # gang, pistol, hoodie + mask
    'cop',        # law, patrols streets, armored uniform, blue lights
    'guard',      # corp security, pistol/smg, black-red armor
    'heavy',      # corp heavy trooper, big armor, shotgun
    'ninja',      # corp assassin, fast melee, dark with cyan visor
    'drone',      # flying security drone (hovering, has shadow), no walk cycle needed
    'elfbot',     # small evil robot elf (green/red, glowing eyes)
    'reindeer',   # cyber reindeer with glowing red nose (friendly easter egg)
    'hostage',    # tied up prisoner / rescued ally
    'krampus',    # BOSS 1: huge horned cyber-demon mech (sprite ~96x112)
    'nikolaus',   # BOSS 2: N.I.K.O.L.A.U.S. rogue AI war-mech in santa colors (sprite ~112x128)
)
FACINGS = ('down', 'up', 'left', 'right')
WALK_FRAMES = 4      # frame 0 = idle pose

# ---------------------------------------------------------------- props (sprites.prop(name))
PROP_KINDS = (
    'crate',            # wooden/plastic crate, destructible, blocks
    'barrel',           # EXPLOSIVE barrel (red, hazard symbol)
    'fire_barrel',      # burning oil drum (light source)
    'streetlamp',       # tall lamp (light source), drawn tall (~48x110)
    'neon_sign',        # standing/hanging neon sign (light source); variants via sprites.prop('neon_sign', variant)
    'vending',          # vending machine (glowing)
    'atm',              # cash machine, hackable
    'terminal',         # computer terminal (mission: hack)
    'mainframe',        # big server mainframe (mission: hack/defend)
    'server',           # server rack
    'safe',             # safe (mission: steal)
    'generator',        # power generator (mission: destroy), sparks
    'turret',           # auto turret base+gun (gun drawn by sprite, static is fine)
    'camera',           # security camera on a pole
    'table', 'chair', 'bed', 'sofa', 'shelf', 'plant', 'bar_counter', 'lab_tank', 'desk', 'locker',
    'car',              # parked hover-car (~96x56), snow on roof; variants
    'dumpster',
    'bench',
    'hydrant',
    'xmas_tree',        # decorated christmas tree with lights (easter egg, ~64x96)
    'snowman',          # snowman (easter egg)
    'gift',             # wrapped present (loot)
    'elevator',         # level exit pad / elevator (2x2 tiles = 96x96, glowing), flat on ground
    'cell_door',        # energy-barrier of hostage cell
    'pedestal',         # shop pedestal for items on sale
)

# ---------------------------------------------------------------- weapons & items (sprites.icon(name) 28x28, sprites.weapon(name) for held guns)
WEAPONS = ('pistol', 'smg', 'shotgun', 'rifle', 'rocket', 'minigun', 'tranq', 'snowgun',
           'flamer', 'railgun', 'tesla', 'launcher', 'ricochet', 'giftgun',
           # melee
           'katana', 'bat', 'fist', 'hammer', 'baton', 'iceblade', 'candycane', 'chainsaw')
MELEE_WEAPONS = ('katana', 'bat', 'fist', 'hammer', 'baton', 'iceblade', 'candycane', 'chainsaw')
ITEMS = ('medkit', 'grenade', 'emp', 'molotov', 'keycard', 'cookie', 'gluehwein', 'stim',
         'shield', 'datachip', 'credits', 'ammo', 'mod')

DISTRICTS = (
    # name, ambient light rgb (0..1), fog/accent color
    ('Unterstadt',      (0.25, 0.27, 0.44), (60, 220, 255)),      # cold and dark, small warm lights
    ('Neon-Basar',      (0.40, 0.25, 0.46), (255, 60, 200)),      # magenta haze
    ('Frosthafen',      (0.22, 0.33, 0.40), (255, 170, 70)),      # teal night, sodium floodlights
    ('Konzernviertel',  (0.31, 0.35, 0.47), (150, 215, 255)),     # clean white-blue
    ('Nordpol-Tower',   (0.46, 0.31, 0.25), (255, 70, 70)),       # warm indoor light
)
FLOORS_PER_DISTRICT = 2
TOTAL_FLOORS = 10       # floor 6 = boss krampus, floor 10 = boss nikolaus
BOSS_FLOORS = {6: 'krampus', 10: 'nikolaus'}

# --- round 2, area C (living world): extra NPC kinds (sprites in sprites_chars.SPECS, stats in data.NPCS)
NPC_KINDS = NPC_KINDS + ('zombie', 'swat', 'sani', 'fireman', 'barkeeper', 'bouncer', 'dj', 'fixer', 'merc', 'streetdoc',
                         'dealer', 'drunk_santa')
