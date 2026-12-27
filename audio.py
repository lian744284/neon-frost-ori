"""NEON FROST - procedural audio (SFX + ambience + music), synthesised with numpy.

Public API: pre_init(), init(), play(name, volume, pan), music(name),
ambience(name, volume), set_volume(sfx, music), update(dt).
Nothing here ever raises; without an audio device everything is a silent no-op.
"""
import bisect
import math
import os
import random
import threading
import time

import numpy as np

try:
    import pygame
except Exception:  # pragma: no cover
    pygame = None

SR = 44100
TAU = 2.0 * np.pi
_VERSION = "v4"
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache", "audio")
TRACKS = ("menu", "explore", "combat", "boss", "xmas", "gameover", "campfire")
AMB_CORE = ("amb_wind", "amb_rain", "amb_storm", "amb_fire")
# district beds (20 s) + positional loops (10 s); rendered lazily, only once something asks for them
AMB_BEDS = ("amb_city_low", "amb_market", "amb_harbor", "amb_corp", "amb_factory")
AMB_ENV = AMB_BEDS + ("amb_neon", "amb_machine", "amb_indoor")
AMBIENCES = AMB_CORE + AMB_ENV
_GEN_ORDER = ("menu",) + AMB_CORE + ("explore", "combat", "campfire", "boss", "xmas", "gameover") + AMB_ENV
_LAZY = frozenset(AMB_ENV)
_ENV_VERSION = "e2"
# environment one-shots (soundscape.py); built in the background thread, never in init()
ENV_SFX_NAMES = ("siren_far", "dog_far", "foghorn", "metal_clank", "pa_chime", "toy_jingle", "drone_pass",
                 "gull", "wind_gust", "church_bell", "crowd_cheer")
_SFX_ALIAS = {"church_bell": "bell"}
SFX_NAMES = (
    "shoot_pistol", "shoot_smg", "shoot_shotgun", "shoot_rifle", "shoot_rocket", "shoot_minigun",
    "shoot_tranq", "shoot_snow", "flame", "enemy_shot", "melee_swing", "melee_hit", "katana",
    "explosion", "explosion_big", "glass", "wall_break", "door_open", "door_locked", "door_bash",
    "pickup", "credits", "heal", "hurt", "death", "npc_death", "robot_death", "alarm", "hack_tick",
    "hack_done", "ability_dash", "ability_cloak", "ability_charge", "ability_heal",
    "ability_grenade", "ability_gift", "revive", "downed", "ui_move", "ui_select", "ui_back",
    "mission_done", "level_done", "buy", "deny", "boss_roar", "boss_stomp", "jingle", "step_snow",
    "empty_click", "powerup", "emp", "turret_shot", "alert", "freeze", "speech_blip",
    "thunder", "bell", "hope",
    "hit_flesh", "hit_armor", "hit_robot", "kill_confirm", "reload", "reload_done",
)
_MUSIC_GAIN = 0.75
_AMB_GAIN = 0.8
_FADE = 2.4  # premium crossfade: music breathes between states
_AMB_FADE = 2.2
_N_SFX_CH = 24
_N_RES = 2 + len(AMBIENCES)


# ----------------------------------------------------------------------------
# DSP helpers
# ----------------------------------------------------------------------------
def _smooth_list(limit=8_000_000):
    out = []
    a = 1
    while a <= limit:
        b = a
        while b <= limit:
            c = b
            while c <= limit:
                d = c
                while d <= limit:
                    out.append(d)
                    d *= 7
                c *= 5
            b *= 3
        a *= 2
    return sorted(out)


_SMOOTH = _smooth_list()


def _fastlen(n):
    return _SMOOTH[bisect.bisect_left(_SMOOTH, n)]


def _nearsmooth(n):
    i = bisect.bisect_left(_SMOOTH, n)
    lo, hi = _SMOOTH[max(0, i - 1)], _SMOOTH[i]
    return lo if (n - lo) <= (hi - n) else hi


