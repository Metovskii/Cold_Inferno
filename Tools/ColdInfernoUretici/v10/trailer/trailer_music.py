"""Cold Inferno epic trailer cue (D minor, 100 BPM, 44.1 kHz stereo), synthesized from scratch:

    intro    0.0 - 9.6   drone, low choir, sub booms, a ticking pulse
    build    9.6 - 19.2  choir and strings rise, taiko accelerate, riser, a breath of silence
    drop    19.2 - 38.4  taiko groove, spiccato strings, brass theme, choir chords i-VI-III-VII, braams
    climax  38.4 - 43.2  half time: drums out, everything held, huge braam (slow-motion section)
    final   44.0 -       last hit and a long tail under the logo

    python trailer_music.py [seconds]   -> trailer_music.wav + cues.json (section times for trailer_edit.py)
"""
import json
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 50.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)
L = np.zeros(N)
R = np.zeros(N)

BPM = 100.0
beat = 60 / BPM
bar = beat * 4
build = bar * 4          # 9.6
drop = bar * 8           # 19.2
climax = bar * 16        # 38.4
gap = bar * 18           # 43.2
final = gap + 0.8        # 44.0


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def add(sig, start, pan=0.5, gain=1.0):
    i = int(start * SR)
    n = min(len(sig), N - i)
    if n <= 0 or i < 0:
        return
    L[i:i + n] += sig[:n] * gain * np.cos(pan * np.pi / 2) * 1.414
    R[i:i + n] += sig[:n] * gain * np.sin(pan * np.pi / 2) * 1.414


def adsr(n, a, r, sustain=1.0):
    """Attack a seconds, hold, release r seconds at the end."""
    e = np.full(n, sustain)
    A = min(n, int(a * SR))
    Rn = min(n - A, int(r * SR))
    if A:
        e[:A] = np.linspace(0, sustain, A)
    if Rn:
        e[n - Rn:] *= np.linspace(1, 0, Rn)
    return e


def decay(n, a, d):
    e = np.exp(-np.arange(n) / SR / d)
    A = int(a * SR)
    if A:
        e[:A] *= np.linspace(0, 1, A)
    return e


def saw(f, n, voices=(-0.008, -0.003, 0.0, 0.004, 0.009), vib=0.0):
    tt = np.arange(n) / SR
    s = np.zeros(n)
    for d in voices:
        ph = tt * f * (1 + d)
        if vib:
            ph += vib * np.sin(2 * np.pi * 5.2 * tt + rng.random() * 6) / (2 * np.pi * 5.2) * f
        s += 2 * ((ph + rng.random()) % 1) - 1
    return s / len(voices)


def filt(x, kind, fc, order=2):
    return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), x)


def sweep_lp(x, f0, f1, blk=1024):
    """Low-pass whose cutoff moves geometrically from f0 to f1 over the signal."""
    out = np.zeros_like(x)
    cut = np.geomspace(f0, f1, len(x))
    for k in range(0, len(x), blk):
        out[k:k + blk] = filt(x[k:k + blk], "low", min(cut[k], SR * 0.45))
    return out


# --- instruments
def choir(notes, start, dur, gain=1.0, vowel="ah", pan_spread=0.35):
    """Formant-filtered unison saws with vibrato: a wordless choir chord."""
    n = int(dur * SR)
    formants = {"ah": ((800, 1.0), (1150, 0.6), (2900, 0.25)), "oh": ((450, 1.0), (800, 0.5), (2830, 0.15))}[vowel]
    for i, m in enumerate(notes):
        src = saw(hz(m), n, vib=0.004)
        v = np.zeros(n)
        for f, a in formants:
            v += filt(src, "band", (f * 0.85, f * 1.15)) * a
        pan = 0.5 + pan_spread * (i / max(1, len(notes) - 1) - 0.5) * 2
        add(v * adsr(n, dur * 0.35, dur * 0.3), start, pan, gain * 0.9)


def strings_pad(notes, start, dur, gain=1.0, bright=2500):
    n = int(dur * SR)
    for i, m in enumerate(notes):
        s = filt(saw(hz(m), n, vib=0.003), "low", bright)
        add(s * adsr(n, dur * 0.4, dur * 0.25), start, 0.25 + 0.5 * (i % 2), gain * 0.35)


def spiccato(m, start, gain=1.0, pan=0.5):
    n = int(beat / 4 * SR)
    s = filt(saw(hz(m), n, voices=(-0.004, 0.0, 0.005)), "low", 3500) * decay(n, 0.003, 0.06)
    add(s, start, pan, gain)


