"""Daily Brew — original soundtrack and sound design, synthesized from scratch.

Every note and every sound effect is generated here from oscillators, noise
and filters, placed on the picture timeline (audio/timeline.json, exported
from src/timeline.js). No samples, no third-party audio.

  python3 audio/score.py            -> audio/out/{music,sfx,mix}.wav (48 kHz stereo)

120 BPM, 4/4. Harmony borrows the storefront's own electric-piano progression
(frontend/src/music.js) in D: Dmaj9 - Bm9 - Gmaj9 - A6/9.
"""
import json, os, math
import numpy as np
from scipy import signal
import soundfile as sf

SR = 48000
DUR = 60.0
N = int(SR * DUR)
BPM = 120
BEAT = 60 / BPM
BAR = 4 * BEAT
STEP = BEAT / 4
HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
SY = TL['SYNC']
FPS = TL['FPS']
fr = lambda f: f / FPS
rng = np.random.default_rng(1234)

music = np.zeros((2, N))
sfx = np.zeros((2, N))
send = np.zeros((2, N))  # reverb send (sound design)

# ----------------------------------------------------------------- helpers
def tt(d):
    return np.arange(int(d * SR)) / SR

def mixin(x, y, i=0):
    n = min(len(y), len(x) - i)
    if n > 0: x[i:i + n] += y[:n]
    return x

def unit(x):
    return x / (np.abs(x).max() + 1e-9)

def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def place(buf, x, t0, gain=1.0, pan=0.0, rev=0.0):
    """Mix mono or stereo signal x into buf at time t0 with equal-power pan."""
    i0 = int(round(t0 * SR))
    if x.ndim == 1:
        a = (pan + 1) * math.pi / 4
        x = np.stack([x * math.cos(a), x * math.sin(a)])
    if i0 < 0:
        x = x[:, -i0:]; i0 = 0
    n = min(x.shape[1], N - i0)
    if n <= 0:
        return
    buf[:, i0:i0 + n] += x[:, :n] * gain
    if rev and buf is sfx:
        send[:, i0:i0 + n] += x[:, :n] * gain * rev

def noise(d):
    return rng.standard_normal(int(d * SR))

def sos(kind, f, order=2):
    nyq = SR / 2
    if kind == 'bp':
        return signal.butter(order, [max(20, f[0]) / nyq, min(f[1], nyq * .98) / nyq], 'bandpass', output='sos')
    return signal.butter(order, min(f, nyq * .98) / nyq, kind, output='sos')

def filt(x, kind, f, order=2):
    return signal.sosfilt(sos(kind, f, order), x)

def sweep_lp(x, f_start, f_end, block=256):
    """Lowpass with a cutoff that glides (log) from f_start to f_end."""
    out = np.zeros_like(x)
    nb = int(np.ceil(len(x) / block))
    zi = None
    for b in range(nb):
        k = b / max(1, nb - 1)
        fc = f_start * (f_end / f_start) ** k
        s = sos('low', fc, 2)
        if zi is None:
            zi = np.zeros((s.shape[0], 2))
        seg = x[b * block:(b + 1) * block]
        out[b * block:(b + 1) * block], zi = signal.sosfilt(s, seg, zi=zi)
    return out

def env_exp(d, rate, attack=0.002):
    t = tt(d)
    return np.minimum(1, t / attack) * np.exp(-t * rate)

def adsr(d, a=.01, dcy=.1, s=.7, r=.2):
    t = tt(d)
    e = np.where(t < a, t / a, np.where(t < a + dcy, 1 - (1 - s) * (t - a) / dcy, s))
    rel = np.clip((d - t) / r, 0, 1)
    return e * rel

def saw(f, d, detune=0.0):
    t = tt(d)
    ph = (f * (1 + detune)) * t
    return 2 * (ph - np.floor(ph + .5))

def sine_glide(f0, f1, d, curve=6.0):
    t = tt(d)
    f = f1 + (f0 - f1) * np.exp(-t * curve)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)