def _mtof(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def _tt(d):
    return np.arange(int(d * SR)) / SR


def _resp(m, lo=None, hi=None, order=2, sr=SR):
    f = np.fft.rfftfreq(m, 1.0 / sr)
    h = np.ones(len(f))
    if hi:
        h /= np.sqrt(1.0 + (f / hi) ** (2 * order))
    if lo:
        h /= np.sqrt(1.0 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return h


def _filt(x, lo=None, hi=None, order=2):
    """Zero-phase FFT filter for short sounds (zero padded)."""
    n = len(x)
    m = _fastlen(n + 512)
    return np.fft.irfft(np.fft.rfft(x, m) * _resp(m, lo, hi, order), m)[:n]


def _cfilt(x, lo=None, hi=None, order=2):
    """Circular FFT filter for whole loops (keeps the loop seamless)."""
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * _resp(n, lo, hi, order), n)


def _cup(x, n, lo=None, hi=None, order=2):
    """Circular filter + exact FFT upsampling of a reduced-rate loop to n samples."""
    m = len(x)
    X = np.fft.rfft(x) * _resp(m, lo, hi, order, SR * m / float(n))
    return np.fft.irfft(X, n) * (n / float(m))


def _cband(x, fc, bw):
    """Circular gaussian band-pass (narrow band noise = howling/whistling)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x) * np.exp(-((f - fc) / bw) ** 2), n)


def _cconv(x, kern):
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(kern, n), n)


def _env(n, a, r):
    e = np.ones(n)
    a = max(1, min(n, int(a * SR)))
    r = max(1, min(n, int(r * SR)))
    e[:a] = np.linspace(0.0, 1.0, a, endpoint=False)
    e[-r:] *= np.linspace(1.0, 0.0, r)
    return e


def _saw(f, n, ph=0.0, sr=SR):
    """polyBLEP band-limited sawtooth."""
    dt = f / sr
    p = (np.arange(n) * dt + ph) % 1.0
    y = 2.0 * p - 1.0
    m = p < dt
    x = p[m] / dt
    y[m] -= x + x - x * x - 1.0
    m = p > 1.0 - dt
    x = (p[m] - 1.0) / dt
    y[m] -= x * x + x + x + 1.0
    return y


def _pulse(f, n, pw=0.5, ph=0.0):
    return _saw(f, n, ph) - _saw(f, n, ph + pw)


def _dual_lp(raw, fc1, fc2):
    n = len(raw)
    m = _fastlen(n + 256)
    X = np.fft.rfft(raw, m)
    fr = np.fft.rfftfreq(m, 1.0 / SR)
    a = np.fft.irfft(X / np.sqrt(1.0 + (fr / fc1) ** 4), m)[:n]
    b = np.fft.irfft(X / np.sqrt(1.0 + (fr / fc2) ** 4), m)[:n]
    return a, b


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else 0.0


def _rms_to(x, target):
    pk = float(np.max(np.abs(x)))
    if pk < 1e-9:
        return x
    act = x[np.abs(x) > pk * 0.02]
    r = _rms(act) or 1.0
    return x * (target / r)


def _peak_to(x, target):
    pk = float(np.max(np.abs(x)))
    return x if pk < 1e-9 else x * (target / pk)


# ----------------------------------------------------------------------------
# Sound effects
# ----------------------------------------------------------------------------
def _build_sfx():
    """Returns {name: [mono float arrays (pitch variants)]}."""
    R = np.random.default_rng(1224)
    F = _filt

    def ns(d):
        return R.uniform(-1.0, 1.0, int(d * SR))

    def ex(d, tau):
        return np.exp(-_tt(d) / tau)

    def sw(f0, f1, d, w="sin"):
        t = _tt(d)
        ph = np.cumsum(f0 * (f1 / f0) ** (t / d)) / SR
        if w == "sin":
            return np.sin(TAU * ph)
        p = ph % 1.0
        if w == "sq":
            return np.where(p < 0.5, 1.0, -1.0)
        if w == "saw":
            return 2.0 * p - 1.0
        return 2.0 * np.abs(2.0 * p - 1.0) - 1.0

    def hump(d, a=0.3, p=1.0):
        x = np.linspace(0.0, 1.0, int(d * SR))
        return (np.minimum(x / a, 1.0) * np.minimum((1.0 - x) / (1.0 - a), 1.0)) ** p

    def mix(*ps):
        n = max(len(p) for p in ps)
        o = np.zeros(n)
        for p in ps:
            o[:len(p)] += p
        return o

    def at(sec, x):
        return np.concatenate([np.zeros(int(sec * SR)), x])

    def seq(notes, w="sq", tau=0.12, tail=0.12, unit=1.0):
        parts = []
        for (st, m, d) in notes:
            dd = d * unit + tail
            f = _mtof(m)
            y = sw(f, f, dd, w) * ex(dd, tau) * _env(int(dd * SR), 0.003, 0.02)
            parts.append(at(st * unit, y))
        return mix(*parts)

    def bell(m, d=0.5, tau=0.15, idx=1.8):
        t = _tt(d)
        f = _mtof(m)
        return np.sin(TAU * f * t + idx * np.exp(-t / 0.08) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t / tau)

    def bells(notes, unit=1.0, d=0.5, tau=0.15):
        return mix(*[at(st * unit, bell(m, d, tau)) for (st, m) in notes])

    def chord(ms, d, a, r, fc=1900.0):
        n = int(d * SR)
        y = np.zeros(n)
        for m in ms:
            f = _mtof(m)
            y += _saw(f * 0.997, n, R.uniform()) + _saw(f * 1.004, n, R.uniform())
        return F(y, None, fc) * _env(n, a, r)

    S = {}

    def add(name, y, peak, var=1):
        S[name] = (y, peak, var)

    # --- weapons
    d = 0.24
    add("shoot_pistol", mix(F(ns(d), 250, 5000) * ex(d, 0.035), 0.9 * sw(420, 70, d) * ex(d, 0.05),
                            0.5 * F(ns(d), None, 900) * ex(d, 0.09)), 0.72, 3)
    d = 0.13
    add("shoot_smg", mix(F(ns(d), 700, 8000) * ex(d, 0.02), 0.7 * sw(650, 140, d) * ex(d, 0.03)), 0.55, 3)
    d = 0.5
    add("shoot_shotgun", np.tanh(2.0 * mix(F(ns(d), 120, 3500) * ex(d, 0.08), sw(160, 40, d) * ex(d, 0.09),
                                           0.3 * F(ns(d), None, 700) * ex(d, 0.2))), 0.8, 3)
    d = 0.24
    add("shoot_rifle", F(mix(0.6 * sw(2600, 260, d, "saw") * ex(d, 0.07), 0.5 * sw(5200, 520, d) * ex(d, 0.05),
                             0.25 * sw(1300, 130, d, "sq") * ex(d, 0.09)), 150, 7000), 0.55, 3)
    d = 0.7
    add("shoot_rocket", mix(F(ns(d), 200, 2600) * hump(d, 0.08, 1.5), 0.8 * sw(140, 55, d) * ex(d, 0.2),
                            0.4 * F(ns(d), 2000, 7000) * hump(d, 0.3, 2.0)), 0.7)
    d = 0.075
    add("shoot_minigun", F(mix(F(ns(d), 500, 6000) * ex(d, 0.014), 0.8 * sw(300, 110, d, "sq") * ex(d, 0.02)),
                           None, 6000), 0.48, 3)
    d = 0.16
    add("shoot_tranq", mix(F(ns(d), 1800, 7000) * hump(d, 0.06, 2.0), 0.25 * sw(900, 500, d) * ex(d, 0.03)), 0.38, 2)
    d = 0.14
    add("shoot_snow", mix(sw(520, 130, d) * ex(d, 0.04), 0.4 * F(ns(d), None, 1200) * ex(d, 0.03)), 0.5, 2)
    d = 0.34
    add("flame", mix(F(ns(d), 150, 2400) * hump(d, 0.25) * (0.75 + 0.25 * sw(23, 31, d)),
                     0.5 * F(ns(d), None, 300) * hump(d, 0.3)), 0.42, 3)
    d = 0.17
    add("enemy_shot", F(mix(0.7 * sw(900, 200, d, "sq") * ex(d, 0.05), 0.5 * F(ns(d), 400, 5000) * ex(d, 0.02),
                            0.5 * sw(450, 100, d) * ex(d, 0.06)), None, 5000), 0.5, 3)
    d = 0.14
    add("turret_shot", F(mix(0.6 * sw(1500, 300, d, "saw") * ex(d, 0.03), F(ns(d), 900, 7000) * ex(d, 0.018),
                             0.6 * sw(300, 90, d) * ex(d, 0.04)), None, 7000), 0.5, 3)
    d = 0.24
    n1 = ns(d)
    xf = np.linspace(0.0, 1.0, len(n1))
    add("melee_swing", (F(n1, 300, 1200) * (1 - xf) + F(n1, 1200, 5000) * xf) * hump(d, 0.45, 2.0), 0.42, 3)
    d = 0.2
    add("melee_hit", mix(sw(170, 55, d) * ex(d, 0.05), 0.7 * F(ns(d), 100, 1800) * ex(d, 0.025)), 0.7, 3)
    # --- B (round 2): hit confirms per body type, kill confirm, reload, punchier guns
    d = 0.11
    add("hit_flesh", mix(sw(210, 70, d) * ex(d, 0.03), 0.8 * F(ns(d), 200, 1600) * ex(d, 0.016)), 0.5, 3)
    d = 0.16
    add("hit_armor", mix(0.8 * sw(2300, 1700, d) * ex(d, 0.035), 0.5 * sw(3650, 3100, d) * ex(d, 0.02),
                         0.6 * F(ns(d), 1500, 7000) * ex(d, 0.008), 0.5 * sw(180, 80, d) * ex(d, 0.02)), 0.5, 3)
    d = 0.14
    add("hit_robot", mix(0.7 * sw(1250, 520, d, "sq") * ex(d, 0.025), 0.6 * F(ns(d), 2500, 8000) * ex(d, 0.012),
                         0.5 * sw(140, 60, d) * ex(d, 0.03)), 0.48, 3)
    d = 0.3
    add("kill_confirm", mix(sw(120, 42, d) * ex(d, 0.07), 0.7 * F(ns(d), 150, 2500) * ex(d, 0.03),
                            0.35 * at(0.03, bell(79, 0.24, 0.07))), 0.62, 2)
    add("reload", mix(F(ns(0.03), 1500, 6000) * ex(0.03, 0.006), at(0.09, F(ns(0.05), 700, 4000) * ex(0.05, 0.01)),
                      0.4 * at(0.09, sw(300, 150, 0.06) * ex(0.06, 0.02))), 0.4)
    add("reload_done", mix(F(ns(0.04), 1200, 6000) * ex(0.04, 0.007), 0.6 * sw(520, 260, 0.08) * ex(0.08, 0.02),
                           at(0.07, F(ns(0.04), 2000, 7000) * ex(0.04, 0.006))), 0.45)

    def shot(d, click, body_f, body_tau, n_lo, n_hi, n_tau, tail_tau, drive=1.6, sub=0.0):
        """gun shot = transient click + noise crack + pitched body thump + low room tail (+ sub), soft-clipped"""
        tr = np.zeros(int(d * SR))
        k = int(0.004 * SR)
        tr[:k] = R.uniform(-1.0, 1.0, k) * np.linspace(1.0, 0.0, k)
        y = mix(click * tr, F(ns(d), n_lo, n_hi) * ex(d, n_tau), 1.1 * sw(body_f, body_f * 0.28, d) * ex(d, body_tau),
                0.35 * F(ns(d), 120, 1000) * ex(d, tail_tau), sub * sw(90, 38, d) * ex(d, body_tau * 1.6))
        return np.tanh(drive * y) * _env(len(y), 0.0005, 0.02)
    add("shoot_pistol", shot(0.3, 0.9, 330, 0.045, 300, 5200, 0.03, 0.11, 1.8), 0.7, 3)
    add("shoot_smg", shot(0.15, 0.8, 480, 0.028, 600, 7000, 0.018, 0.05, 1.6), 0.52, 3)
    add("shoot_shotgun", shot(0.6, 1.0, 170, 0.09, 110, 3800, 0.075, 0.24, 2.4, 0.7), 0.78, 3)
    add("shoot_minigun", shot(0.085, 0.7, 360, 0.02, 500, 6000, 0.013, 0.03, 1.5), 0.46, 3)
    d = 0.42
    add("katana", mix(F(ns(d), 2500, None) * hump(d, 0.12, 3.0) * 0.8,
                      (0.4 * sw(3100, 3080, d) + 0.3 * sw(4730, 4700, d) + 0.2 * sw(6250, 6200, d)) * ex(d, 0.11)),
        0.52, 2)
    # --- explosions / destruction
    d = 0.95
    add("explosion", np.tanh(2.5 * mix(F(ns(d), 40, 1400) * ex(d, 0.22), 1.2 * sw(110, 32, d) * ex(d, 0.28),
                                       0.6 * F(ns(0.05), 800, 6000) * ex(0.05, 0.012))), 0.8, 2)
    d = 1.7
    add("explosion_big", np.tanh(3.0 * mix(F(ns(d), 30, 1000) * ex(d, 0.42), 1.3 * sw(90, 24, d) * ex(d, 0.5),
                                           0.5 * F(ns(d), 300, 3500) * ex(d, 0.15),
                                           0.3 * F(ns(d), None, 200) * hump(d, 0.2))), 0.85)
    parts = [F(ns(0.08), 3000, None) * ex(0.08, 0.015)]
    for i in range(14):
        f = R.uniform(2200, 9000)
        dd = R.uniform(0.05, 0.25)
        parts.append(at(R.uniform(0, 0.25), sw(f, f * 0.98, dd) * ex(dd, dd / 4) * R.uniform(0.2, 0.6)))
    add("glass", mix(*parts), 0.55, 2)
    parts = [F(ns(0.6), 100, 2500) * ex(0.6, 0.15) * (0.4 + np.abs(F(ns(0.6), None, 60)) * 12)]
    for i in range(6):
        parts.append(at(R.uniform(0, 0.3), sw(R.uniform(90, 200), 50, 0.15) * ex(0.15, 0.04) * R.uniform(0.4, 1)))
    add("wall_break", np.tanh(1.5 * mix(*parts)), 0.75)
    d = 2.6
    roll = 0.35 + np.abs(F(ns(d), None, 5.0)) * 40.0
    roll = np.minimum(roll, 2.0)
    for nm_i in range(1):
        y = mix(1.2 * F(ns(d), 25, 160) * hump(d, 0.07) ** 1.3 * roll,
                0.7 * F(ns(d), 90, 500) * hump(d, 0.05) ** 2 * roll,
                0.5 * F(ns(0.35), 200, 3000) * ex(0.35, 0.07),
                0.6 * sw(70, 30, d) * hump(d, 0.1) ** 2)
    add("thunder", np.tanh(2.5 * y / (np.max(np.abs(y)) or 1.0)), 0.8, 3)
    # --- doors
    d = 0.36
    add("door_open", mix(F(ns(d), 1500, 6000) * hump(d, 0.15, 1.5) * 0.6, 0.5 * sw(180, 420, d) * hump(d, 0.3)), 0.38)
    b = F(sw(140, 140, 0.09, "sq"), None, 1800) * _env(int(0.09 * SR), 0.004, 0.02)
    add("door_locked", mix(b, at(0.13, b)), 0.42)
    d = 0.32
    add("door_bash", mix(sw(130, 45, d) * ex(d, 0.06), 0.6 * F(ns(d), 150, 2500) * ex(d, 0.04),
                         0.25 * sw(830, 800, d) * ex(d, 0.03)), 0.75, 2)
    # --- pickups / status
    add("pickup", seq([(0, 81, 0.06), (0.07, 88, 0.08)], "sin", 0.07), 0.45, 2)
    add("credits", mix(seq([(0, 91, 0.05), (0.06, 96, 0.14)], "sq", 0.08) * 0.35,
                       bells([(0, 91), (0.06, 96)], 1.0, 0.3, 0.09)), 0.4, 2)
    add("heal", seq([(0, 72, 0.09), (0.09, 76, 0.09), (0.18, 79, 0.09), (0.27, 84, 0.2)], "sin", 0.16), 0.45)
    d = 0.2
    add("hurt", F(mix(sw(330, 140, d, "saw") * ex(d, 0.06), 0.6 * F(ns(d), 300, 3000) * ex(d, 0.03)), None, 3500),
        0.6, 3)
    d = 0.85
    add("death", F(mix(sw(420, 55, d, "saw") * hump(d, 0.05) * (0.7 + 0.3 * sw(11, 7, d)),
                       0.5 * sw(210, 28, d, "sq") * hump(d, 0.05), 0.3 * F(ns(d), 200, 2000) * ex(d, 0.1)),
                   None, 3000), 0.65)
    d = 0.36
    add("npc_death", mix(sw(310, 90, d, "tri") * ex(d, 0.1), 0.6 * F(ns(d), 150, 1500) * ex(d, 0.05)), 0.5, 2)
    d = 0.62
    y = sw(700, 60, d, "sq") * (0.6 + 0.4 * sw(60, 18, d, "sq")) * hump(d, 0.03)
    y = np.repeat(y[::6], 6)[:int(d * SR)]  # bit of sample-rate crush
    add("robot_death", F(mix(y, 0.5 * F(ns(d), 1000, 6000) * (sw(33, 12, d, "sq") > 0) * ex(d, 0.25)), 80, 6000),
        0.58)
    a1 = F(sw(880, 880, 0.15, "sq"), None, 3500) * _env(int(0.15 * SR), 0.005, 0.02)
    a2 = F(sw(659, 659, 0.15, "sq"), None, 3500) * _env(int(0.15 * SR), 0.005, 0.02)
    add("alarm", mix(a1, at(0.16, a2), at(0.32, a1), at(0.48, a2)), 0.42)
    add("hack_tick", sw(1800, 1700, 0.035) * ex(0.035, 0.01), 0.3, 3)
    add("hack_done", F(seq([(0, 76, 0.07), (0.07, 80, 0.07), (0.14, 83, 0.07), (0.21, 88, 0.2)], "sq", 0.12),
                       None, 5000), 0.42)
    # --- abilities
    d = 0.26
    add("ability_dash", mix(F(ns(d), 500, 6000) * hump(d, 0.6, 2.0), 0.5 * sw(200, 900, d) * hump(d, 0.6, 2.0)), 0.5)
    d = 0.55
    add("ability_cloak", mix(sw(1400, 280, d) * (0.6 + 0.4 * sw(18, 40, d)) * hump(d, 0.1),
                             0.4 * F(ns(d), 3000, None) * hump(d, 0.2, 2.0),
                             0.4 * sw(2100, 420, d) * hump(d, 0.1)), 0.4)
    d = 0.5
    add("ability_charge", F(mix(sw(70, 520, d, "saw") * np.linspace(0.15, 1.0, int(d * SR)) ** 2,
                                at(0.42, sw(200, 50, 0.2) * ex(0.2, 0.05) * 1.5),
                                at(0.42, F(ns(0.2), 200, 4000) * ex(0.2, 0.04))), None, 4500), 0.62)
    add("ability_heal", mix(bells([(0, 72), (0.08, 79), (0.16, 84), (0.24, 88)], 1.0, 0.6, 0.2),
                            0.4 * sw(400, 1200, 0.45) * hump(0.45, 0.6, 2.0)), 0.45)
    add("ability_grenade", mix(sw(2400, 2300, 0.02) * ex(0.02, 0.005),
                               at(0.05, F(ns(0.22), 400, 3500) * hump(0.22, 0.4, 2.0))), 0.45)
    add("ability_gift", bells([(0, 84), (0.06, 88), (0.12, 91), (0.18, 96), (0.26, 100), (0.34, 103)], 1.0, 0.5,
                              0.14), 0.45)
    add("revive", mix(seq([(0, 60, 0.6), (0.0, 64, 0.6), (0.12, 67, 0.5), (0.24, 72, 0.4), (0.36, 76, 0.35)],
                          "tri", 0.3), 0.4 * sw(250, 1000, 0.6) * hump(0.6, 0.7, 2.0)), 0.5)
    add("downed", F(seq([(0, 67, 0.16), (0.17, 63, 0.16), (0.34, 60, 0.3)], "saw", 0.18), None, 2500), 0.55)
    # --- UI
    add("ui_move", sw(1250, 1150, 0.04) * ex(0.04, 0.012), 0.25)
    add("ui_select", seq([(0, 84, 0.04), (0.045, 91, 0.07)], "tri", 0.05, 0.06), 0.35)
    add("ui_back", seq([(0, 84, 0.04), (0.045, 77, 0.07)], "tri", 0.05, 0.06), 0.3)
    add("mission_done", mix(F(seq([(0, 72, 0.1), (0.1, 76, 0.1), (0.2, 79, 0.1), (0.3, 84, 0.45)], "sq", 0.25),
                              None, 5000) * 0.5, bells([(0, 84), (0.1, 88), (0.2, 91), (0.3, 96)], 1.0, 0.7, 0.2)),
        0.5)
    add("level_done", mix(F(seq([(0, 67, 0.12), (0.12, 72, 0.12), (0.24, 76, 0.12), (0.36, 79, 0.24),
                                 (0.6, 76, 0.12), (0.72, 79, 0.12), (0.84, 84, 0.7),
                                 (0.84, 76, 0.7), (0.84, 72, 0.7)], "sq", 0.35, 0.2), None, 5000) * 0.5,
                          bells([(0, 79), (0.12, 84), (0.24, 88), (0.36, 91), (0.84, 96), (0.96, 100)], 1.0, 0.8,
                                0.25)), 0.5)
    add("buy", mix(bells([(0, 95), (0.09, 100)], 1.0, 0.35, 0.1), 0.3 * F(ns(0.03), 3000, None) * ex(0.03, 0.008)),
        0.45)
    b = F(sw(110, 100, 0.09, "saw"), None, 1500) * _env(int(0.09 * SR), 0.004, 0.02)
    add("deny", mix(b, at(0.11, b)), 0.4)
    add("powerup", mix(F(seq([(i * 0.05, 60 + k, 0.05) for i, k in enumerate((0, 4, 7, 12, 16, 19, 24))], "sq",
                             0.1), None, 5000) * 0.6, 0.5 * sw(300, 1600, 0.4) * hump(0.4, 0.7, 2.0)), 0.5)
    # --- boss
    d = 1.3
    y = sw(85, 48, d, "saw") * (1.0 + 0.5 * sw(27, 19, d)) + 0.5 * F(ns(d), 200, 1500)
    add("boss_roar", np.tanh(3.0 * (F(y, 250, 1400) + 0.6 * F(y, None, 200)) * hump(d, 0.15)), 0.8)
    d = 0.5
    add("boss_stomp", np.tanh(2.0 * mix(sw(85, 28, d) * ex(d, 0.12), 0.5 * F(ns(d), 40, 900) * ex(d, 0.07))), 0.8)
    # --- jingle bells sting (E E E | E E E | E G C D | E)
    u = 0.125
    mel = [(0, 76, 1), (1, 76, 1), (2, 76, 2), (4, 76, 1), (5, 76, 1), (6, 76, 2), (8, 76, 1), (9, 79, 1),
           (10, 72, 1.5), (11.5, 74, 0.5), (12, 76, 4)]
    lead = F(seq(mel, "sq", 0.16, 0.1, u), None, 5000)
    sp = bells([(st, m + 12) for (st, m, _) in mel], u, 0.5, 0.12)
    bs = seq([(0, 48, 4), (4, 48, 4), (8, 48, 2), (10, 55, 2), (12, 48, 4)], "tri", 0.3, 0.1, u)
    sl = (np.sin(TAU * 5200 * _tt(0.08)) + 0.7 * np.sin(TAU * 6900 * _tt(0.08)) + 0.6 * F(ns(0.08), 5000, None)) \
        * ex(0.08, 0.02)
    sls = mix(*[at(i * u, sl * (0.5 if i % 2 else 0.9)) for i in range(16)])
    add("jingle", mix(0.5 * lead, 0.9 * sp, 0.6 * bs, 0.25 * sls), 0.5)
    # --- warm church / sleigh bell
    t = _tt(2.4)
    f = 523.25
    y = np.zeros(len(t))
    for (r, a, tau) in ((0.5, 0.5, 1.1), (1.0, 1.0, 0.8), (1.2, 0.45, 0.55), (1.5, 0.3, 0.45), (2.0, 0.45, 0.4),
                        (2.5, 0.18, 0.25), (3.0, 0.22, 0.2), (4.2, 0.1, 0.12)):
        y += a * np.sin(TAU * f * r * t) * np.exp(-t / tau)
    y[:len(_tt(0.02))] += 0.3 * F(ns(0.02), 2000, 8000) * ex(0.02, 0.004)
    add("bell", y, 0.5)
    # --- hope: warm major swell (G -> D) with bells
    hp = mix(0.25 * chord((55, 59, 62, 69), 1.9, 0.9, 0.7),
             at(1.3, 0.25 * chord((50, 57, 62, 66, 69), 2.5, 0.5, 1.5, 2400.0)),
             at(1.3, 0.6 * np.sin(TAU * 73.42 * _tt(2.5)) * _env(int(2.5 * SR), 0.4, 1.5)),
             at(1.3, 0.55 * bells([(0, 78), (0.2, 81), (0.4, 86), (0.65, 90), (0.9, 93)], 1.0, 1.4, 0.4)))
    add("hope", hp, 0.5)
    # --- misc
    d = 0.13
    add("step_snow", F(ns(d), 350, 2800) * hump(d, 0.25) * (0.3 + np.abs(F(ns(d), None, 120)) * 6), 0.2, 3)
    add("empty_click", mix(F(ns(0.02), 2500, None) * ex(0.02, 0.004), 0.5 * sw(2600, 2400, 0.025) * ex(0.025, 0.006),
                           at(0.03, 0.4 * sw(1500, 1400, 0.02) * ex(0.02, 0.005))), 0.35)
    d = 0.8
    crk = F(ns(d), 2000, None) * (R.uniform(0, 1, int(d * SR)) > 0.93) * ex(d, 0.3)
    add("emp", F(mix(sw(3000, 60, d, "saw") * ex(d, 0.25) * (0.5 + 0.5 * sw(55, 35, d, "sq")),
                     0.8 * sw(120, 40, d) * ex(d, 0.2), 1.5 * crk), 40, 7000), 0.65)
    add("alert", F(seq([(0, 87, 0.05), (0.06, 92, 0.16)], "sq", 0.09, 0.08), None, 6000), 0.55)
    d = 0.6
    parts = [0.5 * F(ns(d), 5000, None) * hump(d, 0.1, 2.0), 0.3 * sw(1800, 400, d) * ex(d, 0.2)]
    for i in range(10):
        f = R.uniform(3000, 8000)
        parts.append(at(i * 0.035, 0.4 * sw(f, f * 0.7, 0.2) * ex(0.2, 0.05)))
    add("freeze", mix(*parts), 0.45)
    d = 0.045
    add("speech_blip", F(sw(520, 500, d, "sq"), None, 3000) * _env(int(d * SR), 0.004, 0.012), 0.22, 3)

    out = {}
    for name, (y, peak, var) in S.items():
        y = np.nan_to_num(np.asarray(y, dtype=np.float64))
        n = len(y)
        y = y * _env(n, 0.0006, 0.008)
        y = _peak_to(y, peak)
        vs = []
        rates = {1: (1.0,), 2: (0.96, 1.05), 3: (0.94, 1.0, 1.07)}[var]
        for r in rates:
            if r == 1.0:
                vs.append(y)
            else:
                vs.append(np.interp(np.arange(0, n - 1, r), np.arange(n), y))
        out[name] = vs
    return out


# ----------------------------------------------------------------------------
# Ambience loops (10 s, circular DSP -> seamless)
# ----------------------------------------------------------------------------
_AMB_N = 441000


def _amb_finish(l, r, rms=0.07):
    st = np.stack([l, r], axis=1)
    st -= np.mean(st, axis=0)
    st *= rms / (_rms(st) or 1.0)
    return np.tanh(st * 2.0) / 2.0


def _amb_wind():
    rng = np.random.default_rng(71)
    n = _AMB_N
    t = np.arange(n) / n
    p1, p2 = rng.uniform(), rng.uniform()
    out = []
    for c in range(2):
        a = _rms_to(_cfilt(rng.uniform(-1, 1, n), 150, 600, 1), 1.0)
        b = _rms_to(_cfilt(rng.uniform(-1, 1, n), 500, 1400, 2), 1.0)
        ea = 0.6 + 0.4 * np.sin(TAU * (t + p1 + 0.03 * c))
        eb = (0.5 + 0.5 * np.sin(TAU * (2 * t + p2 + 0.04 * c))) ** 2
        out.append(a * ea + 0.45 * b * eb)
    return _amb_finish(out[0], out[1], 0.06)


def _amb_storm():
    rng = np.random.default_rng(72)
    n = _AMB_N
    t = np.arange(n) / n
    ph = rng.uniform(0, 1, 6)
    out = []
    for c in range(2):
        y = _rms_to(_cfilt(rng.uniform(-1, 1, n), 90, 700, 1), 1.0) * (0.65 + 0.35 * np.sin(TAU * (t + ph[0])))
        for i, (fc, bw, cyc) in enumerate(((260, 60, 2), (430, 55, 3), (700, 80, 5), (1150, 120, 4))):
            band = _rms_to(_cband(rng.uniform(-1, 1, n), fc, bw), 1.0)
            e = (0.5 + 0.5 * np.sin(TAU * (cyc * t + ph[i + 1] + 0.02 * c))) ** 3
            y += band * e * (0.9, 0.8, 0.6, 0.35)[i]
        out.append(y)
    return _amb_finish(out[0], out[1], 0.075)


def _amb_rain():
    rng = np.random.default_rng(73)
    n = _AMB_N
    k = int(0.008 * SR)
    out = []
    for c in range(2):
        hiss = _rms_to(_cfilt(rng.uniform(-1, 1, n), 1200, 9000, 1), 1.0)
        imp = (rng.uniform(0, 1, n) > 0.9985) * rng.uniform(0.3, 1.0, n) ** 2
        kern = rng.uniform(-1, 1, k) * np.exp(-np.arange(k) / (0.002 * SR))
        drops = _rms_to(_cfilt(_cconv(imp, kern), 1500, 7000, 1), 1.0)
        low = _rms_to(_cfilt(rng.uniform(-1, 1, n), 200, 800, 1), 1.0)
        out.append(hiss + 0.8 * drops + 0.35 * low)
    return _amb_finish(out[0], out[1], 0.06)


def _amb_fire():
    rng = np.random.default_rng(74)
    n = _AMB_N
    out = []
    for c in range(2):
        flut = _cfilt(rng.uniform(-1, 1, n), None, 8, 1)
        flut = flut / (np.max(np.abs(flut)) or 1.0)
        base = _rms_to(_cfilt(rng.uniform(-1, 1, n), 60, 450, 1), 1.0) * (0.7 + 0.3 * flut)
        k = int(0.004 * SR)
        imp = (rng.uniform(0, 1, n) > 1.0 - 10.0 / SR) * rng.uniform(0.2, 1.0, n) ** 3
        kern = rng.uniform(-1, 1, k) * np.exp(-np.arange(k) / (0.0008 * SR))
        crack = _cfilt(_cconv(imp, kern), 900, 7000, 1)
        k2 = int(0.03 * SR)
        imp2 = (rng.uniform(0, 1, n) > 1.0 - 2.5 / SR) * rng.uniform(0.4, 1.0, n) ** 2
        kern2 = rng.uniform(-1, 1, k2) * np.exp(-np.arange(k2) / (0.006 * SR))
        pops = _cfilt(_cconv(imp2, kern2), 300, 2500, 1)
        out.append(base + 4.0 * _rms_to(crack, 1.0) * 0.12 + 3.0 * _rms_to(pops, 1.0) * 0.1)
    return _amb_finish(out[0], out[1], 0.06)


# ----------------------------------------------------------------------------
# District soundscape: beds (20 s), positional loops (10 s), environment one-shots.
# Quiet layers that sit under the soundtrack; all loops circular -> seamless.
# ----------------------------------------------------------------------------
_BED_N = 2 * _AMB_N


def _cput(buf, pos, snd, gain=1.0):
    """Add a short sound into a loop buffer with wrap-around."""
    n = len(buf)
    m = min(len(snd), n)
    idx = (int(pos) + np.arange(m)) % n
    buf[idx] += snd[:m] * gain


def _cput2(ev, pos, snd, gain=1.0, pan=0.5):
    _cput(ev[0], pos, snd, gain * (1.0 - pan) * 1.4)
    _cput(ev[1], pos, snd, gain * pan * 1.4)


def _rkern(rng, rt, hi):
    k = int(rt * SR)
    kern = rng.uniform(-1, 1, k) * np.exp(-np.arange(k) / (rt * SR / 6.9))
    kern = _filt(kern, 250, hi, 1)
    return kern / (float(np.sqrt(np.sum(kern * kern))) or 1.0)


def _crev(x, rng, rt=1.2, wet=0.5, hi=3000.0):
    """Circular 'far away' reverb for loop buffers."""
    return x + wet * _cconv(x, _rkern(rng, rt, hi))


def _nz(rng, n, lo=None, hi=None, order=1):
    return _rms_to(_cfilt(rng.uniform(-1, 1, n), lo, hi, order), 1.0)


def _cslow(rng, n, rate, lo=0.0, hi=1.0):
    """Seamless slow random control curve ('rate' points per second, linear segments)."""
    m = max(2, int(n / float(SR) * rate))
    v = rng.uniform(lo, hi, m)
    return np.interp(np.arange(n) * (m / float(n)), np.arange(m + 1), np.append(v, v[0]))


def _cgauss(n, centre, width):
    """Seamless gaussian bump; centre and width as fractions of the loop."""
    d = ((np.arange(n) / float(n) - centre + 0.5) % 1.0) - 0.5
    return np.exp(-(d / width) ** 2)


def _blip(f0, f1, d, tau):
    t = _tt(d)
    ph = np.cumsum(f0 * (f1 / f0) ** (t / d)) / SR
    return np.sin(TAU * ph) * np.exp(-t / tau) * _env(len(t), 0.002, 0.01)


def _mbox(f, d=1.2, tau=0.35):
    """Music-box / chime tone."""
    t = _tt(d)
    y = np.sin(TAU * f * t + 1.2 * np.exp(-t / 0.05) * np.sin(TAU * f * 4.07 * t))
    y += 0.3 * np.sin(TAU * f * 2.0 * t) * np.exp(-t / (tau * 0.5))
    return y * np.exp(-t / tau) * _env(len(t), 0.001, 0.02)


def _harm(ph, k=6, p=1.0):
    y = np.zeros(len(ph))
    for i in range(1, k + 1):
        y += np.sin(TAU * i * ph) / i ** p
    return y


def _bark(rng, f=470.0):
    d = 0.17
    t = _tt(d)
    fr = f * (1.25 - 0.55 * t / d) * (1.0 + 0.04 * np.sin(TAU * 45 * t))
    ph = np.cumsum(fr) / SR
    y = 2.0 * (ph % 1.0) - 1.0 + 0.5 * rng.uniform(-1, 1, len(t))
    x = t / d
    return _filt(y, 450, 1500, 2) * np.minimum(x / 0.1, 1.0) * (1.0 - x) ** 1.5


def _creak(rng):
    d = rng.uniform(0.7, 1.3)
    t = _tt(d)
    f0 = rng.uniform(150, 300)
    ph = np.cumsum(f0 * (1.0 + 0.22 * (t / d) ** 2)) / SR
    slip = ((t * rng.uniform(20, 36)) % 1.0) ** 2
    x = t / d
    return _filt(_harm(ph, 7, 0.8) * slip, 220, 2200, 1) * np.minimum(x / 0.3, 1.0) * np.minimum((1 - x) / 0.4, 1.0)


def _clink(rng, d=0.07):
    t = _tt(d)
    y = np.zeros(len(t))
    for f in rng.uniform(1800, 5200, 3):
        y += np.sin(TAU * f * t)
    return (y + rng.uniform(-1, 1, len(t))) * np.exp(-t / 0.012)


def _amb_city_low():
    """Unterstadt: distant traffic rumble, power hum, dripping pipes, a dog far away."""
    rng = np.random.default_rng(81)
    n = _BED_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    hum = (np.sin(TAU * 50 * D * t) + 0.6 * np.sin(TAU * 100 * D * t + 1.0) + 0.25 * np.sin(TAU * 150 * D * t + 2.0)) \
        * (0.8 + 0.2 * np.sin(TAU * 3 * t))
    ev = [np.zeros(n), np.zeros(n)]
    for _ in range(17):
        f = rng.uniform(900, 2400)
        dr = _blip(f, f * 0.82, 0.09, 0.018) * rng.uniform(0.4, 1.0)
        if rng.uniform() < 0.35:
            dr = np.concatenate([dr, np.zeros(int(rng.uniform(0.09, 0.16) * SR)), 0.6 * _blip(f * 1.3, f * 1.1, 0.07, 0.014)])
        _cput2(ev, rng.uniform(0, n), dr, 3.2, rng.uniform(0.15, 0.85))
    far = [np.zeros(n), np.zeros(n)]
    for (sec, g) in ((6.3, 1.0), (6.62, 0.8), (7.3, 0.9)):
        _cput2(far, sec * SR, _bark(rng), 2.2 * g, 0.72)
    out = []
    for c in range(2):
        rum = _nz(rng, n, 30, 120, 2) * (0.7 + 0.3 * np.sin(TAU * (t + 0.2 + 0.05 * c)))
        wash = _nz(rng, n, 150, 520, 1) * (0.4 + 0.3 * _cslow(rng, n, 0.25))
        car = _nz(rng, n, 70, 360, 1) * (0.9 * _cgauss(n, 0.22 + 0.01 * c, 0.07) + 0.7 * _cgauss(n, 0.71 - 0.01 * c, 0.09))
        e = _crev(ev[c], rng, 1.1, 0.5, 3500.0)
        dg = _crev(_cfilt(far[c], None, 1200, 1), rng, 1.4, 1.2, 1500.0)
        out.append(0.75 * rum + wash + 0.8 * car + 0.13 * hum + e + dg)
    return _amb_finish(out[0], out[1], 0.04)


def _amb_market():
    """Neon-Basar: murmuring crowd, sizzling food stalls, a tinny radio, neon buzz."""
    rng = np.random.default_rng(82)
    n = _BED_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    # tinny radio melody (A minor pentatonic, 64 eighth steps)
    pa = [(0, 69, 2), (2, 72, 1), (3, 74, 1), (4, 76, 3), (7, 74, 1), (8, 72, 2), (10, 69, 2), (12, 67, 3), (15, 69, 1),
          (16, 72, 2), (18, 74, 2), (20, 76, 2), (22, 79, 2)]
    mel = pa + [(24, 76, 4), (28, 74, 2), (30, 72, 2)] + [(s + 32, m, l) for (s, m, l) in pa] \
        + [(56, 81, 3), (59, 79, 1), (60, 76, 4)]
    radio = np.zeros(n)
    st = n / 64.0
    for (s, m, l) in mel:
        k = int(l * st * 0.95)
        tt = np.arange(k) / float(SR)
        fq = _mtof(m) * (1.0 + 0.004 * np.sin(TAU * 5.5 * tt))
        ph = np.cumsum(fq) / SR
        _cput(radio, s * st, (np.sign(np.sin(TAU * ph)) * 0.6 + np.sin(TAU * ph)) * np.exp(-tt / 0.35) * _env(k, 0.01, 0.03))
    radio = _rms_to(_cfilt(radio, 750, 2500, 2), 1.0) * (0.8 + 0.2 * _cslow(rng, n, 3.0))
    buzz = np.zeros(n)
    for k in range(2, 14):
        buzz += np.sin(TAU * 100 * k * D * t + rng.uniform(0, TAU)) / k ** 0.6
    buzz = _rms_to(buzz, 1.0) * (0.75 + 0.25 * (_cslow(rng, n, 11.0) > 0.2))
    out = []
    for c in range(2):
        mur = np.zeros(n)
        for v in range(6):
            fc = rng.uniform(280, 900)
            h = np.exp(-((f - fc) / 110.0) ** 2) + 0.5 * np.exp(-((f - fc * 2.6) / 170.0) ** 2)
            voice = np.fft.irfft(np.fft.rfft(rng.uniform(-1, 1, n)) * h, n)
            syl = _cslow(rng, n, rng.uniform(5.0, 8.0)) ** 2 * np.clip(_cslow(rng, n, 0.5) * 1.7 - 0.3, 0.0, 1.0)
            mur += _rms_to(voice, 1.0) * syl
        mur = _rms_to(mur, 1.0)
        siz = _nz(rng, n, 3500, 9000, 1) * (0.4 + 0.6 * _cslow(rng, n, 0.3)) * (0.55 + 0.45 * _cslow(rng, n, 40.0))
        low = _nz(rng, n, 80, 300, 1)
        out.append(mur + 0.3 * low + 0.22 * siz + radio * (0.5 if c == 0 else 0.22) + buzz * (0.05 if c == 0 else 0.09))
    return _amb_finish(out[0], out[1], 0.045)


def _amb_harbor():
    """Frosthafen: water lapping against ice, creaking metal, a chain rattling far away."""
    rng = np.random.default_rng(83)
    n = _BED_N
    t = np.arange(n) / float(n)
    ev = [np.zeros(n), np.zeros(n)]
    for sec in (3.1, 9.4, 15.8):
        _cput2(ev, sec * SR, _creak(rng), 2.4, rng.uniform(0.2, 0.8))
    for sec in (6.0, 13.2):
        pan = rng.uniform(0.25, 0.75)
        for _ in range(int(rng.integers(14, 22))):
            _cput2(ev, (sec + rng.uniform(0, 1.3) ** 1.3) * SR, _clink(rng), rng.uniform(0.3, 1.0), pan)
    p = rng.uniform(0, 1, 4)
    out = []
    for c in range(2):
        e1 = (0.5 + 0.5 * np.sin(TAU * (6 * t + p[0] + 0.04 * c))) ** 3 * (0.55 + 0.45 * _cslow(rng, n, 0.3))
        e2 = (0.5 + 0.5 * np.sin(TAU * (8 * t + p[1] - 0.03 * c))) ** 4
        env = e1 + 0.5 * e2
        water = _nz(rng, n, 180, 1100, 1) * (0.22 + env)
        foam = _nz(rng, n, 1800, 5000, 1) * np.roll(env, int(0.18 * SR)) ** 2
        swell = _nz(rng, n, 35, 110, 2) * (0.6 + 0.4 * np.sin(TAU * (3 * t + p[2])))
        e = _crev(_cfilt(ev[c], None, 4000, 1), rng, 1.6, 0.8, 3000.0)
        out.append(water + 0.3 * foam + 0.5 * swell + e)
    return _amb_finish(out[0], out[1], 0.04)


def _amb_corp():
    """Konzernviertel: sterile ventilation, soft data chirps, elevator dings down the hall."""
    rng = np.random.default_rng(84)
    n = _BED_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    hum = np.sin(TAU * 120 * D * t) + 0.5 * np.sin(TAU * 240 * D * t + 0.7) + 0.3 * np.sin(TAU * 60 * D * t + 1.9)
    whine = np.sin(TAU * 3100 * D * t) + np.sin(TAU * 3107 * D * t)
    ev = [np.zeros(n), np.zeros(n)]
    tones = (1760.0, 2093.0, 2637.0, 3136.0, 3520.0)
    for _ in range(6):
        pos = rng.uniform(0, n)
        pan = rng.uniform(0.15, 0.85)
        gap = rng.uniform(0.06, 0.09)
        for i in range(int(rng.integers(3, 7))):
            fq = tones[int(rng.integers(0, len(tones)))]
            bl = np.sin(TAU * fq * _tt(0.035)) * _env(int(0.035 * SR), 0.004, 0.012)
            _cput2(ev, pos + i * gap * SR, bl, 1.7, pan)
    ding = [np.zeros(n), np.zeros(n)]
    _cput2(ding, 6.2 * SR, _mbox(1318.5, 2.2, 0.6), 2.0, 0.3)
    _cput2(ding, 15.5 * SR, _mbox(1046.5, 2.2, 0.6), 1.8, 0.68)
    out = []
    for c in range(2):
        vent = _nz(rng, n, 70, 420, 1) * (0.9 + 0.1 * _cslow(rng, n, 0.2))
        air = _nz(rng, n, 1500, 5000, 1)
        e = _crev(ev[c], rng, 0.7, 0.5, 5000.0)
        dg = _crev(_cfilt(ding[c], None, 2600, 1), rng, 1.8, 1.0, 2600.0)
        out.append(vent + 0.12 * air + 0.17 * hum + 0.012 * whine + e + dg)
    return _amb_finish(out[0], out[1], 0.035)


def _amb_factory():
    """Nordpol-Tower: conveyor rumble, pneumatic hiss, rhythmic clacking, a broken music box."""
    rng = np.random.default_rng(85)
    n = _BED_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    motor = np.sin(TAU * 55 * D * t) + 0.6 * np.sin(TAU * 110 * D * t + 0.5) + 0.35 * np.sin(TAU * 165 * D * t + 1.3)
    ev = [np.zeros(n), np.zeros(n)]
    st = n / 40.0
    for i in range(40):
        d = 0.12
        tt = _tt(d)
        lowf = 140.0 if i % 2 == 0 else 105.0
        ck = _filt(rng.uniform(-1, 1, len(tt)), 700 if i % 2 == 0 else 500, 3200, 1) * np.exp(-tt / 0.02) * 2.0 \
            + 0.8 * np.sin(TAU * lowf * tt) * np.exp(-tt / 0.04)
        _cput2(ev, i * st, ck, 1.5 if i % 2 == 0 else 1.1, 0.4 if i % 2 == 0 else 0.6)
        if i % 4 == 3:
            _cput2(ev, (i + 0.5) * st, ck, 0.5, 0.5)
    for i in (7, 17, 27, 37):
        d = 0.9
        tt = _tt(d)
        hs = _filt(rng.uniform(-1, 1, len(tt)), 2500, None, 1) * np.minimum(tt / 0.01, 1.0) * np.exp(-tt / 0.22)
        _cput2(ev, (i + 0.5) * st, hs, 1.6, rng.uniform(0.25, 0.75))
    box = [np.zeros(n), np.zeros(n)]
    for (sec, notes, pan) in ((2.0, ((0.0, 79), (0.9, 81), (1.2, 79), (1.8, 76)), 0.3),
                              (11.6, ((0.0, 79), (1.0, 81), (1.4, 79), (2.15, 75), (3.2, 63)), 0.7)):
        for (dt_, m) in notes:
            fq = _mtof(m + 12) * 2.0 ** (rng.uniform(-38, 38) / 1200.0)
            _cput2(box, (sec + dt_) * SR, _mbox(fq, 1.6, 0.4) + 0.3 * _mbox(fq * 0.497, 1.6, 0.5), 1.7, pan)
    out = []
    for c in range(2):
        rum = _nz(rng, n, 40, 220, 2) * (0.75 + 0.25 * np.sin(TAU * (160 * t + 0.1 * c)))
        belt = _nz(rng, n, 300, 1200, 1) * (0.36 + 0.14 * np.sin(TAU * (80 * t + 0.3 * c)))
        e = _crev(ev[c], rng, 0.9, 0.35, 4000.0)
        bx = _crev(box[c], rng, 2.0, 0.9, 4500.0)
        out.append(rum + belt + 0.22 * motor + e + bx)
    return _amb_finish(out[0], out[1], 0.045)


def _amb_neon():
    """Positional: neon tube buzz with flicker."""
    rng = np.random.default_rng(86)
    n = _AMB_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    buzz = np.zeros(n)
    for k in range(1, 16):
        buzz += np.sin(TAU * 100 * k * D * t + rng.uniform(0, TAU)) * (0.25 if k == 1 else 1.0 / k ** 0.5)
    buzz = _rms_to(buzz, 1.0)
    gate = 0.5 + 0.5 * np.sin(TAU * 100 * D * t)
    out = []
    for c in range(2):
        flick = _cfilt(np.where(_cslow(rng, n, 9.0) > 0.17, 1.0, 0.2), None, 250, 1)
        fizz = _nz(rng, n, 2500, 7500, 1) * gate ** 2
        out.append((buzz + 0.55 * fizz) * flick * (0.85 + 0.15 * _cslow(rng, n, 0.4)))
    return _amb_finish(out[0], out[1], 0.05)


def _amb_machine():
    """Positional: generator / server hum with fans."""
    rng = np.random.default_rng(87)
    n = _AMB_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    throb = np.sin(TAU * 60 * D * t) + 0.7 * np.sin(TAU * 61 * D * t) + 0.5 * np.sin(TAU * 120 * D * t + 0.4) \
        + 0.3 * np.sin(TAU * 180.5 * D * t + 1.1) + 0.2 * np.sin(TAU * 241 * D * t + 2.0)
    whine = np.sin(TAU * 2210 * D * t) + np.sin(TAU * 2216 * D * t)
    out = []
    for c in range(2):
        fan = _nz(rng, n, 250, 1400, 1) * (0.85 + 0.15 * np.sin(TAU * (230 * t + 0.25 * c)))
        out.append(0.8 * throb + 0.75 * fan + 0.03 * whine)
    return _amb_finish(out[0], out[1], 0.05)


def _amb_indoor():
    """Muffled room tone for interiors."""
    rng = np.random.default_rng(88)
    n = _AMB_N
    D = n / float(SR)
    t = np.arange(n) / float(n)
    hum = np.sin(TAU * 50 * D * t) + 0.35 * np.sin(TAU * 100 * D * t + 0.8)
    out = []
    for c in range(2):
        room = _nz(rng, n, 40, 200, 2) * (0.85 + 0.15 * _cslow(rng, n, 0.3))
        mid = _nz(rng, n, 200, 520, 1)
        air = _nz(rng, n, 500, 1100, 1)
        out.append(room + 0.6 * mid + 0.12 * air + 0.14 * hum)
    return _amb_finish(out[0], out[1], 0.03)


def _build_env_sfx():
    """Environment one-shots for the soundscape -> {name: [mono float arrays]}."""
    R = np.random.default_rng(2412)
    F = _filt

    def ns(d):
        return R.uniform(-1.0, 1.0, int(d * SR))

    def ex(d, tau):
        return np.exp(-_tt(d) / tau)

    def hump(d, a=0.3, p=1.0):
        x = np.linspace(0.0, 1.0, int(d * SR))
        return (np.minimum(x / a, 1.0) * np.minimum((1.0 - x) / (1.0 - a), 1.0)) ** p

    def mix(*ps):
        n = max(len(p) for p in ps)
        o = np.zeros(n)
        for p in ps:
            o[:len(p)] += p
        return o

    def at(sec, x):
        return np.concatenate([np.zeros(int(sec * SR)), x])

    def rev(x, rt=1.0, wet=0.5, hi=3000.0):
        kern = _rkern(R, rt, hi)
        m = _fastlen(len(x) + len(kern))
        y = wet * np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(kern, m), m)[:len(x) + len(kern)]
        y[:len(x)] += x
        return y

    S = {}

    # --- far siren: two-tone horn / slow wail, behind a few blocks
    d = 3.6
    t = _tt(d)
    fq = np.where((t % 1.2) < 0.6, 440.0, 587.0)
    a = F(_harm(np.cumsum(fq) / SR, 5), 300, 1400, 2) * hump(d, 0.4, 1.2)
    d = 4.0
    t = _tt(d)
    fq = 680.0 + 330.0 * np.sin(TAU * 0.5 * t - 1.3)
    b = F(_harm(np.cumsum(fq) / SR, 5), 300, 1500, 2) * hump(d, 0.45, 1.2)
    S["siren_far"] = ([rev(a, 1.5, 1.0, 1600.0), rev(b, 1.5, 1.0, 1600.0)], 0.22)
    # --- far dog
    a = mix(_bark(R), at(0.32, 0.8 * _bark(R)), at(0.95, 0.9 * _bark(R, 450.0)))
    b = mix(_bark(R, 370.0), at(0.4, 0.85 * _bark(R, 360.0)))
    S["dog_far"] = ([rev(F(a, None, 1300, 1), 1.0, 1.0, 1600.0), rev(F(b, None, 1100, 1), 1.0, 1.0, 1400.0)], 0.22)
    # --- foghorn: two long low notes
    d1, d2 = 1.8, 1.7
    a = _harm(98.0 * _tt(d1), 8) * _env(int(d1 * SR), 0.15, 0.45)
    b = _harm(73.4 * _tt(d2), 8) * _env(int(d2 * SR), 0.15, 0.6)
    S["foghorn"] = ([rev(F(mix(a, at(1.55, b)), 60, 600, 1), 1.6, 0.7, 1200.0)], 0.34)
    # --- metal clank (with a bounce)
    d = 0.9
    t = _tt(d)
    y = np.zeros(len(t))
    for i, r in enumerate((1.0, 2.32, 3.86, 5.3, 7.1)):
        y += np.sin(TAU * 380.0 * r * t + i) * np.exp(-t / (0.35 / (1.0 + 0.6 * i))) / (1.0 + 0.3 * i)
    y[:int(0.012 * SR)] += F(ns(0.012), 1500, None, 1) * ex(0.012, 0.004)
    S["metal_clank"] = ([rev(mix(y, at(0.14, 0.4 * y[:int(0.5 * SR)])), 0.9, 0.5, 3500.0)], 0.3, 3)
    # --- corporate PA chime
    y = mix(*[at(i * 0.45, _mbox(_mtof(m), 1.6, 0.55)) for i, m in enumerate((72, 76, 79, 84))])
    y = F(y, 350, 3200, 2)
    S["pa_chime"] = ([rev(mix(y, at(0.19, 0.3 * y)), 1.2, 0.5, 3000.0)], 0.28)
    # --- broken music box: Jingle Bells winding down, drifting flat
    steps = (1, 1, 2, 1, 1, 2, 1, 1, 1.5, 0.5, 3)
    notes = (88, 88, 88, 88, 88, 88, 88, 91, 84, 86, 88)
    parts = []
    pos = 0.0
    for i, (stp, m) in enumerate(zip(steps, notes)):
        x = i / float(len(notes) - 1)
        fq = _mtof(m) * 2.0 ** ((-150.0 * x * x + R.uniform(-14, 14)) / 1200.0)
        tone = _mbox(fq, 0.9, 0.22)
        tone[:int(0.004 * SR)] += 0.2 * F(ns(0.004), 3000, None, 1)
        parts.append(at(pos, tone))
        pos += stp * 0.17 * (1.0 + 0.9 * x * x)
    S["toy_jingle"] = ([rev(mix(*parts), 0.8, 0.35, 5000.0)], 0.26, 2)
    # --- drone flying past
    d = 3.0
    x = np.linspace(-1.0, 1.0, int(d * SR))
    ph = np.cumsum(172.0 * (1.0 - 0.07 * np.tanh(3.0 * x))) / SR
    y = (_harm(ph, 8) + 0.8 * _harm(ph * 1.035, 8)) * (0.6 + 0.4 * np.sin(TAU * 2.03 * ph))
    env = np.exp(-(x / 0.42) ** 2)
    S["drone_pass"] = ([(F(y, 180, 3200, 1) + 0.5 * F(ns(d), 600, 2500, 1) * env) * env], 0.26)
    # --- gulls
    calls = []
    for i, sec in enumerate((0.0, 0.42, 0.8, 1.15)):
        d = 0.3
        t = _tt(d)
        fq = 1450.0 + 700.0 * np.sin(np.pi * t / d) ** 0.7 * (1.0 - 0.45 * t / d)
        ph = np.cumsum(fq) / SR
        c = (np.sin(TAU * ph) + 0.5 * np.sin(TAU * 2 * ph) + 0.25 * np.sin(TAU * 3 * ph)) * hump(d, 0.2) \
            * (1.0 + 0.2 * np.sin(TAU * 30 * t))
        calls.append(at(sec, c * (1.0, 0.9, 0.7, 0.5)[i]))
    S["gull"] = ([rev(F(mix(*calls), 900, 4500, 1), 1.0, 0.6, 4000.0)], 0.2, 3)
    # --- wind gusts
    gs = []
    for d, fc in ((3.2, 520.0), (2.4, 680.0)):
        k = int(d * SR)
        body = _rms_to(F(ns(d), 180, 900, 1), 1.0) * hump(d, 0.4, 1.5)
        wh = _rms_to(_cband(R.uniform(-1, 1, k), fc, 50.0), 1.0) * hump(d, 0.5, 3.0)
        gs.append(body + 0.7 * wh)
    S["wind_gust"] = (gs, 0.34)
    # --- distant church bell, three strikes
    d = 3.0
    t = _tt(d)
    y = np.zeros(len(t))
    for (r, a, tau) in ((0.5, 0.5, 2.0), (1.0, 1.0, 1.5), (1.2, 0.45, 1.0), (1.5, 0.3, 0.85), (2.0, 0.45, 0.7),
                        (2.5, 0.18, 0.45), (3.0, 0.22, 0.35), (4.2, 0.1, 0.2)):
        y += a * np.sin(TAU * 261.63 * r * t) * np.exp(-t / tau)
    y *= _env(len(t), 0.004, 0.3)
    S["church_bell"] = ([rev(F(mix(y, at(1.5, 0.9 * y), at(3.0, 0.8 * y)), None, 2600, 1), 1.8, 0.5, 2600.0)], 0.4)
    # --- small warm cheer: a handful of voices, some clapping, one whistle
    voices = []
    for i in range(8):
        d = R.uniform(0.9, 1.6)
        k = int(d * SR)
        x = np.linspace(0.0, 1.0, k)
        f0 = R.uniform(125, 330)
        fq = f0 * (1.0 + 0.28 * np.sin(np.pi * np.minimum(x * 1.4, 1.0)) ** 2) * (1.0 + 0.012 * np.sin(TAU * 5.5 * x * d + i))
        src = _harm(np.cumsum(fq) / SR, 14)
        m = _fastlen(k + 512)
        fr = np.fft.rfftfreq(m, 1.0 / SR)
        f1 = R.uniform(560, 760)
        h = np.exp(-((fr - f1) / 110.0) ** 2) + 0.5 * np.exp(-((fr - f1 * 2.6) / 170.0) ** 2) \
            + 0.22 * np.exp(-((fr - 2600.0) / 220.0) ** 2)
        v = np.fft.irfft(np.fft.rfft(src, m) * h, m)[:k]
        voices.append(at(R.uniform(0.0, 0.45), _rms_to(v, 1.0) * hump(d, 0.12, 0.8)))
    claps = [at(sec, F(ns(0.03), 900, 3000, 1) * ex(0.03, 0.008) * (1.0 - sec / 2.8) * R.uniform(0.5, 1.0))
             for sec in R.uniform(0.15, 2.5, 24)]
    d = 0.55
    t = _tt(d)
    wh = np.sin(TAU * np.cumsum(1900.0 + 700.0 * np.sin(np.pi * t / d)) / SR) * hump(d, 0.3)
    y = mix(mix(*voices), 2.2 * mix(*claps), at(0.5, 0.35 * wh))
    S["crowd_cheer"] = ([rev(F(y, 150, 3800, 1), 0.8, 0.35, 3500.0)], 0.38)

    out = {}
    for name, spec in S.items():
        srcs, peak = spec[0], spec[1]
        var = spec[2] if len(spec) > 2 else 1
        vs = []
        for y in srcs:
            y = np.nan_to_num(np.asarray(y, dtype=np.float64))
            n = len(y)
            y = _peak_to(y * _env(n, 0.004, 0.05), peak)
            for r in {1: (1.0,), 2: (0.96, 1.05), 3: (0.94, 1.0, 1.07)}[var]:
                vs.append(y if r == 1.0 else np.interp(np.arange(0, n - 1, r), np.arange(n), y))
        out[name] = vs
    return out


# ----------------------------------------------------------------------------
# Music engine
# ----------------------------------------------------------------------------
def _i_pad(f, dur, rng):
    """Pad note at HALF sample rate (pads are low-passed anyway; upsampled in _Song.up)."""
    h = SR // 2
    n = int((dur + 0.9) * h)
    e = _env(n, min(0.45, dur * 0.35) * 0.5, 0.45)
    p = rng.uniform(0, 1, 4)
    l = (_saw(f * 0.9965, n, p[0], h) + _saw(f * 1.0045, n, p[1], h)) * e
    r = (_saw(f * 1.0030, n, p[2], h) + _saw(f * 0.9950, n, p[3], h)) * e
    return l, r


def _i_bass(f, dur):
    n = int((dur + 0.03) * SR)
    raw = _saw(f, n) + 0.6 * _saw(f * 1.006, n, 0.3)
    dark, brt = _dual_lp(raw, 260.0, 1500.0)
    t = np.arange(n) / SR
    y = dark + 0.7 * brt * np.exp(-t / 0.07) + 0.8 * np.sin(TAU * f * t)
    return y * _env(n, 0.004, 0.03)


def _i_sub(f, dur):
    n = int((dur + 0.4) * SR)
    t = np.arange(n) / SR
    y = np.sin(TAU * f * t) + 0.35 * np.sin(TAU * 2 * f * t) + 0.12 * np.sin(TAU * 3 * f * t)
    return y * _env(n, 0.08, 0.4)


def _i_pluck(f, dur=0.45):
    n = int(dur * SR)
    raw = _saw(f, n) + 0.5 * _pulse(f * 2.0, n, 0.3)
    dark, brt = _dual_lp(raw, 700.0, 5000.0)
    t = np.arange(n) / SR
    y = (0.5 * dark + brt * np.exp(-t / 0.05)) * np.exp(-t / (dur * 0.36))
    return y * _env(n, 0.002, 0.02)


def _i_lead(f, dur):
    n = int((dur + 0.12) * SR)
    raw = _saw(f * 0.997, n) + _saw(f * 1.004, n, 0.37) + 0.5 * _pulse(f * 0.5, n, 0.5)
    y = _filt(raw, None, 3600.0)
    return y * _env(n, 0.012, 0.12)


def _i_stab(f, dur=0.3):
    n = int(dur * SR)
    raw = _saw(f * 0.995, n) + _saw(f * 1.006, n, 0.4)
    y = _filt(raw, None, 3200.0)
    t = np.arange(n) / SR
    return y * np.exp(-t / 0.08) * _env(n, 0.002, 0.03)


def _i_bell(f, dur=2.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    mod = np.sin(TAU * f * 3.5 * t) * np.exp(-t / 0.35) * 2.0
    y = np.sin(TAU * f * t + mod) * np.exp(-t / (dur / 4.5)) + 0.25 * np.sin(TAU * 2 * f * t) * np.exp(-t / (dur / 9))
    return y * _env(n, 0.002, 0.05)


def _i_harp(f, dur=1.6):
    """Soft plucked string / kalimba-ish tone for the campfire."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = (np.sin(TAU * f * t) + 0.45 * np.sin(TAU * 2 * f * t) * np.exp(-t / 0.25)
         + 0.25 * np.sin(TAU * 3 * f * t) * np.exp(-t / 0.12) + 0.12 * np.sin(TAU * 4.02 * f * t) * np.exp(-t / 0.06))
    return y * np.exp(-t / (dur * 0.28)) * _env(n, 0.003, 0.05)


