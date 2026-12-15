"""Epic trailer cue, 48 s at 44.1 kHz: drone + braams, taiko build, string ostinato, risers, final hit.
Hit times are exported for the video edit."""
import numpy as np, json, sys
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 48.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(5)
L = np.zeros(N); R = np.zeros(N)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, start, pan=0.5, gain=1.0):
    i = int(start * SR); n = min(len(sig), N - i)
    if n <= 0: return
    L[i:i+n] += sig[:n] * gain * (1 - pan) * 2 ** 0.5 / 1.414 * 1.0
    R[i:i+n] += sig[:n] * gain * pan * 2 ** 0.5 / 1.414 * 1.0
def env(n, a, d):
    e = np.ones(n); A = int(a * SR); e[:A] = np.linspace(0, 1, A) if A else 1
    e *= np.exp(-np.arange(n) / SR / d); return e
def saw(f, n, det=(-0.006, 0, 0.007)):
    tt = np.arange(n) / SR; s = np.zeros(n)
    for d in det: s += 2 * ((tt * f * (1 + d) + rng.random()) % 1) - 1
    return s / len(det)
def lp(x, fc, order=2): return sosfilt(butter(order, fc, 'low', fs=SR, output='sos'), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)

# --- structure (seconds)
BPM = 100.0; beat = 60 / BPM
hits = [0.0, 3.0, 6.0]                          # braams in the intro
build_start, drop = 9.0, 19.2
section_end = 40.0
final = 42.0
# low drone (D) throughout until final
dr = lp(saw(hz(26), N), 180) * 0.35 + np.sin(2*np.pi*hz(38)*t) * 0.25
dr *= np.clip(t / 3, 0, 1) * np.clip((final + 0.2 - t) / 0.3, 0, 1)
add(dr, 0, 0.5, 0.8)
def braam(at, root=38, length=2.8, g=1.0):
    n = int(length * SR); s = np.zeros(n)
    for m, a in ((root, 1.0), (root + 7, 0.6), (root + 12, 0.5), (root - 12, 0.8)):
        s += saw(hz(m), n) * a
    cut = np.linspace(2500, 300, n)
    out = np.zeros(n); blk = 1024
    for k in range(0, n, blk):
        out[k:k+blk] = lp(s[k:k+blk], cut[k])
    out *= env(n, 0.02, 1.3)
    add(out, at, 0.5, 0.55 * g)
    boom = np.sin(2*np.pi*np.cumsum(np.linspace(70, 35, int(1.5*SR)))/SR) * env(int(1.5*SR), 0.002, 0.45)
    add(boom, at, 0.5, 0.9 * g)
for h in hits: braam(h)
def taiko(at, g=1.0, f0=95):
    n = int(0.9 * SR)
    body = np.sin(2*np.pi*np.cumsum(np.linspace(f0, f0*0.55, n))/SR) * env(n, 0.001, 0.22)
    slap = bp(rng.standard_normal(n), 150, 1800) * env(n, 0.0005, 0.03) * 0.6
    add(body + slap, at, 0.5 + rng.uniform(-0.15, 0.15), g)
def snare(at, g=0.5):
    n = int(0.4 * SR); s = bp(rng.standard_normal(n), 900, 6000) * env(n, 0.001, 0.09)
    add(s, at, 0.5, g)
# build: taiko accelerating 9 -> 19.2
tt = build_start; step = beat
while tt < drop - 0.05:
    p = (tt - build_start) / (drop - build_start)
    taiko(tt, 0.35 + 0.3 * p, 90)
    step = beat * (1.0 if p < 0.4 else 0.5 if p < 0.75 else 0.25)
    tt += step
# riser into the drop
n = int((drop - 15.0) * SR)
nz = rng.standard_normal(n); cut = np.geomspace(300, 9000, n); out = np.zeros(n)
for k in range(0, n, 1024): out[k:k+1024] = bp(nz[k:k+1024], cut[k] * 0.7, min(cut[k] * 1.4, 20000))
out *= np.linspace(0, 1, n) ** 2
add(out, 15.0, 0.5, 0.2)
# drop: full groove 19.2 -> 40 with braams every 4 bars, taiko pattern, string ostinato
braam(drop, 38, 3.0, 1.2)
bar = beat * 4
k = 0
x = drop
pattern = [0, 0.75, 1.5, 2.0, 2.5, 3.0, 3.25, 3.5]
while x < section_end - 0.01:
    for o in pattern:
        taiko(x + o * beat, 1.1 if o in (0, 2.0) else 0.7, 85 if o in (0, 2.0) else 120)
    snare(x + 1 * beat, 0.35); snare(x + 3 * beat, 0.45)
    if k % 2 == 1 and x + bar < section_end: braam(x + bar, 38 if (k // 2) % 2 == 0 else 41, 2.6, 0.8)
    x += bar; k += 1
# string ostinato (16ths) on D minor arpeggio, 19.2 -> 40
notes = [62, 65, 69, 65, 62, 65, 69, 72, 62, 65, 69, 65, 60, 64, 67, 64]
st = drop; i = 0
while st < section_end - 0.01:
    m = notes[i % 16] + (0 if (int((st - drop) / bar) % 4) < 2 else -2)
    n = int(beat / 4 * SR * 0.95)
    s = lp(saw(hz(m), n), 3200) * env(n, 0.004, 0.08)
    add(s, st, 0.3 if i % 2 else 0.7, 0.32)
    st += beat / 4; i += 1
# brass melody (slow) over drop
mel = [(62, 2), (65, 2), (69, 3), (67, 1), (65, 2), (64, 2), (62, 4)]
st = drop + bar * 2
for m, d in mel:
    n = int(d * beat * SR)
    s = lp(saw(hz(m - 12), n) * 0.6 + saw(hz(m), n) * 0.4, 1400) * env(n, 0.06, d * beat * 1.5)
    add(s, st, 0.5, 0.25); st += d * beat
    if st > section_end: break
# silence gap then final hit + logo
riser2 = rng.standard_normal(int(2 * SR)); out = np.zeros(len(riser2)); cut = np.geomspace(400, 12000, len(riser2))
for k in range(0, len(out), 1024): out[k:k+1024] = bp(riser2[k:k+1024], cut[k]*0.7, min(cut[k]*1.4, 20000))
add(out * np.linspace(0, 1, len(out)) ** 3, final - 2.0, 0.5, 0.3)
mute = (t > section_end + 0.05) & (t < final)
braam(final, 38, 6.0, 1.5)
taiko(final, 1.4, 70)
# reverb
ir_n = int(2.5 * SR); irt = np.arange(ir_n) / SR
out = []
for ch, seed in ((L, 1), (R, 2)):
    ir = np.random.default_rng(seed).standard_normal(ir_n) * np.exp(-irt * 2.2); ir[0] = 0; ir /= np.sqrt((ir**2).sum())
    w = fftconvolve(ch, ir)[:N]
    m = ch * 0.75 + w * 0.35
    out.append(m)
mix = np.stack(out, 1)
mix[mute] *= 0.15
# soft clip + normalize
mix = np.tanh(mix / (np.abs(mix).max() / 1.6))
mix /= np.abs(mix).max() / 0.9
fade = np.clip((DUR - t) / 2.0, 0, 1)[:, None]
mix *= fade
wavfile.write("trailer_music.wav", SR, (mix * 32767).astype(np.int16))
json.dump({"hits": hits, "build": build_start, "drop": drop, "bar": bar, "beat": beat, "section_end": section_end, "final": final}, open("cues.json", "w"))
print("ok", DUR)