# ----------------------------------------------------------------- instruments
def kick(gain=1.0):
    d = .5
    x = sine_glide(150, 44, d, 26) * env_exp(d, 6.5)
    mixin(x, filt(noise(.012), 'high', 2500) * env_exp(.012, 300) * .4)
    return np.tanh(x * 1.6) * gain

def snare(gain=1.0):
    d = .3
    body = np.sin(2 * np.pi * 186 * tt(d)) * env_exp(d, 28)
    n = filt(noise(d), 'bp', (1300, 6500)) * env_exp(d, 18)
    clap = np.zeros(int(d * SR))
    for k, o in enumerate([0, .011, .022]):
        i = int(o * SR); seg = filt(noise(.02), 'bp', (900, 3000)) * env_exp(.02, 160)
        clap[i:i + len(seg)] += seg * (.6 + .2 * k)
    return (body * .55 + n * .8 + clap * .5) * gain

def hat(open_=False, gain=1.0):
    d = .28 if open_ else .07
    x = filt(noise(d), 'high', 7500) * env_exp(d, 10 if open_ else 65)
    return x * gain

def shaker(gain=1.0):
    d = .09
    return filt(noise(d), 'bp', (4000, 11000)) * adsr(d, .02, .03, .4, .04) * gain

def bass_note(m, d, gain=1.0, bright=1.0):
    f = midi(m)
    x = saw(f, d) * .55 + saw(f, d, .004) * .45
    x = sweep_lp(x, 1600 * bright, 240, 128)
    sub = np.sin(2 * np.pi * f * tt(d)) * .7
    e = adsr(d, .004, .08, .75, min(.06, d * .4))
    return np.tanh((x * .8 + sub) * e * 1.4) * gain

def ep_note(m, d, gain=1.0):
    """Electric piano: FM tine (ratio 1, decaying index) plus a soft bell partial."""
    f = midi(m); t = tt(d)
    idx = 2.0 * np.exp(-t * 7) + .35
    mod = np.sin(2 * np.pi * f * t) * idx
    car = np.sin(2 * np.pi * f * t + mod)
    bell = np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t * 14) * .18
    e = np.minimum(1, t / .004) * np.exp(-t * 1.6) * np.clip((d - t) / .08, 0, 1)
    trem = 1 + .12 * np.sin(2 * np.pi * 4.2 * t)
    x = (car + bell) * e
    return np.stack([x * trem, x * (2 - trem)]) * gain * .5

def pad_chord(ms, d, gain=1.0, cutoff=1500):
    x = np.zeros(int(d * SR))
    for m in ms:
        for det in (-.006, 0, .007):
            x += saw(midi(m), d, det)
    x = filt(x, 'low', cutoff) / (len(ms) * 3)
    e = adsr(d, min(.9, d * .3), .2, .85, min(1.2, d * .35))
    l = x * e; r = np.roll(x, 211) * e
    return np.stack([l, r]) * gain

def pluck(m, gain=1.0):
    d = .45; f = midi(m); t = tt(d)
    x = np.sign(np.sin(2 * np.pi * f * t)) * .5 + np.sin(2 * np.pi * f * 2 * t) * .3
    x = sweep_lp(x, 4200, 500, 128) * env_exp(d, 9)
    return unit(x) * gain

# ----------------------------------------------------------------- sound design
def droplet(f0=1400, gain=1.0):
    d = .14; t = tt(d)
    f = f0 * (1 + 1.6 * np.minimum(t / .045, 1) ** .7)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(d, 32, .001)
    return unit(x) * gain

def crystal(gain=1.0):
    d = 1.6; t = tt(d); x = np.zeros_like(t)
    for r_, a, dec in [(1, 1, 3), (2.76, .5, 5), (5.4, .3, 7), (8.93, .16, 9)]:
        x += np.sin(2 * np.pi * 2350 * r_ * t + r_) * a * np.exp(-t * dec)
    return x * np.minimum(1, t / .002) * gain * .3

