"""Cold Inferno v0.9.3: looping ambient track for the chapter review screen (S_Music_Review.wav).
Slow icy pads (D minor), sparse celesta bells, a soft drone and wind, in a long synthetic reverb.
The reverb tail is wrapped around so the loop is seamless."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
LOOP = 48.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "SourceArt", "ColdInferno", "Audio", "S_Music_Review.wav"))
rng = np.random.default_rng(7)
N = int(SR * LOOP)
TAIL = int(SR * 6.0)


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12.0)


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) ** 2
    e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e


def pad_voice(f, n, detune):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for d in (-detune, 0.0, detune):
        ff = f * (1 + d)
        for h in range(1, 7):
            out += np.sin(2 * np.pi * ff * h * t + rng.uniform(0, 6.28)) / h ** 1.6
    # slow shimmer
    return out * (0.8 + 0.2 * np.sin(2 * np.pi * 0.11 * t + rng.uniform(0, 6.28)))


left = np.zeros(N + TAIL)
right = np.zeros(N + TAIL)

# --- pads: Dm9, Bbmaj7, Fmaj7, Csus2 (6 s each, two passes), overlapping 1.5 s crossfades
chords = [[50, 57, 60, 64, 65], [46, 53, 57, 62, 65], [41, 53, 57, 60, 64], [48, 55, 60, 62, 67]]
CH = 6.0
for k in range(int(LOOP / CH)):
    notes = chords[k % 4]
    start = int(k * CH * SR) - int(1.5 * SR)
    n = int((CH + 3.0) * SR)
    e = env_adsr(n, 2.0, 2.5)
    for j, m in enumerate(notes):
        v = pad_voice(hz(m), n, 0.0018) * e * (0.11 if j else 0.15)
        pan = 0.3 + 0.4 * (j / max(1, len(notes) - 1))
        idx = (np.arange(n) + start) % (N)  # wrap into the loop
        np.add.at(left, idx, v * (1 - pan))
        np.add.at(right, idx, v * pan)

# soften the pads
sos = butter(2, 1800, "low", fs=SR, output="sos")
left[:N] = sosfilt(sos, left[:N])
right[:N] = sosfilt(sos, right[:N])

# --- drone (D2 + A2), barely audible
t = np.arange(N) / SR
drone = (np.sin(2 * np.pi * hz(38) * t) * 0.10 + np.sin(2 * np.pi * hz(45) * t) * 0.05) * (0.85 + 0.15 * np.sin(2 * np.pi * t / LOOP * 2))
left[:N] += drone
right[:N] += drone

# --- celesta bells: D minor pentatonic, upper octaves, a phrase per chord
scale = [74, 77, 79, 81, 84, 86, 89, 91]
bell = np.zeros(N + TAIL)
bell_r = np.zeros(N + TAIL)
for k in range(int(LOOP / CH)):
    base = k * CH
    steps = rng.choice([0.0, 0.75, 1.5, 2.25, 3.0, 3.75, 4.5, 5.25], size=rng.integers(3, 6), replace=False)
    for s in sorted(steps):
        m = int(rng.choice(scale))
        f = hz(m)
        n = int(3.0 * SR)
        tt = np.arange(n) / SR
        v = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 3)
             + 0.12 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt * 6)) * np.exp(-tt * 1.6) * 0.09
        v[:200] *= np.linspace(0, 1, 200)
        st = int((base + s) * SR)
        pan = rng.uniform(0.2, 0.8)
        idx = (np.arange(n) + st) % N
        np.add.at(bell, idx, v * (1 - pan))
        np.add.at(bell_r, idx, v * pan)
left += bell
right += bell_r

# --- wind: band-passed noise with slow gusts
noise = rng.standard_normal(N)
sos_w = butter(2, [250, 1100], "band", fs=SR, output="sos")
wind = sosfilt(sos_w, noise)
gust = 0.5 + 0.5 * np.sin(2 * np.pi * t / LOOP * 3 + 1.0) * np.sin(2 * np.pi * t / LOOP * 5)
wind = wind / np.max(np.abs(wind)) * 0.035 * (0.4 + 0.6 * gust)
left[:N] += wind
right[:N] += np.roll(wind, 2200)

# --- reverb: exponentially decaying noise impulse (3.2 s), wrapped around the loop
ir_n = int(3.2 * SR)
ir_t = np.arange(ir_n) / SR
irL = rng.standard_normal(ir_n) * np.exp(-ir_t * 2.2)
irR = rng.standard_normal(ir_n) * np.exp(-ir_t * 2.2)
irL[0] = irR[0] = 0
irL /= np.sqrt(np.sum(irL ** 2)); irR /= np.sqrt(np.sum(irR ** 2))
dryL, dryR = left[:N].copy(), right[:N].copy()
wetL = fftconvolve(dryL, irL)
wetR = fftconvolve(dryR, irR)
outL = dryL * 0.65
outR = dryR * 0.65
for wet, out in ((wetL, outL), (wetR, outR)):
    w = np.zeros(N)
    w += wet[:N]
    tail = wet[N:]
    w[:len(tail)] += tail  # wrap: the loop continues seamlessly
    out += w * 0.55

mix = np.stack([outL, outR], axis=1)
# seamless loop: the first second is a crossfade from the end, then the last second is dropped
F = SR
w = np.sqrt(np.linspace(0, 1, F))[:, None]
mix[:F] = mix[:F] * w + mix[N - F:N] * np.sqrt(1 - w ** 2)
mix = mix[:N - F]
mix /= np.max(np.abs(mix)) / 0.7
wavfile.write(OUT, SR, (mix * 32767).astype(np.int16))
print("music ->", OUT, f"{LOOP:.0f}s")