def _drumkit(rng):
    def ns(d):
        return rng.uniform(-1.0, 1.0, int(d * SR))

    k = {}
    t = _tt(0.34)
    f = 46.0 + 150.0 * np.exp(-t / 0.03)
    y = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-t / 0.12)
    y[:300] += 0.3 * rng.uniform(-1, 1, 300) * np.exp(-np.arange(300) / 60.0)
    k["kick"] = np.tanh(1.8 * y) * _env(len(t), 0.0005, 0.03)
    t = _tt(0.26)
    k["snare"] = _filt(ns(0.26), 900, 9000) * np.exp(-t / 0.06) + 0.6 * np.sin(TAU * 185 * t) * np.exp(-t / 0.04)
    t = _tt(0.3)
    ce = np.exp(-t / 0.09) * 0.6
    for o in (0.0, 0.011, 0.022):
        ce += np.where(t >= o, np.exp(-np.maximum(t - o, 0) / 0.006), 0.0) * 0.5
    k["clap"] = _filt(ns(0.3), 800, 6000) * ce
    t = _tt(0.06)
    k["hat"] = _filt(ns(0.06), 7000, None, 3) * np.exp(-t / 0.012)
    t = _tt(0.3)
    k["ohat"] = _filt(ns(0.3), 6500, None, 3) * np.exp(-t / 0.07)
    t = _tt(1.6)
    k["crash"] = _filt(ns(1.6), 3500, None, 2) * np.exp(-t / 0.45)
    for nm, f0, f1 in (("tomH", 230, 150), ("tomM", 170, 110), ("tomL", 125, 75)):
        t = _tt(0.3)
        fr = f1 + (f0 - f1) * np.exp(-t / 0.05)
        k[nm] = np.sin(TAU * np.cumsum(fr) / SR) * np.exp(-t / 0.09) * _env(len(t), 0.001, 0.02)
    t = _tt(0.16)
    k["sleigh"] = (np.sin(TAU * 5200 * t) + 0.7 * np.sin(TAU * 6800 * t) + 0.5 * np.sin(TAU * 8300 * t)
                   + 0.8 * _filt(ns(0.16), 5000, None)) * np.exp(-t / 0.035) * (0.6 + 0.4 * np.sin(TAU * 45 * t))
    t = _tt(0.05)
    k["rim"] = np.sin(TAU * 1700 * t) * np.exp(-t / 0.008) + 0.5 * _filt(ns(0.05), 2000, None) * np.exp(-t / 0.004)
    for nm in k:
        k[nm] = _peak_to(k[nm] * _env(len(k[nm]), 0.0003, 0.004), 1.0)
    return k