def glass(f=1900, gain=1.0, d=1.4):
    t = tt(d); x = np.zeros_like(t)
    for r_, a, dec in [(1, 1, 4.5), (2.32, .6, 6), (4.25, .35, 9), (6.8, .2, 12), (1.003, .5, 4.2)]:
        x += np.sin(2 * np.pi * f * r_ * t) * a * np.exp(-t * dec)
    mixin(x, filt(noise(.01), 'high', 4000) * env_exp(.01, 400) * .5)
    return unit(x) * gain * .8

def ice_clink(f=2600, gain=1.0):
    x = glass(f, 1.0, .5)
    x[:len(x)] *= env_exp(.5, 6)
    rattle = filt(noise(.08), 'bp', (2500, 8000)) * env_exp(.08, 40) * .3
    x[:len(rattle)] += rattle
    return unit(x) * gain

def wood(f=160, gain=1.0):
    d = .25
    x = sine_glide(f * 1.8, f, d, 40) * env_exp(d, 22)
    x += filt(noise(d), 'bp', (f * 3, f * 9)) * env_exp(d, 45) * .6
    return unit(x) * gain

def click(f=3200, gain=1.0):
    d = .03
    x = filt(noise(d), 'high', 2500) * env_exp(d, 260)
    x += np.sin(2 * np.pi * f * tt(d)) * env_exp(d, 140) * .6
    return unit(x) * gain

def lock(gain=1.0):
    x = np.zeros(int(.6 * SR))
    a = click(2600, 1.0); x[:len(a)] += a
    b = click(3400, .8); i = int(.035 * SR); x[i:i + len(b)] += b
    p = glass(1750, .6, .5); x[:len(p)] += p * .7
    th = wood(90, .9); x[:len(th)] += th
    return unit(x) * gain

def whoosh(d=.8, lo=300, hi=3200, gain=1.0, rev=False):
    n = noise(d)
    t = tt(d)
    out = np.zeros_like(n)
    nb = 64; L = int(np.ceil(len(n) / nb))
    for b in range(nb):
        k = b / (nb - 1)
        fc = lo * (hi / lo) ** (math.sin(k * math.pi) if not rev else k)
        seg = n[b * L:(b + 1) * L]
        out[b * L:(b + 1) * L] = filt(seg, 'bp', (fc * .6, fc * 1.6))
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return unit(out * e) * gain

def riser(d=2.0, gain=1.0):
    t = tt(d)
    x = sweep_lp(filt(noise(d), 'high', 200), 300, 9000, 256) * (t / d) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(120 * 2 ** (3 * t / d)) / SR) * (t / d) ** 3 * .25
    return unit(x + tone) * gain

def reverse_breath(d=1.2, gain=1.0):
    x = filt(noise(d), 'bp', (500, 4500)) * (tt(d) / d) ** 2.6
    return unit(x) * gain

def bass_hit(gain=1.0, d=2.2):
    x = sine_glide(95, 33, d, 3.2) * env_exp(d, 1.6, .003)
    x = np.tanh(x * 2.2) * .8
    mixin(x, filt(noise(.05), 'low', 900) * env_exp(.05, 60) * .4)
    return unit(x) * gain

def rumble(d, gain=1.0):
    x = filt(filt(noise(d), 'low', 70, 4), 'high', 22)
    return x / (np.abs(x).max() + 1e-9) * gain

def wind(d, gain=1.0):
    t = tt(d); n = noise(d)
    x = sweep_lp(filt(n, 'high', 180), 700, 1400, 512)
    lfo = .6 + .4 * np.sin(2 * np.pi * .35 * t) * np.sin(2 * np.pi * .13 * t + 1)
    return x * lfo / (np.abs(x).max() + 1e-9) * gain

def bubbles(d, rate=14, gain=1.0, lo=350, hi=1100):
    x = np.zeros(int(d * SR))
    k = int(d * rate)
    for _ in range(k):
        t0 = rng.uniform(0, d - .12); f = rng.uniform(lo, hi)
        b = droplet(f, rng.uniform(.3, 1)); i = int(t0 * SR)
        x[i:i + len(b)] += b[:len(x) - i]
    return x * gain

