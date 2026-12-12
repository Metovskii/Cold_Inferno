"""Cold Inferno v0.9.4: main menu music (S_Music_Menu.wav): a howling winter wind with a very soft, slow pad
underneath (A minor, long chords), a low drone and a few distant bells. Seamless loop."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

SR = 44100
LOOP = 64.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "SourceArt", "ColdInferno", "Audio", "S_Music_Menu.wav"))
rng = np.random.default_rng(11)
N = int(SR * LOOP)
t = np.arange(N) / SR


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def loop_lfo(cycles, phase=0.0):
    return np.sin(2 * np.pi * cycles * t / LOOP + phase)


# --- wind: band-passed noise whose centre sweeps slowly (the howl), in short blocks so the filter can move
def howl(seed, base, depth, cycles, gain):
    r = np.random.default_rng(seed)
    noise = r.standard_normal(N + SR)
    out = np.zeros(N)
    block = 2048
    centre = base * (1 + depth * (0.5 + 0.5 * loop_lfo(cycles, seed)))
    zi = None
    for s in range(0, N, block):
        c = float(centre[s])
        sos = butter(2, [c * 0.82, c * 1.18], "band", fs=SR, output="sos")
        seg = noise[s:s + block]
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        y, zi = sosfilt(sos, seg, zi=zi)  # filter state carried on: no clicks between blocks
        out[s:s + len(y)] = y[:N - s]
    out /= np.abs(out).max() + 1e-9
    gust = 0.35 + 0.65 * (0.5 + 0.5 * loop_lfo(cycles * 1.5, seed * 2)) * (0.6 + 0.4 * loop_lfo(cycles * 3.7, seed))
    return out * gust * gain


windL = howl(1, 420, 0.8, 4, 0.30) + howl(2, 900, 0.6, 6, 0.12)
windR = howl(3, 460, 0.8, 4, 0.30) + howl(4, 840, 0.6, 5, 0.12)
# broadband rush under the howl
rush = sosfilt(butter(2, [150, 2500], "band", fs=SR, output="sos"), rng.standard_normal(N))
rush = rush / np.abs(rush).max() * 0.08 * (0.6 + 0.4 * loop_lfo(3))
windL += rush
windR += np.roll(rush, 3000)

# --- soft pad: Am(add9) - Fmaj7 - C - Em7, 16 s each
chords = [[45, 52, 57, 59, 60], [41, 48, 53, 57, 64], [48, 55, 60, 64, 67], [40, 47, 52, 55, 62]]
padL = np.zeros(N); padR = np.zeros(N)
CH = 16.0
for k, notes in enumerate(chords):
    start = int(k * CH * SR) - int(3 * SR)
    n = int((CH + 6) * SR)
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / 4.0) ** 2 * np.minimum(1, (n / SR - tt) / 4.0) ** 2
    for j, m in enumerate(notes):
        f = hz(m)
        v = np.zeros(n)
        for d in (-0.002, 0.0, 0.002):
            for h in (1, 2, 3):
                v += np.sin(2 * np.pi * f * (1 + d) * h * tt + rng.uniform(0, 6.28)) / h ** 2
        v *= env * 0.05
        idx = (np.arange(n) + start) % N
        pan = 0.25 + 0.5 * j / (len(notes) - 1)
        np.add.at(padL, idx, v * (1 - pan))
        np.add.at(padR, idx, v * pan)
lp = butter(2, 1200, "low", fs=SR, output="sos")
padL = sosfilt(lp, padL); padR = sosfilt(lp, padR)

# --- drone and a few distant bells
drone = np.sin(2 * np.pi * hz(33) * t) * 0.07 * (0.8 + 0.2 * loop_lfo(2))
bellL = np.zeros(N); bellR = np.zeros(N)
for s in np.arange(5.0, LOOP, 9.5):
    f = hz(int(rng.choice([69, 72, 76, 79, 81])))
    n = int(4 * SR); tt = np.arange(n) / SR
    v = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 3)) * np.exp(-tt * 1.2) * 0.035
    idx = (np.arange(n) + int(s * SR)) % N
    p = rng.uniform(0.25, 0.75)
    np.add.at(bellL, idx, v * (1 - p)); np.add.at(bellR, idx, v * p)

L = windL + padL + drone + bellL
R = windR + padR + drone + bellR

# --- long reverb, wrapped around the loop
ir_n = int(4.0 * SR)
irt = np.arange(ir_n) / SR
out = []
for ch, seed in ((L, 21), (R, 22)):
    ir = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-irt * 1.6)
    ir[0] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = fftconvolve(ch, ir)
    w = wet[:N].copy()
    w[:len(wet) - N] += wet[N:]
    out.append(ch * 0.6 + w * 0.5)
mix = np.stack(out, axis=1)
F = SR
fade = np.sqrt(np.linspace(0, 1, F))[:, None]
mix[:F] = mix[:F] * fade + mix[N - F:N] * np.sqrt(1 - fade ** 2)
mix = mix[:N - F]
mix /= np.abs(mix).max() / 0.6
wavfile.write(OUT, SR, (mix * 32767).astype(np.int16))
print("menu music ->", OUT, f"{len(mix) / SR:.0f}s")