class _Song:
    def __init__(self, bpm, steps, seed=0):
        self.step = _nearsmooth(int(round(SR * 15.0 / bpm)))
        self.steps = steps
        self.n = self.step * steps
        self.sps = self.step / SR
        self.rng = np.random.default_rng(seed)
        self.cache = {}
        self.hpad = [np.zeros(self.n // 2), np.zeros(self.n // 2)]

    def up(self, ch, fc):
        return _cup(self.hpad[ch], self.n, None, fc)

    def buf(self):
        return np.zeros(self.n)

    def bufs(self, k):
        return [np.zeros(self.n) for _ in range(k)]

    def put(self, buf, pos, snd, gain=1.0):
        n = len(buf)
        p = int(round(pos * self.step * n / float(self.n))) % n
        m = len(snd)
        i = 0
        while i < m:
            k = min(m - i, n - p)
            if gain == 1.0:
                buf[p:p + k] += snd[i:i + k]
            else:
                buf[p:p + k] += snd[i:i + k] * gain
            i += k
            p = 0

    def note(self, fn, midi, *args):
        key = (fn.__name__, midi) + tuple(round(a, 4) for a in args)
        v = self.cache.get(key)
        if v is None:
            v = self.cache[key] = fn(_mtof(midi), *args)
        return v

    def pad(self, bl, br, pos, midi, steps):
        key = ("pad", midi, steps)
        v = self.cache.get(key)
        if v is None:
            v = self.cache[key] = _i_pad(_mtof(midi), steps * self.sps, self.rng)
        self.put(self.hpad[0], pos, v[0])
        self.put(self.hpad[1], pos, v[1])

    def hits(self, buf, snd, base, steps, gain=1.0):
        for p in steps:
            self.put(buf, base + p, snd, gain)

    def duck(self, positions, depth=0.6, tau=0.11):
        t = np.arange(int(0.5 * SR)) / SR
        shape = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / tau)
        d = self.buf()
        for p in positions:
            self.put(d, p, shape)
        return 1.0 - depth * np.minimum(d, 1.0)

    def wind(self, level=1.0):
        n = self.n
        t = np.arange(n) / n
        x = _cup(self.rng.uniform(-1, 1, n // 4), n, 180, 700, 1)
        return _rms_to(x, 1.0) * (0.55 + 0.45 * np.sin(TAU * (2 * t + self.rng.uniform()))) * level


class _Mix:
    def __init__(self, s):
        self.s = s
        self.L = s.buf()
        self.R = s.buf()
        self.rv = s.buf()

    def add(self, x, pan=0.0, rev=0.0, dly=0, dgain=0.3, xr=None):
        a = math.cos((pan + 1.0) * math.pi / 4.0) * 1.41421
        b = math.sin((pan + 1.0) * math.pi / 4.0) * 1.41421
        self.L += x * a
        self.R += (x if xr is None else xr) * b
        if rev:
            self.rv += (x if xr is None else 0.5 * (x + xr)) * rev
        if dly:
            k = int(dly * self.s.step)
            self.L += np.roll(x, k) * dgain + np.roll(x, 3 * k) * (dgain * 0.4)
            self.R += np.roll(x, 2 * k) * (dgain * 0.7) + np.roll(x, 4 * k) * (dgain * 0.25)
        time.sleep(0.001)  # let the game thread breathe

    def done(self, rms=0.1, rt=1.8, wet=0.6, seed=5):
        s = self.s
        n = s.n
        if wet > 0 and np.any(self.rv):
            # reverb runs at half sample rate (it is low-passed at 4.5 kHz anyway)
            h = n // 2
            hs = SR / 2.0
            m = min(h, int(rt * 1.2 * hs))
            t = np.arange(m) / hs
            env = np.exp(-t * (6.9 / rt))
            env[:int(0.012 * hs)] = 0.0
            rng = np.random.default_rng(seed)
            S = np.fft.rfft(self.rv)[:h // 2 + 1] * _resp(h, 250, 4500, 1, hs)
            for buf in (self.L, self.R):
                ir = np.zeros(h)
                ir[:m] = rng.standard_normal(m) * env
                ir /= math.sqrt(float(np.sum(ir * ir)))
                buf += np.fft.irfft(S * np.fft.rfft(ir), n) * wet
                time.sleep(0.001)
        st = np.stack([self.L, self.R], axis=1)
        st -= np.mean(st, axis=0)
        r = _rms(st) or 1.0
        st *= rms / r
        return np.tanh(st * 1.6) / 1.6


# ----------------------------------------------------------------------------
# Compositions
# ----------------------------------------------------------------------------
def _trk_menu():
    """D minor, i-VI-III-VII: dark pads, but the bells keep reaching upward (bittersweet hope)."""
    s = _Song(72, 256, 11)
    K = _drumkit(s.rng)
    padL, padR, bass, bell, arp, kick, perc = s.bufs(7)
    softkick = _filt(K["kick"], None, 900)
    prog = [(38, (50, 53, 57, 64)), (34, (53, 57, 58, 62)), (41, (53, 57, 60, 67)), (36, (52, 55, 60, 64)),
            (38, (50, 53, 57, 64)), (34, (53, 57, 58, 62)), (41, (53, 57, 60, 64)), (33, (52, 55, 57, 62))]
    mel = [[(0, 81), (6, 77), (12, 76), (20, 74), (26, 76)],
           [(0, 77), (6, 74), (12, 70), (20, 74), (28, 77)],
           [(0, 81), (6, 79), (12, 77), (20, 72), (26, 77)],
           [(0, 79), (8, 76), (16, 72), (24, 74)],
           [(0, 86), (6, 81), (12, 77), (16, 76), (22, 74), (28, 77)],
           [(0, 82), (6, 81), (12, 77), (20, 74), (26, 77)],
           [(0, 84), (6, 81), (12, 77), (20, 79), (26, 81)],
           [(0, 79), (6, 76), (12, 74), (20, 69), (26, 76)]]
    for ci, (root, tones) in enumerate(prog):
        b0 = ci * 32
        for m in tones:
            s.pad(padL, padR, b0, m, 32)
        s.put(bass, b0, s.note(_i_sub, root, 30 * s.sps))
        for (p, m) in mel[ci]:
            s.put(bell, b0 + p, s.note(_i_bell, m, 3.0))
        stp = 4 if ci < 4 else 2
        for i, p in enumerate(range(0, 32, stp)):
            tn = tones[(0, 1, 2, 3, 2, 1)[i % 6] % len(tones)] + 12
            s.put(arp, b0 + p, s.note(_i_pluck, tn, 0.6), 0.7 if i % 2 else 1.0)
        for bar in range(2):
            o = b0 + bar * 16
            s.put(kick, o, softkick)
            s.put(kick, o + 10, softkick, 0.5)
            if ci >= 4:
                for st in range(0, 16, 2):
                    s.put(perc, o + st, K["sleigh"], 1.0 if st % 4 == 0 else 0.5)
            else:
                s.put(perc, o + 8, K["sleigh"], 0.8)
    mx = _Mix(s)
    pl, pr = s.up(0, 1500), s.up(1, 1500)
    g = 0.10 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.3)
    mx.add(_rms_to(bass, 0.11))
    mx.add(_rms_to(bell, 0.07), pan=0.15, rev=0.8, dly=3, dgain=0.35)
    mx.add(_rms_to(arp, 0.03), pan=-0.3, rev=0.4, dly=3)
    mx.add(_peak_to(kick, 0.3))
    mx.add(_peak_to(perc, 0.045), pan=0.3, rev=0.3)
    mx.add(s.wind(0.025), xr=s.wind(0.025))
    return mx.done(rms=0.08, rt=2.8, wet=0.6)


def _trk_campfire():
    """G major, ~70 bpm: two brothers at a fire. Soft pads, plucked arpeggio, gentle bell melody."""
    s = _Song(70, 256, 81)
    padL, padR, bass, harp, bell = s.bufs(5)
    prog = [(43, (55, 59, 62, 67)), (42, (54, 57, 62, 66)), (40, (52, 55, 59, 62)), (36, (48, 52, 55, 62)),
            (43, (55, 59, 62, 67)), (35, (47, 54, 57, 62)), (36, (48, 52, 55, 60)), (38, (50, 55, 57, 62))]
    mel = [[(0, 71), (4, 74), (8, 79), (16, 78), (20, 74), (24, 71)],
           [(0, 69), (4, 74), (8, 78), (16, 76), (24, 74)],
           [(0, 67), (4, 71), (8, 76), (16, 74), (20, 71), (24, 67)],
           [(0, 64), (4, 67), (8, 74), (16, 72), (24, 67)],
           [(0, 83), (6, 79), (12, 74), (16, 79), (24, 78)],
           [(0, 78), (6, 74), (12, 71), (16, 74), (24, 69)],
           [(0, 76), (6, 72), (12, 67), (16, 72), (20, 74), (24, 76)],
           [(0, 79), (8, 78), (16, 74), (24, 69)]]
    for ci, (root, tones) in enumerate(prog):
        b0 = ci * 32
        for m in tones:
            s.pad(padL, padR, b0, m, 32)
        s.put(bass, b0, s.note(_i_sub, root, 14 * s.sps))
        s.put(bass, b0 + 16, s.note(_i_sub, root, 13 * s.sps), 0.8)
        for i, p in enumerate(range(0, 32, 2)):
            tn = tones[(0, 2, 1, 3, 2, 1, 3, 2)[i % 8]]
            s.put(harp, b0 + p, s.note(_i_harp, tn + (12 if i % 8 == 4 else 0), 1.6), 1.0 if i % 4 == 0 else 0.65)
        for (p, m) in mel[ci]:
            s.put(bell, b0 + p, s.note(_i_bell, m, 2.6), 1.0 if p % 8 == 0 else 0.8)
    mx = _Mix(s)
    pl, pr = s.up(0, 1300), s.up(1, 1300)
    g = 0.085 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.3)
    mx.add(_rms_to(bass, 0.09))
    mx.add(_rms_to(harp, 0.08), pan=-0.2, rev=0.45, dly=3, dgain=0.2)
    mx.add(_rms_to(bell, 0.055), pan=0.2, rev=0.8, dly=3, dgain=0.3)
    return mx.done(rms=0.075, rt=2.4, wet=0.55)


def _trk_gameover():
    s = _Song(60, 64, 51)
    padL, padR, bass, bell = s.bufs(4)
    prog = [(38, (50, 53, 57, 62)), (34, (50, 53, 58, 62)), (31, (50, 55, 58, 62)), (33, (49, 52, 57, 61))]
    mel = [[(0, 81), (4, 77), (8, 74), (12, 69)], [(0, 77), (4, 74), (8, 70), (12, 65)],
           [(0, 74), (4, 70), (8, 67), (12, 62)], [(0, 73), (4, 69), (8, 64), (12, 61)]]
    for ci, (root, tones) in enumerate(prog):
        o = ci * 16
        for m in tones:
            s.pad(padL, padR, o, m, 16)
        s.put(bass, o, s.note(_i_sub, root, 15 * s.sps))
        for (p, m) in mel[ci]:
            s.put(bell, o + p, s.note(_i_bell, m, 3.0), 1.0 if p == 0 else 0.75)
    mx = _Mix(s)
    pl, pr = s.up(0, 1200), s.up(1, 1200)
    g = 0.10 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.3)
    mx.add(_rms_to(bass, 0.10))
    mx.add(_rms_to(bell, 0.075), pan=-0.1, rev=0.9, dly=2, dgain=0.35)
    mx.add(s.wind(0.03), xr=s.wind(0.03))
    return mx.done(rms=0.075, rt=3.0, wet=0.65)


def _trk_explore():
    s = _Song(100, 256, 21)
    K = _drumkit(s.rng)
    padL, padR, bass, arp, bell, kick, sn, hat = s.bufs(8)
    Am9 = (33, (57, 60, 64, 71), 10)
    Fm7 = (41, (53, 57, 60, 64), 11)
    Em = (40, (52, 55, 59, 62), 10)
    Dm = (38, (50, 53, 57, 60), 10)
    Am7 = (33, (52, 55, 57, 60), 10)
    Bb = (34, (53, 58, 62, 65), 11)
    E7 = (40, (52, 56, 59, 62), 10)
    prog = [Am9, Am9, Fm7, Em, Am9, Am9, Fm7, Em, Dm, Am7, Fm7, E7, Dm, Am7, Bb, E7]
    mel = {8: [(0, 77, 4), (6, 76, 2), (8, 74, 6)], 9: [(0, 72, 4), (6, 69, 6)],
           10: [(0, 76, 4), (6, 72, 2), (8, 69, 6)], 11: [(0, 71, 6), (8, 68, 6)],
           12: [(0, 77, 4), (6, 81, 2), (8, 77, 6)], 13: [(0, 76, 4), (6, 72, 6)],
           14: [(0, 74, 4), (6, 70, 2), (8, 77, 6)], 15: [(0, 76, 6), (8, 80, 6)],
           3: [(8, 76, 4), (12, 79, 4)], 7: [(8, 79, 4), (12, 83, 4)]}
    kicks = []
    for b, (root, tones, sv) in enumerate(prog):
        o = b * 16
        for m in tones:
            s.pad(padL, padR, o, m, 16)
        for (p, iv, ln) in ((0, 0, 2), (3, 0, 1), (6, 12, 1), (7, 0, 2), (10, 0, 1), (12, sv, 1), (14, 7, 2)):
            s.put(bass, o + p, s.note(_i_bass, root + iv, ln * s.sps * 0.85))
        for i, p in enumerate((0, 3, 6, 8, 11, 14)):
            s.put(arp, o + p, s.note(_i_pluck, tones[(i * 2 + b) % len(tones)] + 12, 0.4), 1.0 if i % 2 == 0 else 0.7)
        kicks += [o, o + 7, o + 10]
        s.put(sn, o + 4, K["rim"], 0.8)
        s.put(sn, o + 12, K["snare"], 0.8 if b >= 4 else 0.5)
        if b % 4 == 3:
            s.put(sn, o + 15, K["snare"], 0.45)
            s.put(sn, o + 13, K["rim"], 0.6)
        for st in range(16):
            s.put(hat, o + st, K["hat"], (0.9, 0.25, 0.6, 0.35)[st % 4])
        s.put(hat, o + 14, K["ohat"], 0.55)
        for (p, m, ln) in mel.get(b, ()):
            s.put(bell, o + p, s.note(_i_bell, m, 2.0))
    for p in kicks:
        s.put(kick, p, K["kick"])
    dk = s.duck(kicks, 0.45)
    mx = _Mix(s)
    pl, pr = s.up(0, 1700) * dk, s.up(1, 1700) * dk
    g = 0.075 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.25)
    mx.add(_rms_to(bass * dk, 0.2))
    mx.add(_rms_to(arp, 0.06), pan=0.35, rev=0.3, dly=3, dgain=0.4)
    mx.add(_rms_to(bell, 0.07), pan=-0.25, rev=0.7, dly=3, dgain=0.3)
    mx.add(_peak_to(kick, 0.8))
    mx.add(_peak_to(sn, 0.42), pan=0.05, rev=0.25)
    mx.add(_peak_to(hat, 0.13), pan=-0.2)
    return mx.done(rms=0.095, rt=1.6, wet=0.5)