def pour_sound(d, gain=1.0):
    t = tt(d); n = noise(d)
    x = filt(n, 'bp', (500, 3800))
    gurgle = .55 + .45 * np.abs(np.sin(2 * np.pi * (9 + 4 * np.sin(2 * np.pi * .7 * t)) * t))
    glug = np.sin(2 * np.pi * (180 + 40 * np.sin(2 * np.pi * 6 * t)) * t) * .25
    e = np.minimum(1, t / .08) * np.clip((d - t) / .25, 0, 1)
    return unit((x * gurgle * .7 + glug) * e) * gain

def ratchet(d=.4, n=7, gain=1.0):
    x = np.zeros(int(d * SR) + 2400)
    for k in range(n):
        tk = d * (k / n) ** .8; c = click(2200 + 150 * k, .7 + .04 * k); i = int(tk * SR)
        x[i:i + len(c)] += c
    pop = filt(noise(.05), 'bp', (400, 2400)) * env_exp(.05, 70) * 1.2
    i = int(d * SR); x[i:i + len(pop)] += pop
    return x * gain

def paper(d, gain=1.0):
    t = tt(d)
    x = filt(noise(d), 'bp', (1800, 7000))
    grains = (rng.random(len(t)) > .9985).astype(float)
    g = signal.lfilter([1], [1, -.995], grains)
    return unit(x * (.25 + g * 1.4) * np.sin(np.pi * t / d)) * gain

def ui_click(f=1500, gain=1.0):
    d = .09; t = tt(d)
    x = np.sin(2 * np.pi * f * t) * env_exp(d, 55)
    c = click(4200, .4); x[:len(c)] += c
    return unit(x) * gain

def slam(gain=1.0):
    x = np.zeros(int(.6 * SR))
    a = kick(1.0); x[:len(a)] += a[:len(x)] * .9
    b = filt(noise(.15), 'bp', (200, 2000)) * env_exp(.15, 25); x[:len(b)] += b * .5
    return unit(x) * gain

# ----------------------------------------------------------------- the score
CHORDS = [
    (38, [54, 57, 61, 64]),   # Dmaj9
    (35, [50, 54, 57, 61]),   # Bm9
    (43, [54, 57, 59, 62]),   # Gmaj9 (no root)
    (45, [52, 57, 59, 64]),   # A6/9 sus
]

def sect(t):
    """Arrangement per the brief's music map."""
    if t < 4: return 'intro'
    if t < 9: return 'groove1'
    if t < 15: return 'groove2'
    if t < 20: return 'under'
    if t < 22: return 'build'
    if t < 33: return 'drop'
    if t < 39: return 'pour'
    if t < 55: return 'full'
    return 'outro'