def brass(m, start, dur, gain=1.0):
    """Horns: octave-doubled saws, the filter opens on the attack (the 'blat')."""
    n = int(dur * SR)
    src = saw(hz(m), n) * 0.6 + saw(hz(m - 12), n) * 0.5
    cut = np.concatenate([np.geomspace(400, 2600, min(n, int(0.12 * SR))),
                          np.geomspace(2600, 1200, max(0, n - int(0.12 * SR)))])
    out = np.zeros(n)
    for k in range(0, n, 512):
        out[k:k + 512] = filt(src[k:k + 512], "low", cut[k])
    add(out * adsr(n, 0.05, min(0.6, dur * 0.4)), start, 0.5, gain * 0.55)


def braam(root, start, length=3.0, gain=1.0):
    """Wall of low brass, filter closing, plus a sub drop."""
    n = int(length * SR)
    s = np.zeros(n)
    for m, a in ((root - 12, 0.9), (root, 1.0), (root + 7, 0.6), (root + 12, 0.45), (root + 15, 0.25)):
        s += saw(hz(m), n) * a
    out = sweep_lp(s, 3200, 200) * decay(n, 0.015, length * 0.45)
    add(out, start, 0.5, gain * 0.5)
    sub_n = int(2.0 * SR)
    sub = np.sin(2 * np.pi * np.cumsum(np.geomspace(80, 30, sub_n)) / SR) * decay(sub_n, 0.002, 0.7)
    add(sub, start, 0.5, gain * 1.0)


def taiko(start, gain=1.0, f0=90, pan=None):
    n = int(1.1 * SR)
    body = np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f0 * 0.5, n)) / SR) * decay(n, 0.001, 0.28)
    skin = filt(rng.standard_normal(n), "band", (120, 1600)) * decay(n, 0.0005, 0.035) * 0.7
    add(body + skin, start, 0.5 + rng.uniform(-0.2, 0.2) if pan is None else pan, gain)


def ensemble_hit(start, gain=1.0):
    """Big orchestral hit: taiko stack + noise crash + short brass stab."""
    for f, p in ((60, 0.5), (75, 0.3), (75, 0.7)):
        taiko(start, gain * 0.8, f, p)
    n = int(2.5 * SR)
    crash = filt(rng.standard_normal(n), "high", 3000) * decay(n, 0.001, 0.8)
    add(crash, start, 0.5, gain * 0.25)


def rattle(start, gain=0.4):
    n = int(0.25 * SR)
    add(filt(rng.standard_normal(n), "band", (1500, 7000)) * decay(n, 0.001, 0.06), start, 0.5, gain)


def riser(start, end, gain=1.0):
    n = int((end - start) * SR)
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    cut = np.geomspace(300, 12000, n)
    for k in range(0, n, 1024):
        out[k:k + 1024] = filt(nz[k:k + 1024], "band", (cut[k] * 0.7, min(cut[k] * 1.4, SR * 0.45)))
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(110, 880, n)) / SR) * 0.3
    add((out + tone) * np.linspace(0, 1, n) ** 3, start, 0.5, gain)


def reverse_cymbal(end, length=1.6, gain=0.4):
    n = int(length * SR)
    c = filt(rng.standard_normal(n), "high", 4000) * np.linspace(0, 1, n) ** 2.5
    add(c, end - length, 0.5, gain)


# --- harmony (D minor)
Dm, Bb, F, C, A, Gm = [50, 57, 62, 65], [46, 58, 62, 65], [53, 57, 60, 65], [48, 55, 60, 64], [45, 57, 61, 64], [43, 55, 58, 62]
drop_prog = [Dm, Bb, F, C, Dm, Bb, Gm, A]

# --- intro: drone, low choir, booms, ticking pulse
drone_n = int(gap * SR)
drone = filt(saw(hz(26), drone_n), "low", 160) * 0.5 + np.sin(2 * np.pi * hz(38) * t[:drone_n]) * 0.3
drone *= np.clip(t[:drone_n] / 4, 0, 1) * np.clip((gap - t[:drone_n]) / 0.2, 0, 1)
add(drone, 0, 0.5, 0.7)
choir([38, 45, 50], 0.0, build, 0.45, "oh")
for at in (0.0, bar * 2):
    braam(38, at, 4.0, 0.8)
x = bar * 1
while x < build - 0.01:   # clock-like tick on every beat, like time running out
    rattle(x, 0.12)
    x += beat