def _trk_combat():
    s = _Song(130, 256, 31)
    K = _drumkit(s.rng)
    padL, padR, bass, arp, lead, kick, sn, hat = s.bufs(8)
    prog = [(40, (52, 55, 59, 64)), (36, (52, 55, 60, 64)), (43, (50, 55, 59, 62)), (38, (50, 54, 57, 62)),
            (40, (52, 55, 59, 64)), (36, (52, 55, 60, 64)), (33, (52, 57, 60, 64)), (35, (51, 54, 59, 63))]
    mel = {4: [(0, 71, 6), (6, 67, 2), (8, 69, 4), (12, 71, 4), (16, 76, 8), (24, 74, 4), (28, 71, 4)],
           5: [(0, 72, 6), (6, 67, 2), (8, 72, 4), (12, 74, 4), (16, 76, 10), (26, 74, 2), (28, 72, 4)],
           6: [(0, 72, 6), (6, 69, 2), (8, 72, 4), (12, 76, 4), (16, 81, 8), (24, 79, 4), (28, 76, 4)],
           7: [(0, 78, 6), (6, 75, 2), (8, 78, 4), (12, 83, 4), (16, 83, 8), (24, 78, 4), (28, 75, 4)],
           1: [(16, 79, 6), (22, 76, 6)], 3: [(16, 81, 6), (22, 78, 6), (28, 74, 4)]}
    kicks = []
    for ci, (root, tones) in enumerate(prog):
        b0 = ci * 32
        for m in tones:
            s.pad(padL, padR, b0, m, 32)
        for bar in range(2):
            o = b0 + bar * 16
            fill = (ci % 4 == 3 and bar == 1)
            for st in range(16):
                m = root + (12 if st % 4 == 2 else 0)
                s.put(bass, o + st, s.note(_i_bass, m, 0.9 * s.sps), 1.0 if st % 4 == 0 else 0.8)
                tn = tones[(0, 1, 2, 3, 2, 1, 2, 3)[(st + bar * 3) % 8]] + 12
                s.put(arp, o + st, s.note(_i_pluck, tn, 0.35), 0.9 if st % 4 == 0 else 0.6)
                if st % 4 == 2:
                    s.put(hat, o + st, K["ohat"], 0.7)
                else:
                    s.put(hat, o + st, K["hat"], (0.5, 0.3, 0.0, 0.3)[st % 4])
            kicks += [o, o + 4, o + 8] + ([] if fill else [o + 12])
            if bar == 1 and not fill:
                kicks.append(o + 14)
            s.put(sn, o + 4, K["snare"])
            s.put(sn, o + 4, K["clap"], 0.6)
            if fill:
                for j, p in enumerate((10, 12, 13, 14, 15)):
                    s.put(sn, o + p, K["snare"], 0.5 + 0.1 * j)
            else:
                s.put(sn, o + 12, K["snare"])
                s.put(sn, o + 12, K["clap"], 0.6)
        if ci % 4 == 0:
            s.put(hat, b0, K["crash"], 1.6)
        for (p, m, ln) in mel.get(ci, ()):
            s.put(lead, b0 + p, s.note(_i_lead, m, ln * s.sps * 0.92))
    for p in kicks:
        s.put(kick, p, K["kick"])
    dk = s.duck(kicks, 0.65)
    mx = _Mix(s)
    pl, pr = s.up(0, 2200) * dk, s.up(1, 2200) * dk
    g = 0.085 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.2)
    mx.add(_rms_to(bass * dk, 0.21))
    mx.add(_rms_to(arp, 0.065), pan=-0.35, rev=0.25, dly=3, dgain=0.35)
    mx.add(_rms_to(lead, 0.10), pan=0.1, rev=0.45, dly=3, dgain=0.28)
    mx.add(_peak_to(kick, 0.9))
    mx.add(_peak_to(sn, 0.6), rev=0.3)
    mx.add(_peak_to(hat, 0.16), pan=0.2)
    return mx.done(rms=0.105, rt=1.5, wet=0.5)