def score():
    drums = np.zeros((2, N)); bass = np.zeros((2, N)); keys = np.zeros((2, N)); pads = np.zeros((2, N)); perc = np.zeros((2, N))
    nbars = int(DUR / BAR)
    for b in range(nbars):
        t0 = b * BAR
        root, voicing = CHORDS[b % 4]
        for s in range(16):
            t = t0 + s * STEP
            sc = sect(t)
            swing = STEP * .12 if s % 2 else 0
            tt_ = t + swing
            # drums
            if sc in ('groove1', 'groove2', 'drop', 'full', 'pour'):
                k_on = s in (0, 6, 10) or (sc in ('drop', 'full') and s == 3)
                if k_on: place(drums, kick(.95 if sc != 'pour' else .6), t)
                if s % 2 == 0: place(drums, hat(False, .32 if s % 4 else .42), tt_, pan=.25)
                elif sc in ('groove2', 'drop', 'full'): place(drums, hat(False, .16), tt_, pan=.3)
                if s == 14 and sc in ('drop', 'full'): place(drums, hat(True, .22), tt_, pan=.3)
                if s in (4, 12) and sc in ('groove2', 'drop', 'full'): place(drums, snare(.62), t, pan=-.05)
                if sc == 'groove2' and s % 2: place(perc, shaker(.35), tt_, pan=-.4)
            if sc == 'build':
                # snare roll and kick pulse tightening into the drop
                k = (t - 20) / 2
                if s % (4 if k < .5 else 2 if k < .85 else 1) == 0: place(drums, snare(.18 + .4 * k), t, pan=-.05)
            # bass: funk line with octave pops
            if sc in ('groove1', 'groove2', 'drop', 'full', 'pour'):
                pat = {0: (0, .32), 3: (12, .1), 6: (0, .2), 7: (7, .1), 10: (0, .28), 13: (10, .1), 14: (12, .12)}
                if s in pat:
                    o, d = pat[s]
                    m = root + o
                    g = .55 if sc != 'pour' else .4
                    if sc == 'groove1' and s not in (0, 6, 10): continue
                    place(bass, bass_note(m, d, g, 1.0 if sc in ('drop', 'full') else .7), tt_)
            # keys: off-beat stabs; sustained in the breakdown and the end
            if sc in ('groove2', 'drop', 'full') and s in (2, 6, 11, 14):
                for i, m in enumerate(voicing):
                    place(keys, ep_note(m, .22, .28), tt_ + i * .006)
            if sc == 'groove1' and s in (6, 14) and b >= 3:
                for i, m in enumerate(voicing):
                    place(keys, ep_note(m, .3, .22), tt_ + i * .008)
            if sc == 'pour' and s in (0, 8):
                for i, m in enumerate(voicing):
                    place(keys, ep_note(m + 12 if i > 1 else m, .9, .16), tt_ + i * .03)
        # pads
        sc0 = sect(t0)
        if sc0 in ('under',):
            place(pads, pad_chord([root - 12] + voicing, BAR + .4, .42, 900), t0)
        if sc0 in ('drop', 'full') and b % 2 == 0:
            place(pads, pad_chord(voicing, BAR * 2, .12, 2200), t0)
    # intro: low D drone and a breath of the progression
    place(pads, pad_chord([26, 38, 57], 4.6, .4, 500), 0.0)
    # breakdown arpeggio, filtered later
    for k in range(20):
        t = 15 + k * STEP * 2
        root, voicing = CHORDS[int(t / BAR) % 4]
        place(keys, ep_note(voicing[k % 4] + 12, .6, .12), t)
    # outro: resolve on Dmaj9 with a slow EP spread
    for i, m in enumerate([38, 50, 54, 57, 61, 64, 69]):
        place(keys, ep_note(m, 4.2, .2 if m > 45 else .14), 55.0 + i * .045)
    place(pads, pad_chord([38, 54, 57, 61, 64], 5.0, .35, 1600), 55.0)
    place(bass, bass_note(26, 3.5, .5, .5), 55.0)
    # brand motif as a pluck hook in the drop and the full groove (D-A-D, echoing the sonic logo)
    for t in (24.0, 32.0, 40.0, 48.0):
        for k, m in enumerate([62, 69, 74]):
            place(keys, np.stack([pluck(m, .16)] * 2), t + 1.25 + k * STEP * 1.5, )
    return drums, bass, keys, pads, perc