# --- build: choir and strings rise, taiko accelerate
choir([50, 57, 62, 65], build, bar * 2, 0.6)
choir([46, 58, 62, 65], build + bar * 2, bar, 0.7)
choir([45, 57, 61, 64, 69], build + bar * 3, bar, 0.8)
strings_pad([62, 65, 69], build, bar * 2, 0.8, 1800)
strings_pad([58, 62, 65], build + bar * 2, bar, 0.9, 2400)
strings_pad([57, 61, 64, 69], build + bar * 3, bar, 1.0, 3200)
x = build
while x < drop - beat * 0.5:
    p = (x - build) / (drop - build)
    taiko(x, 0.35 + 0.55 * p, 95)
    step = beat if p < 0.5 else beat / 2 if p < 0.85 else beat / 4
    x += step
for k in range(4):   # an ostinato that enters half way and climbs
    if k >= 2:
        for i in range(16):
            spiccato([50, 53, 57, 53][i % 4] + (k - 2) * 2, build + k * bar + i * beat / 4, 0.25 + 0.1 * k, 0.3 + 0.4 * (i % 2))
riser(build + bar * 2, drop - 0.35, 0.35)
reverse_cymbal(drop - 0.3, 2.0, 0.35)
breath = (t > drop - 0.3) & (t < drop)

# --- drop: full force
for b, chord in enumerate(drop_prog + drop_prog):
    at = drop + b * bar
    if at >= climax - 0.01:
        break
    choir([m + 12 for m in chord[1:]], at, bar, 0.75)
    strings_pad([m + 12 for m in chord[1:]], at, bar, 0.6, 4000)
    root = chord[0]
    for i in range(16):   # spiccato: root-fifth-octave pattern in the low register
        m = root + [0, 7, 12, 7, 0, 7, 12, 15, 0, 7, 12, 7, 0, 7, 10, 12][i]
        spiccato(m, at + i * beat / 4, 0.32, 0.25 if i % 2 else 0.75)
    for o in (0, 0.75, 1.5, 2.0, 2.5, 3.0, 3.25, 3.5):
        big = o in (0, 2.0)
        taiko(at + o * beat, 1.0 if big else 0.6, 70 if big else 125)
    rattle(at + beat, 0.3)
    rattle(at + beat * 3, 0.38)
    if b % 2 == 0:
        braam(root + 12 if root < 45 else root, at, bar * 1.6, 0.75)
ensemble_hit(drop, 1.3)
ensemble_hit(drop + bar * 8, 1.1)
theme = [(62, 2), (65, 1), (64, 1), (62, 2), (57, 2), (58, 3), (60, 1), (62, 4),
         (69, 2), (67, 1), (65, 1), (64, 2), (60, 2), (62, 3), (61, 1), (62, 4)]
x = drop + bar * 2
for m, d in theme:
    if x >= climax - 0.01:
        break
    brass(m, x, d * beat * 0.98, 0.9)
    x += d * beat

# --- climax: half time, drums out, everything held (slow-motion section)
choir([62, 69, 74, 77], climax, bar * 2, 1.0)
choir([46, 58, 65, 70], climax, bar * 2, 0.7)
strings_pad([74, 77, 81], climax, bar * 2, 1.0, 5000)
brass(62, climax, bar, 1.1)
brass(65, climax + bar, bar * 0.95, 1.1)
braam(38, climax, bar * 2, 1.3)
ensemble_hit(climax, 1.4)
taiko(climax + bar, 1.3, 60, 0.5)
riser(climax + bar, gap - 0.05, 0.4)
silence = (t > gap) & (t < final)

# --- final hit and tail under the logo
braam(38, final, 6.0, 1.6)
ensemble_hit(final, 1.6)
choir([50, 57, 62, 65, 69], final, 5.5, 0.9)

# --- reverb, master
ir_n = int(3.2 * SR)
irt = np.arange(ir_n) / SR
mix = []
for ch, seed in ((L, 1), (R, 2)):
    ir = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-irt * 1.8)
    ir[: int(0.02 * SR)] = 0   # pre-delay
    ir /= np.sqrt((ir ** 2).sum())
    wet = fftconvolve(ch, ir)[:N]
    mix.append(ch * 0.72 + wet * 0.42)
mix = np.stack(mix, 1)
mix[breath] *= 0.05
mix[silence] *= 0.04
mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.7) / 1.3))   # glue / soft clip
mix /= np.abs(mix).max() / 0.92
mix *= np.clip((DUR - t) / 2.5, 0, 1)[:, None]
wavfile.write("trailer_music.wav", SR, (mix * 32767).astype(np.int16))
json.dump({"bar": bar, "beat": beat, "build": build, "drop": drop, "climax": climax, "gap": gap, "final": final,
           "total": DUR}, open("cues.json", "w"))
print("ok", DUR)