def _trk_boss():
    s = _Song(150, 384, 61)
    K = _drumkit(s.rng)
    padL, padR, bass, stab, lead, arp, kick, sn, hat, tom = s.bufs(10)
    Cm = (36, (48, 51, 55, 60))
    Ab = (32, (48, 51, 56, 60))
    Bb = (34, (50, 53, 58, 62))
    Db = (37, (49, 53, 56, 61))
    G = (31, (50, 55, 59, 62))
    prog = [Cm, Cm, Ab, Bb, Cm, Cm, Db, G]
    mel = [[(0, 72, 3), (3, 75, 3), (6, 79, 2), (8, 77, 2), (10, 75, 2), (12, 74, 2), (14, 75, 2)],
           [(0, 72, 6), (6, 67, 2), (8, 72, 2), (10, 74, 2), (12, 75, 4)],
           [(0, 80, 3), (3, 79, 3), (6, 75, 2), (8, 72, 4), (12, 75, 2), (14, 77, 2)],
           [(0, 77, 6), (6, 74, 2), (8, 77, 2), (10, 79, 2), (12, 82, 4)],
           [(0, 84, 3), (3, 82, 3), (6, 79, 2), (8, 75, 2), (10, 79, 2), (12, 84, 4)],
           [(0, 87, 6), (6, 86, 2), (8, 84, 4), (12, 79, 4)],
           [(0, 80, 3), (3, 85, 3), (6, 80, 2), (8, 77, 2), (10, 80, 2), (12, 85, 4)],
           [(0, 83, 4), (4, 86, 4), (8, 79, 2), (10, 83, 2), (12, 86, 2), (14, 89, 2)]]
    kicks = []
    for b in range(24):
        root, tones = prog[b % 8]
        sec = b // 8
        o = b * 16
        fill = (b % 8 == 7)
        for m in tones:
            s.pad(padL, padR, o, m, 16)
        for st in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15):
            m = root + (12 if st == 14 else 0)
            s.put(bass, o + st, s.note(_i_bass, m, 0.85 * s.sps), 1.0 if st % 4 == 0 else 0.8)
        for p in (0, 3, 6, 10):
            for m in tones:
                s.put(stab, o + p, s.note(_i_stab, m + 12, 0.3), 1.0 if p == 0 else 0.75)
        for st in range(16):
            tn = tones[(0, 2, 1, 3, 2, 1, 3, 2)[st % 8]] + (24 if sec == 0 else 12)
            s.put(arp, o + st, s.note(_i_pluck, tn, 0.3), 0.9 if st % 2 == 0 else 0.6)
            s.put(hat, o + st, K["hat"], (0.7, 0.3, 0.55, 0.3)[st % 4])
        s.hits(hat, K["ohat"], o, (2, 10), 0.6)
        if fill:
            kicks += [o, o + 4]
            for j, (p, nm) in enumerate(((8, "tomH"), (9, "tomH"), (10, "tomM"), (11, "tomM"), (12, "tomL"),
                                         (13, "tomL"), (14, "tomL"), (15, "tomL"))):
                s.put(tom, o + p, K[nm], 0.7 + 0.04 * j)
            s.put(sn, o + 4, K["snare"])
            s.hits(sn, K["snare"], o, (12, 14, 15), 0.8)
        else:
            kicks += [o, o + 4, o + 8, o + 12]
            if b % 2 == 1:
                kicks += [o + 10, o + 11]
            if sec == 2:
                kicks.append(o + 14)
            s.hits(sn, K["snare"], o, (4, 12))
            s.hits(sn, K["clap"], o, (4, 12), 0.5)
        if b % 8 == 0:
            s.put(hat, o, K["crash"], 1.8)
        if sec >= 1:
            for (p, m, ln) in mel[b % 8]:
                s.put(lead, o + p, s.note(_i_lead, m, ln * s.sps * 0.9))
                if sec == 2:
                    s.put(lead, o + p, s.note(_i_lead, m - 12, ln * s.sps * 0.9), 0.6)
    for p in kicks:
        s.put(kick, p, K["kick"])
    dk = s.duck(kicks, 0.6, 0.08)
    mx = _Mix(s)
    pl, pr = s.up(0, 2600) * dk, s.up(1, 2600) * dk
    g = 0.07 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.2)
    bd = np.tanh(_rms_to(bass, 0.35) * 2.0)
    mx.add(_rms_to(_cfilt(bd, None, 2500) * dk, 0.22))
    mx.add(_rms_to(stab * dk, 0.085), pan=0.3, rev=0.4)
    mx.add(_rms_to(arp, 0.05), pan=-0.4, rev=0.25, dly=3, dgain=0.3)
    mx.add(_rms_to(lead, 0.115), pan=-0.05, rev=0.45, dly=3, dgain=0.25)
    mx.add(_peak_to(kick, 0.95))
    mx.add(_peak_to(sn, 0.62), rev=0.3)
    mx.add(_peak_to(tom, 0.55), pan=-0.2, rev=0.3)
    mx.add(_peak_to(hat, 0.17), pan=0.2)
    return mx.done(rms=0.11, rt=1.4, wet=0.5)