# ----------------------------------------------------------------- sound design on picture
def design():
    S = lambda x, f, g=1.0, pan=0.0, rev=.15: place(sfx, x, fr(f), g, pan, rev)
    # SCENE 01
    S(rumble(4.3, .35), 0, 1, 0, 0)
    S(crystal(.6), SY['dropAppear'], .8, -.05, .5)
    S(reverse_breath(1.25, .55), SY['impact'] - 38, 1, 0, .2)
    S(droplet(1250, .9), SY['impact'] - 1, 1, 0, .35)
    S(filt(noise(.9), 'bp', (300, 5000)) * env_exp(.9, 6), SY['impact'], .55, 0, .5)
    S(bass_hit(.7), SY['impact'], 1, 0, .1)
    S(whoosh(.7, 200, 1400, .25), SY['goodMorning'] - 6, 1, 0, .3)
    S(glass(1175, .35, 1.8), SY['goodMorning'], 1, 0, .5)
    # SCENE 02
    S(wind(5.3, .3), 118, 1, 0, .1)
    S(paper(1.2, .25), 112, 1, .3, .1)
    for f, pan in ((SY['itStarts'], -.1), (SY['withABean'], .2)):
        S(wood(70, .5), f, 1, pan, .3); S(slam(.3), f, 1, pan, .2)
    S(whoosh(1.1, 250, 2600, .45), 200, 1, -.6, .2); S(whoosh(1.1, 250, 2600, .3), 206, 1, .6, .2)
    for k in range(14):
        S(wood(rng.uniform(300, 700), .18), 150 + k * 7, 1, rng.uniform(-.7, .7), .2)
    S(riser(.6, .45), 244, 1, 0, .2)
    S(filt(noise(.35), 'bp', (800, 6000)) * env_exp(.35, 12), SY['crack'], .7, 0, .3)
    # SCENE 03
    for k in range(10): S(wood(rng.uniform(500, 900), .3), 272 + k * 1.7, 1, -.6, .2)  # rattling down the chute
    S(filt(noise(.4), 'bp', (200, 900)) * adsr(.4, .05, .1, .7, .1), 288, .4, -.5, .1)  # rolling
    S(wood(130, 1.0), SY['beanTrigger'], 1, -.45, .25)
    S(whoosh(1.1, 400, 3000, .3), 306, 1, -.3, .2)
    for i, f in enumerate(SY['chain']):
        S(click(2800 + 120 * i, .3), f, 1, -.3 + i * .09, .15)
        S(wood(220, .22), f, 1, -.3 + i * .09, .1)
    for i in range(4): S(lock(.18), 330 + i * 3, 1, .05 + i * .05, .15)
    for k in range(24): S(click(5200, .1), 345 + k * 2.5, 1, .35, .05)  # dial ticks
    for k in range(11): S(click(1900 + k * 40, .16), 330 + k * 2, 1, -.4 + k * .08, .1)   # GOOD THINGS
    for k in range(11): S(click(2100 + k * 40, .16), 390 + k * 2, 1, -.4 + k * .08, .1)   # TAKE TIME.
    S(filt(noise(.5), 'bp', (2500, 9000)) * adsr(.5, .02, .1, .5, .2), SY['waterUp'], .3, .5, .2)
    S(bubbles(2.4, 18, .35, 500, 1300), SY['waterUp'], 1, .55, .3)
    S(bubbles(1.6, 10, .3, 250, 600), 400, 1, .55, .4)
    S(lock(.45), 405 + 12, 1, .55, .3)
    # SCENE 04
    S(filt(noise(5.4), 'low', 420) * .5 * adsr(5.4, .6, .2, .8, 1.0), 440, .5, 0, .2)
    S(bubbles(4.5, 5, .28, 200, 520), 450, 1, -.2, .6)
    S(np.sin(2 * np.pi * 73.4 * tt(4.5)) * adsr(4.5, 1.2, .5, .7, 1.5) * .25, 455, 1, 0, .3)
    S(whoosh(2.0, 120, 600, .2), SY['slow'] - 20, 1, -.3, .5)
    S(whoosh(2.0, 120, 600, .2), SY['brewed'] - 20, 1, .3, .5)
    # SCENE 05
    S(reverse_breath(2.0, .5), SY['burst'] - 60, 1, 0, .2)
    S(riser(2.0, .55), SY['burst'] - 60, 1, 0, .1)
    for k in range(40): S(wood(rng.uniform(600, 1400), .12), 600 + k * 1.4, 1, rng.uniform(-.8, .8), .1)
    S(bass_hit(.75, 2.6), SY['burst'], 1, 0, .1)
    S(slam(.4), SY['burst'], 1, 0, .25)
    S(filt(noise(1.2), 'bp', (500, 7000)) * env_exp(1.2, 3.5), SY['burst'], .45, 0, .4)
    for k in range(26): S(wood(rng.uniform(500, 1300), .2), SY['burst'] + 2 + k * 1.1, 1, rng.uniform(-.9, .9), .1)
    S(glass(980, .5, 2.4), SY['burst'] + 6, 1, 0, .5)
    for f in SY['macro']: S(whoosh(.35, 800, 5000, .25), f - 4, 1, 0, .1); S(click(6000, .15), f, 1, 0, .1)
    S(glass(1500, .3, 1.6), 700, 1, .2, .4)
    S(wood(85, .7), SY['land'], 1, 0, .3)
    S(slam(.45), SY['dailyBrew'], 1, -.55, .2); S(slam(.45), SY['dailyBrew'] + 3, 1, .55, .2)
    # SCENE 06
    S(whoosh(1.2, 200, 3500, .45, rev=True), SY['portal'] - 2, 1, 0, .3)
    S(glass(1320, .4, 1.6), SY['portal'] + 30, 1, 0, .5)
    for k in range(8): S(wood(rng.uniform(800, 1300), .45), SY['classicWord'] + k * 2.5 + 3, 1, -.55, .15)   # beans
    for k in range(9): S(wood(rng.uniform(240, 380), .5), SY['hazelnutWord'] + k * 2.2 + 12, 1, .55, .2)     # shells
    S(whoosh(.9, 300, 2000, .3), 836, 1, -.6, .2); S(whoosh(.9, 300, 2000, .3), 866, 1, .6, .2)
    S(np.stack([pluck(74, .25)] * 2).mean(0), SY['mood'], 1, 0, .4)
    S(whoosh(1.0, 400, 6000, .5, rev=True), 956, 1, 0, .2)
    # SCENE 07
    S(ice_clink(2900, .9), 992 + 13, 1, -.1, .5)
    for i, f in enumerate([1004 + 6, 1010 + 13, 1016 + 13, 1022 + 13]):
        S(ice_clink(2400 + 230 * i, .85), f, 1, -.25 + i * .1, .5)
    S(ratchet(.35, 7, .6), 1046, 1, .45, .2)
    S(pour_sound(2.1, .7), SY['pourStart'], 1, -.15, .25)
    S(glass(620, .35, 2.0), SY['pourStart'] + 2, 1, -.15, .4)
    for k in range(6): S(ice_clink(3000 + 200 * k, .25), 1072 + k * 9, 1, -.2, .3)
    S(whoosh(.8, 300, 2400, .3), 1134, 1, 0, .3)
    S(glass(1760, .4, 1.6), SY['enjoy'] + 10, 1, 0, .5)
    # SCENE 08
    for i, f in enumerate([1170] + SY['sixBottles'][:5]):
        S(glass(820 + 70 * i, .55, .9), f, 1, -.5 + i * .2, .3); S(wood(150, .6), f, 1, -.5 + i * .2, .2)
    S(lock(1.0), SY['sixLock'], 1, 0, .4)
    S(whoosh(.8, 500, 5000, .4), 1302, 1, 0, .2)
    # SCENE 09
    S(paper(1.5, .45), 1322, 1, 0, .2)
    S(whoosh(1.2, 200, 1800, .3), 1340, 1, -.4, .3); S(whoosh(1.2, 200, 1800, .3), 1350, 1, .4, .3)
    for k, f in enumerate([1366, 1370, 1376, 1382, 1388, 1394]): S(ui_click(1400 + 80 * k, .3), f, 1, -.5 + k * .2, .2)
    S(ui_click(900, .5), 1404 + 14, 1, .1, .1); S(whoosh(.9, 150, 900, .3), 1418, 1, -.3, .1); S(ui_click(800, .4), 1404 + 40, 1, -.2, .1)
    S(ui_click(1700, .55), 1404 + 68, 1, .7, .2); S(glass(2200, .3, 1.2), 1404 + 70, 1, .7, .4)
    S(whoosh(1.4, 120, 700, .3), 1404 + 112, 1, 0, .1)
    for f in (1404 + 162, 1404 + 176): S(ui_click(1900, .55), f, 1, .2, .15); S(glass(2600, .15, .8), f + 1, 1, .2, .3)
    S(whoosh(.3, 1000, 6000, .2), 1592, 1, -.2, .1); S(whoosh(.3, 1000, 6000, .2), 1622, 1, .2, .1)
    S(pour_sound(1.1, .25), 1622, 1, .3, .3)
    # SCENE 10
    S(whoosh(1.0, 150, 4000, .6, rev=True), 1640, 1, 0, .3)
    S(bass_hit(.7, 3.0), 1658, 1, 0, .2)
    for k in range(12): S(glass(2600 + 180 * k, .05, .9), 1694 + k * 4, 1, -.6 + k * .1, .6)  # sweep sparkle
    # sonic logo: low bean impact, bright glass clink, warm synth note
    S(wood(78, 1.0) * 1.2, SY['sonicLogo'][0], 1, 0, .35)
    S(glass(2349, .85, 2.2), SY['sonicLogo'][1], 1, 0, .6)
    warm = ep_note(74, 2.8, 1.0).mean(0) + pad_chord([74], 2.8, .6, 2400).mean(0)
    S(warm * .9, SY['sonicLogo'][2], 1, 0, .6)
    S(ui_click(1300, .3), SY['cta'], 1, .6, .2)
    S(droplet(1200, .7), 1787, 1, 0, .7)

# ----------------------------------------------------------------- reverb & mix
def reverb(x, rt60=1.8, wet=1.0, seed=7):
    r = np.random.default_rng(seed)
    n = int(rt60 * SR)
    t = np.arange(n) / SR
    decay = np.exp(-6.91 * t / rt60)
    ir = np.stack([r.standard_normal(n) * decay, r.standard_normal(n) * decay])
    ir[:, :int(.012 * SR)] *= np.linspace(0, 1, int(.012 * SR))
    ir = np.stack([filt(ir[0], 'low', 6500), filt(ir[1], 'low', 6000)])
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    y = np.stack([signal.fftconvolve(x[0], ir[0])[:x.shape[1]], signal.fftconvolve(x[1], ir[1])[:x.shape[1]]])
    return y * wet

def automation(points):
    """Piecewise-linear gain curve from (time, value) points."""
    t = np.arange(N) / SR
    xs, ys = zip(*points)
    return np.interp(t, xs, ys)

def main():
    out = os.path.join(HERE, 'out'); os.makedirs(out, exist_ok=True)
    drums, bass, keys, pads, perc = score()
    mus = drums * .9 + bass * .8 + keys * .85 + pads * .7 + perc * .6
    mus += reverb(keys * .35 + pads * .2 + drums * .06, 1.6, .55, 3)
    # underwater: the music is muffled for scene 04, with near silence before the reveal
    under = automation([(0, 0), (14.6, 0), (15.2, 1), (19.4, 1), (19.9, 1), (20.0, 0), (60, 0)])
    lp = np.stack([filt(mus[0], 'low', 330, 4), filt(mus[1], 'low', 330, 4)])
    mus = mus * (1 - under) + lp * under * 1.25
    lvl = automation([(0, .9), (14.8, 1), (15.4, .8), (19.0, .7), (19.55, .05), (20.0, .05), (20.3, .55), (21.9, .9), (22.0, 1), (33, 1), (33.4, .72), (38.8, .72), (39.2, 1), (55, 1), (60, 1)])
    mus *= lvl
    design()
    fx = sfx + reverb(send, 2.1, .7, 11)
    # gentle sidechain: music dips under the big physical moments
    env = np.abs(fx).max(axis=0)
    env = signal.lfilter([1 - .9995], [1, -.9995], env)
    duck = 1 - np.clip(env * 1.4, 0, .4)
    mus *= duck
    # final tail: let the last chord and the drop ring out
    fade = automation([(0, 1), (59.4, 1), (60, .0)])
    mus *= fade; fx *= automation([(0, 1), (59.75, 1), (60, 0)])
    # stems and mix
    mix = mus + fx
    mix = np.stack([filt(mix[0], 'high', 25), filt(mix[1], 'high', 25)])
    sf.write(os.path.join(out, 'music_raw.wav'), mus.T.astype(np.float32), SR, subtype='FLOAT')
    sf.write(os.path.join(out, 'sfx_raw.wav'), fx.T.astype(np.float32), SR, subtype='FLOAT')
    sf.write(os.path.join(out, 'mix_raw.wav'), mix.T.astype(np.float32), SR, subtype='FLOAT')
    print('raw peak', np.abs(mix).max())

if __name__ == '__main__':
    main()