def _trk_xmas():
    """Synthwave 'Stille Nacht' (F. X. Gruber, 1818 - public domain). 6/8: bar = 12 steps."""
    s = _Song(75, 192, 41)
    K = _drumkit(s.rng)
    padL, padR, bass, arp, lead, bell, kick, sn, hat, perc = s.bufs(10)
    C = (36, (48, 52, 55, 60))
    G = (43, (50, 55, 59, 62))
    Fc = (41, (48, 53, 57, 60))
    G7 = (43, (50, 53, 55, 59))
    Am = (45, (48, 52, 57, 60))
    bars = [(C, C), (C, C), (C, C), (C, C), (G, G), (C, C), (Fc, Fc), (C, C), (Fc, Fc), (C, C), (G7, G7), (C, Am),
            (C, G7), (C, C), (Fc, Fc), (G7, G7)]
    m1 = [(0, 67, 3), (3, 69, 1), (4, 67, 2), (6, 64, 6)]
    m5 = [(0, 69, 4), (4, 69, 2), (6, 72, 3), (9, 71, 1), (10, 69, 2)]
    mel = [m1, m1, [(0, 74, 4), (4, 74, 2), (6, 71, 6)], [(0, 72, 4), (4, 72, 2), (6, 67, 6)], m5, m1, m5, m1,
           [(0, 74, 4), (4, 74, 2), (6, 77, 3), (9, 74, 1), (10, 71, 2)], [(0, 72, 6), (6, 76, 6)],
           [(0, 72, 3), (3, 67, 1), (4, 64, 2), (6, 67, 3), (9, 65, 1), (10, 62, 2)], [(0, 60, 12)]]
    kicks = []
    for b, halves in enumerate(bars):
        o = b * 12
        for h, (root, tones) in enumerate(halves):
            oh = o + h * 6
            for m in tones:
                s.pad(padL, padR, oh, m, 6)
            for (p, iv) in ((0, 0), (2, 12), (4, 7)):
                s.put(bass, oh + p, s.note(_i_bass, root + iv, 1.7 * s.sps), 1.0 if p == 0 else 0.8)
            for st in range(6):
                tn = tones[(0, 1, 2, 3, 2, 1)[st] % len(tones)] + 12
                s.put(arp, oh + st, s.note(_i_pluck, tn, 0.5), 0.9 if st % 2 == 0 else 0.6)
        kicks.append(o)
        if b % 2 == 1:
            kicks.append(o + 10)
        if b >= 2:
            s.put(sn, o + 6, K["snare"])
            s.put(sn, o + 6, K["clap"], 0.5)
        if b == 15:
            s.hits(sn, K["snare"], o, (9, 10, 11), 0.6)
        for st in range(0, 12, 2):
            s.put(hat, o + st, K["hat"], 0.9 if st % 6 == 0 else 0.5)
            s.put(perc, o + st, K["sleigh"], 1.0 if st % 6 == 0 else 0.55)
        s.put(hat, o + 11, K["hat"], 0.3)
        if 2 <= b < 14:
            for (p, m, ln) in mel[b - 2]:
                s.put(lead, o + p, s.note(_i_lead, m, ln * s.sps * 0.93))
                s.put(bell, o + p, s.note(_i_bell, m + 12, 2.2))
        else:
            tn = bars[b][0][1]
            for i, p in enumerate((0, 2, 4, 6, 8, 10)):
                s.put(bell, o + p, s.note(_i_bell, tn[(i + b) % len(tn)] + 24, 2.2), 0.7)
    for p in kicks:
        s.put(kick, p, K["kick"])
    dk = s.duck(kicks, 0.5, 0.14)
    mx = _Mix(s)
    pl, pr = s.up(0, 2000) * dk, s.up(1, 2000) * dk
    g = 0.085 / (_rms(pl) or 1.0)
    mx.add(pl * g, xr=pr * g, rev=0.3)
    mx.add(_rms_to(bass * dk, 0.18))
    mx.add(_rms_to(arp, 0.05), pan=0.35, rev=0.3, dly=3, dgain=0.3)
    mx.add(_rms_to(lead, 0.10), pan=-0.05, rev=0.5, dly=3, dgain=0.22)
    mx.add(_rms_to(bell, 0.06), pan=0.15, rev=0.8, dly=3, dgain=0.25)
    mx.add(_peak_to(kick, 0.8))
    mx.add(_peak_to(sn, 0.5), rev=0.4)
    mx.add(_peak_to(hat, 0.11), pan=-0.2)
    mx.add(_peak_to(perc, 0.07), pan=0.3, rev=0.2)
    return mx.done(rms=0.095, rt=2.2, wet=0.55)


_COMPOSERS = {"menu": _trk_menu, "explore": _trk_explore, "combat": _trk_combat, "boss": _trk_boss,
              "xmas": _trk_xmas, "gameover": _trk_gameover, "campfire": _trk_campfire,
              "amb_wind": _amb_wind, "amb_rain": _amb_rain, "amb_storm": _amb_storm, "amb_fire": _amb_fire,
              "amb_city_low": _amb_city_low, "amb_market": _amb_market, "amb_harbor": _amb_harbor,
              "amb_corp": _amb_corp, "amb_factory": _amb_factory, "amb_neon": _amb_neon,
              "amb_machine": _amb_machine, "amb_indoor": _amb_indoor}


def _render_track(name):
    """Render a music or ambience loop -> float64 array (n, 2), peak < 0.63."""
    return _COMPOSERS[name]()


def _to_i16(x):
    return np.ascontiguousarray(np.clip(np.nan_to_num(x) * 32767.0, -32767, 32767).astype(np.int16))


def _track_path(name):
    return os.path.join(_DIR, "loop_%s_%s.npy" % (name, _VERSION + (_ENV_VERSION if name in _LAZY else "")))


# ----------------------------------------------------------------------------
# Runtime state / public API
# ----------------------------------------------------------------------------
_ok = False
_fmt = (SR, -16, 2)
_sfx = {}
_last = {}
_sfx_ch = []
_rr = 0
_slots = []          # music slots: dict(ch, name, gain, target)
_amb = {}            # ambience name -> dict(ch, gain, target, on)
_sounds = {}         # loop name -> Sound
_arrays = {}         # loop name -> int16 array (ready, not yet converted)
_failed = set()
_lock = threading.Lock()
_thread = None
_want = None
_cur = None
_vol_sfx = 1.0
_vol_music = 0.6
_gen_times = {}
_env_built = False
_env_pending = {}    # env one-shot name -> [int16 mono arrays], converted to Sounds in update()


def _to_sound(a):
    """int16 (n,2) array at SR -> pygame Sound in the mixer's real format."""
    freq, size, ch = _fmt
    if freq != SR:
        n = len(a)
        m = int(n * freq / SR)
        xi = np.linspace(0, n - 1, m)
        xo = np.arange(n)
        a = np.stack([np.interp(xi, xo, a[:, 0]), np.interp(xi, xo, a[:, 1])], axis=1)
    if ch == 1:
        a = a.astype(np.float64).mean(axis=1)
    elif ch > 2:
        a = np.concatenate([a, np.zeros((len(a), ch - 2), a.dtype)], axis=1)
    if size == -16:
        a = a.astype(np.int16)
    elif size == 32:
        a = (a.astype(np.float32) / 32768.0)
    elif size == 16:
        a = (a.astype(np.int32) + 32768).astype(np.uint16)
    else:
        return None
    return pygame.mixer.Sound(buffer=np.ascontiguousarray(a).tobytes())


def _worker():
    global _env_built
    if not _env_built:
        _env_built = True
        try:
            t0 = time.perf_counter()
            built = {k: [_to_i16(v) for v in vs] for k, vs in _build_env_sfx().items()}
            with _lock:
                _env_pending.update(built)
            _gen_times["env_sfx"] = time.perf_counter() - t0
        except Exception:
            pass
    while True:
        with _lock:
            if True:
                pend = [n for n in _GEN_ORDER if n not in _arrays and n not in _sounds and n not in _failed
                        and (n not in _LAZY or _amb.get(n, {}).get("target", 0.0) > 0.0)]
            if not pend or not _ok:
                return
            name = pend[0]
            if _want in pend:
                name = _want
            else:
                for an, a in _amb.items():
                    if a["target"] > 0 and an in pend:
                        name = an
                        break
        t0 = time.perf_counter()
        arr = None
        path = _track_path(name)
        try:
            if os.path.isfile(path):
                arr = np.load(path)
                if arr.dtype != np.int16 or arr.ndim != 2 or arr.shape[1] != 2:
                    arr = None
        except Exception:
            arr = None
        if arr is None:
            try:
                arr = _to_i16(_render_track(name))
                try:
                    os.makedirs(_DIR, exist_ok=True)
                    tmp = path + ".%d.tmp" % os.getpid()
                    with open(tmp, "wb") as fh:
                        np.save(fh, arr)
                    os.replace(tmp, path)
                except Exception:
                    pass
            except Exception:
                arr = None
        with _lock:
            if arr is None:
                _failed.add(name)
            else:
                _arrays[name] = arr
            _gen_times[name] = time.perf_counter() - t0


def pre_init():
    try:
        pygame.mixer.pre_init(SR, -16, 2, 512)
    except Exception:
        pass


def init():
    global _ok, _fmt, _sfx, _sfx_ch, _slots, _amb, _thread
    try:
        if _ok or pygame is None:
            return
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(SR, -16, 2, 512)
        gi = pygame.mixer.get_init()
        if gi is None:
            return
        if tuple(gi) != (SR, -16, 2):
            try:
                pygame.mixer.quit()
                pygame.mixer.init(SR, -16, 2, 512, allowedchanges=0)
            except Exception:
                try:
                    pygame.mixer.init()
                except Exception:
                    return
            gi = pygame.mixer.get_init()
            if gi is None:
                return
        _fmt = tuple(gi)
        pygame.mixer.set_num_channels(_N_SFX_CH + _N_RES)
        pygame.mixer.set_reserved(_N_RES)
        _slots = [dict(ch=pygame.mixer.Channel(i), name=None, gain=0.0, target=0.0) for i in range(2)]
        old = _amb
        _amb = {nm: dict(ch=pygame.mixer.Channel(2 + i), gain=0.0, on=False,
                         target=old.get(nm, {}).get("target", 0.0)) for i, nm in enumerate(AMBIENCES)}
        _sfx_ch = [pygame.mixer.Channel(i) for i in range(_N_RES, _N_SFX_CH + _N_RES)]
        if True:
            sfx = {}
            for name, variants in _build_sfx().items():
                lst = []
                for v in variants:
                    i16 = _to_i16(v)
                    snd = _to_sound(np.stack([i16, i16], axis=1))
                    if snd is not None:
                        lst.append(snd)
                sfx[name] = lst
            _sfx = sfx
        _ok = True
        _thread = threading.Thread(target=_worker, name="neonfrost-audio", daemon=True)
        _thread.start()
    except Exception:
        _ok = False


def _build_sfx_async():
    global _sfx
    if _sfx:
        return
    try:
        sfx = {}
        for name, variants in _build_sfx().items():
            lst = []
            for v in variants:
                i16 = _to_i16(v)
                snd = _to_sound(np.stack([i16, i16], axis=1))
                if snd is not None:
                    lst.append(snd)
            sfx[name] = lst
        _sfx = sfx
    except Exception:
        pass


def kick():
    """Hintergrund-Audio (SFX/angeforderte Loops) jetzt starten."""
    if _ok and (_thread is None or not _thread.is_alive()):
        _kick()


def play(name, volume=1.0, pan=0.0):
    global _rr
    try:
        if not _ok:
            return
        vs = _sfx.get(name) or _sfx.get(_SFX_ALIAS.get(name))
        if not vs:
            return
        now = time.perf_counter()
        if now - _last.get(name, -1.0) < 0.03:
            return
        _last[name] = now
        v = max(0.0, min(1.0, float(volume))) * _vol_sfx
        if v <= 0.001:
            return
        pan = max(-1.0, min(1.0, float(pan)))
        ch = None
        for c in _sfx_ch:
            if not c.get_busy():
                ch = c
                break
        if ch is None:
            ch = _sfx_ch[_rr % len(_sfx_ch)]
            _rr += 1
        ch.play(random.choice(vs))
        ch.set_volume(v * (1.0 - max(0.0, pan) * 0.85), v * (1.0 + min(0.0, pan) * 0.85))
    except Exception:
        pass


def music(name):
    global _want
    try:
        if name is not None and name not in TRACKS:
            return
        _want = name
        if name is not None and _ok and (_thread is None or not _thread.is_alive()):
            _kick()
    except Exception:
        pass


def ambience(name, volume):
    """Set the target volume (0..1) of an ambience loop; glides smoothly in update()."""
    try:
        if name not in AMBIENCES:
            return
        v = max(0.0, min(1.0, float(volume)))
        a = _amb.get(name)
        if a is None:
            _amb[name] = dict(ch=None, gain=0.0, on=False, target=v)
        else:
            a["target"] = v
        if v > 0.0 and _ok and name in _LAZY and name not in _sounds and name not in _arrays \
                and name not in _failed and (_thread is None or not _thread.is_alive()):
            _kick()
    except Exception:
        pass


def _kick():
    """(Re)start the background worker, e.g. when a lazily rendered loop is requested."""
    global _thread
    try:
        _thread = threading.Thread(target=_worker, name="neonfrost-audio", daemon=True)
        _thread.start()
    except Exception:
        pass


def set_volume(sfx=None, music=None):
    global _vol_sfx, _vol_music
    try:
        if sfx is not None:
            _vol_sfx = max(0.0, min(1.0, float(sfx)))
        if music is not None:
            _vol_music = max(0.0, min(1.0, float(music)))
        if _ok:
            for sl in _slots:
                if sl["name"] is not None:
                    sl["ch"].set_volume(sl["gain"] * _vol_music * _MUSIC_GAIN)
    except Exception:
        pass


def _track_sound(name):
    snd = _sounds.get(name)
    if snd is not None:
        return snd
    with _lock:
        arr = _arrays.get(name)
    if arr is None:
        return None
    snd = _to_sound(arr)
    with _lock:
        if snd is None:
            _failed.add(name)
        else:
            _sounds[name] = snd
        _arrays.pop(name, None)
    return snd


def update(dt):
    global _cur
    try:
        if not _ok:
            return
        try:
            dt = max(0.0, min(0.25, float(dt)))
        except Exception:
            dt = 0.016
        # --- music: deferred start + crossfade
        if _want != _cur:
            if _want is None:
                for sl in _slots:
                    sl["target"] = 0.0
                _cur = None
            elif _want in _failed:
                _cur = _want
            else:
                snd = _track_sound(_want)
                if snd is not None:
                    new = min(_slots, key=lambda sl: (sl["name"] is not None, sl["gain"]))
                    for sl in _slots:
                        sl["target"] = 0.0
                    new["ch"].stop()
                    new["ch"].play(snd, loops=-1)
                    new["ch"].set_volume(0.0)
                    new.update(name=_want, gain=0.0, target=1.0)
                    _cur = _want
        step = dt / _FADE
        for sl in _slots:
            if sl["name"] is None:
                continue
            g, tg = sl["gain"], sl["target"]
            if g != tg:
                g = min(tg, g + step) if tg > g else max(tg, g - step)
                sl["gain"] = g
                sl["ch"].set_volume(g * _vol_music * _MUSIC_GAIN)
            if g <= 0.0 and tg <= 0.0:
                sl["ch"].stop()
                sl["name"] = None
        # --- environment one-shots finished by the worker: one per frame
        if _env_pending:
            with _lock:
                nm, vs = _env_pending.popitem()
            lst = [sd for sd in (_to_sound(np.stack([v, v], axis=1)) for v in vs) if sd is not None]
            if lst:
                _sfx[nm] = lst
        # --- ambience glides
        step = dt / _AMB_FADE
        for name, a in _amb.items():
            tg = a["target"]
            if not a["on"]:
                if tg <= 0.0 or a["ch"] is None:
                    continue
                snd = _track_sound(name)
                if snd is None:
                    continue
                a["ch"].play(snd, loops=-1)
                a["ch"].set_volume(0.0)
                a["gain"] = 0.0
                a["on"] = True
            g = a["gain"]
            if g != tg:
                g = min(tg, g + step) if tg > g else max(tg, g - step)
                a["gain"] = g
            if g <= 0.0 and tg <= 0.0:
                a["ch"].stop()
                a["on"] = False
                if name in AMB_BEDS:      # long beds: free the memory, the disk cache reloads them fast
                    _sounds.pop(name, None)
            else:
                a["ch"].set_volume(g * _vol_sfx * _AMB_GAIN)
    except Exception:
        pass
