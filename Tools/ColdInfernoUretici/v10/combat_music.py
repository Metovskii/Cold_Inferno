"""Cold Inferno v1.0 in-game music: three stems in D minor, 140 BPM, 32 bars, all the same length and in step, so the
game can fade between them at any moment (FCIAudio::SetMood).

    S_Music_Explore   low drone, plucked strings, breathing choir: the walk between two fights
    S_Music_Combat    palm-muted guitars, bass and drums: a wave is running
    S_Music_Boss      double bass drum, tremolo guitars, choir and brass: a boss is alive

    python combat_music.py        -> SourceArt/ColdInferno/Audio/S_Music_*.wav (seamless loops)
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100
BPM = 140.0
BEAT = 60 / BPM
BAR = BEAT * 4
BARS = 32
N = int(round(SR * BAR * BARS))
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "SourceArt", "ColdInferno", "Audio"))


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def filt(x, kind, fc, order=2):
    return sosfilt(butter(order, fc, kind, fs=SR, output="sos"), x)


class Mix:
    """A stereo loop: whatever rings past the end comes back at the start."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.l = np.zeros(N)
        self.r = np.zeros(N)

    def add(self, sig, start, pan=0.5, gain=1.0):
        idx = (int(start * SR) + np.arange(len(sig))) % N
        np.add.at(self.l, idx, sig * gain * np.cos(pan * np.pi / 2) * 1.414)
        np.add.at(self.r, idx, sig * gain * np.sin(pan * np.pi / 2) * 1.414)

    def saw(self, f, n, det=(-0.007, 0.0, 0.006), vib=0.0):
        tt = np.arange(n) / SR
        s = np.zeros(n)
        for d in det:
            ph = tt * f * (1 + d) + self.rng.random()
            if vib:
                ph = ph + vib * f * np.sin(2 * np.pi * 5.1 * tt + self.rng.random() * 6) / (2 * np.pi * 5.1)
            s += 2 * (ph % 1) - 1
        return s / len(det)

    def env(self, n, a, r):
        e = np.ones(n)
        A, Rn = min(n, int(a * SR)), min(n, int(r * SR))
        e[:A] = np.linspace(0, 1, A)
        e[n - Rn:] *= np.linspace(1, 0, Rn)
        return e

    def pluck(self, m, dur, damp=0.5, g=0.996):
        """Karplus-Strong string."""
        n = int(dur * SR)
        P = max(2, int(round(SR / hz(m) - damp)))
        x = np.zeros(n)
        burst = self.rng.uniform(-1, 1, P)
        x[:P] = burst - np.roll(burst, P // 7)     # picked near the bridge
        a = np.zeros(P + 2)
        a[0], a[P], a[P + 1] = 1, -g * (1 - damp), -g * damp
        return lfilter([1.0], a, x)

    def guitar_track(self, events, tone=4300):
        """events: (start beat, length beats, root, muted). One take: strings summed, then amp and cabinet."""
        dry = np.zeros(N + SR * 2)
        for at, length, root, mute in events:
            dur = length * BEAT * (0.92 if mute else 1.0)
            chord = (root, root + 7, root + 12) if not mute else (root, root + 7)
            for m in chord:
                s = self.pluck(m, dur + 0.03, 0.5 if mute else 0.35, 0.972 if mute else 0.9985)
                s *= np.minimum(1, (len(s) - np.arange(len(s))) / (0.02 * SR))
                i = max(0, int((at * BEAT + self.rng.normal(0, 0.0025)) * SR))
                dry[i:i + len(s)] += s * (0.9 if mute else 0.75) * self.rng.uniform(0.92, 1.05)
        x = filt(dry, "high", 85)
        x = np.tanh(x * 7.0 + 0.15) * 0.8 + 0.2 * np.tanh(x * 28.0)       # preamp, a little fizz
        x = filt(x, "high", 80)
        x = filt(x, "low", tone, 4)                                         # cabinet
        x = x + 0.55 * filt(x, "band", (1500, 2900)) - 0.35 * filt(x, "band", (330, 600))
        x[:len(x) - N] += x[N:]
        return x[:N]

    def bass(self, at, length, root, gain=1.0):
        n = int(length * BEAT * SR)
        s = self.saw(hz(root - 12), n, (0.0,)) * 0.5 + np.sin(2 * np.pi * hz(root - 12) * np.arange(n) / SR)
        self.add(np.tanh(filt(s, "low", 700) * 1.6) * self.env(n, 0.004, 0.02), at * BEAT, 0.5, gain)

    # --- drums
    def kick(self, at, gain=1.0):
        n = int(0.32 * SR)
        tt = np.arange(n) / SR
        s = np.sin(2 * np.pi * np.cumsum(46 + 130 * np.exp(-tt * 42)) / SR) * np.exp(-tt * 13)
        click = filt(self.rng.standard_normal(n), "band", (2200, 6000)) * np.exp(-tt * 330)
        self.add(np.tanh(s * 1.8) + click * 0.8, at * BEAT, 0.5, gain)

    def snare(self, at, gain=1.0):
        n = int(0.34 * SR)
        tt = np.arange(n) / SR
        body = (np.sin(2 * np.pi * 188 * tt) + 0.6 * np.sin(2 * np.pi * 331 * tt)) * np.exp(-tt * 26)
        wires = filt(self.rng.standard_normal(n), "band", (1400, 9500)) * np.exp(-tt * 15)
        self.add(np.tanh((body + wires * 1.3) * 1.5), at * BEAT, 0.5, gain)

    def hat(self, at, gain=0.2, opened=False):
        n = int((0.3 if opened else 0.06) * SR)
        s = filt(self.rng.standard_normal(n), "high", 7000) * np.exp(-np.arange(n) / SR * (11 if opened else 70))
        self.add(s, at * BEAT, 0.66, gain)

    def crash(self, at, gain=0.4, pan=0.3):
        n = int(2.4 * SR)
        s = filt(self.rng.standard_normal(n), "high", 3600) * np.exp(-np.arange(n) / SR * 2.0)
        self.add(s, at * BEAT, pan, gain)

    def tom(self, at, f, pan, gain=0.8):
        n = int(0.5 * SR)
        tt = np.arange(n) / SR
        self.add(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.exp(-tt * 28))) / SR) * np.exp(-tt * 9), at * BEAT, pan, gain)

    # --- pads
    def choir(self, notes, at, beats, gain, dark=False):
        n = int(beats * BEAT * SR)
        forms = ((450, 1.0), (800, 0.5), (2830, 0.12)) if dark else ((800, 1.0), (1150, 0.6), (2900, 0.25))
        for i, m in enumerate(notes):
            src = self.saw(hz(m), n, (-0.009, -0.003, 0.004, 0.008), 0.004)
            v = sum(filt(src, "band", (f * 0.85, f * 1.15)) * a for f, a in forms)
            self.add(v * self.env(n, beats * BEAT * 0.3, beats * BEAT * 0.3), at * BEAT, 0.2 + 0.6 * i / max(1, len(notes) - 1), gain)

    def brass(self, m, at, beats, gain):
        n = int(beats * BEAT * SR)
        s = self.saw(hz(m), n) * 0.6 + self.saw(hz(m - 12), n) * 0.5
        s = filt(s, "low", 1500) + filt(s, "low", 3200) * np.exp(-np.arange(n) / SR * 5)
        self.add(s * self.env(n, 0.04, min(0.4, beats * BEAT * 0.4)), at * BEAT, 0.5, gain)

    def master(self, drive, wet, target, decay=2.2, tone=(-6, -6, -6.5, -9, -15)):
        """Reverb, tone balance (dB of the whole per band, on the closed loop, so it stays seamless), then glue."""
        out = []
        n = int(2.6 * SR)
        tt = np.arange(n) / SR
        for ch, seed in ((self.l, 31), (self.r, 32)):
            ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-tt * decay)
            ir[:int(0.015 * SR)] = 0
            ir /= np.sqrt((ir ** 2).sum())
            w = fftconvolve(filt(ch, "high", 180), ir)
            tail = w[:N].copy()
            tail[:len(w) - N] += w[N:]
            out.append(ch + tail * wet)
        mix = np.stack(out, 1)
        spec = np.fft.rfft(mix, axis=0)
        freq = np.fft.rfftfreq(N, 1 / SR)
        power = (np.abs(spec) ** 2).sum(1)
        edges = [25, 120, 500, 2000, 6000, 16000]
        centre, gain = [], []
        for lo, hi, want in zip(edges[:-1], edges[1:], tone):
            have = 10 * np.log10(power[(freq >= lo) & (freq < hi)].sum() / power.sum())
            centre.append(np.log(np.sqrt(lo * hi)))
            gain.append(np.clip(want - have, -14, 14))
        curve = 10 ** (np.interp(np.log(np.maximum(freq, 1)), centre, gain) / 20)
        curve[freq < 28] = 0
        mix = np.fft.irfft(spec * curve[:, None], N, axis=0)
        mix = np.tanh(mix / (np.percentile(np.abs(mix), 99.6) / drive))
        rms = np.sqrt((mix ** 2).mean())
        return np.clip(mix * target / rms, -0.97, 0.97)


# i - i - VI - VII, twice, then the tritone answer: 8 bars, played four times with changes
ROOTS = [38, 38, 34, 36, 38, 38, 41, 39]


def riff(bar, root, busy):
    """One bar of sixteenths. Muted chugs on the root, open accents around them."""
    b = bar * 4
    if busy == 0:       # gallop
        cells = [(0, .5, 0, 1), (.5, .25, 0, 1), (.75, .25, 0, 1), (1, .5, 0, 1), (1.5, .5, 3, 0), (2, .5, 0, 1), (2.5, .25, 0, 1), (2.75, .25, 0, 1),
                 (3, .5, 1, 0), (3.5, .5, 0, 0)]
    elif busy == 1:     # syncopated stabs
        cells = [(0, .75, 0, 0), (.75, .25, 0, 1), (1, .25, 0, 1), (1.25, .75, 6, 0), (2, .25, 0, 1), (2.25, .25, 0, 1), (2.5, .5, 5, 0),
                 (3, .25, 0, 1), (3.25, .25, 0, 1), (3.5, .5, 3, 0)]
    elif busy == 2:     # straight sixteenths with a climbing end
        cells = [(i / 4, .25, 0, 1) for i in range(12)] + [(3, .5, 3, 0), (3.5, .5, 5, 0)]
    else:               # held chord
        cells = [(0, 4, 0, 0)]
    return [(b + at, ln, root + off, m) for at, ln, off, m in cells]


def explore():
    x = Mix(5)
    t = np.arange(N) / SR
    lfo = lambda c, p=0.0: np.sin(2 * np.pi * c * np.arange(N) / N + p)
    cyc = lambda f: np.round(f * N / SR) * SR / N          # whole cycles per loop: no click at the seam
    drone = (np.sin(2 * np.pi * cyc(hz(26)) * t) * 0.5 + np.sin(2 * np.pi * cyc(hz(38)) * t) * 0.22 * (0.7 + 0.3 * lfo(4))
             + np.sin(2 * np.pi * cyc(hz(45)) * t) * 0.08 * (0.5 + 0.5 * lfo(7, 1)))
    x.l += drone
    x.r += drone
    for k, chord in enumerate([(50, 57, 62), (46, 53, 62), (43, 58, 62), (45, 57, 61)] * 2):
        x.choir(chord, k * 16, 18, 0.16, True)
    line = [62, 65, 69, 68, 65, 62, 61, 57]
    for bar in range(BARS):
        if bar % 4 == 3:
            continue
        for j, at in enumerate((0, 1.5, 3)):
            m = line[(bar * 3 + j) % 8] - (12 if (bar + j) % 5 == 0 else 0)
            s = filt(x.pluck(m, 2.6, 0.45, 0.9965), "low", 2600)
            x.add(s, (bar * 4 + at) * BEAT, 0.25 + 0.5 * ((bar + j) % 2), 0.2)
            x.add(s, (bar * 4 + at + 0.75) * BEAT, 0.75 - 0.5 * ((bar + j) % 2), 0.08)
    for bar in range(0, BARS, 2):                          # a heart under the ice
        x.tom(bar * 4, 48, 0.5, 0.55)
        x.tom(bar * 4 + 0.5, 44, 0.5, 0.35)
    return x.master(0.6, 0.9, 0.075, 1.5, (-6, -4, -6, -17, -34))


def drums(x, bar, style, fill):
    b = bar * 4
    if bar % 8 == 0:
        x.crash(b, 0.42, 0.3)
    for i in range(8):
        x.hat(b + i / 2, 0.16 if i % 2 else 0.24, style == 2 and i % 2 == 0)
    kicks = {0: (0, .5, .75, 1.5, 2, 2.5, 2.75, 3.5), 1: (0, .75, 1.25, 2, 2.5, 3.5), 2: tuple(i / 4 for i in range(16))}[style]
    for k in kicks:
        if not (fill and k >= 3):
            x.kick(b + k, 0.95 if style != 2 or k % .5 == 0 else 0.7)
    for s in (1, 3):
        if not (fill and s == 3):
            x.snare(b + s, 0.85)
    if fill:
        for i, f in enumerate((180, 150, 118, 88)):
            x.tom(b + 3 + i / 4, f, 0.25 + i * 0.17, 0.9)
        x.snare(b + 3, 0.6)


def combat():
    x = Mix(11)
    ev = []
    for bar in range(BARS):
        root = ROOTS[bar % 8]
        sec = bar // 8
        style = (0, 1, 0, 2)[sec] if bar % 8 != 7 else 2
        ev += riff(bar, root, style)
        drums(x, bar, (0, 1, 0, 0)[sec], bar % 8 == 7)
        for i in range(8):
            x.bass(bar * 4 + i / 2, 0.48, root, 0.42)
    for pan in (0.06, 0.94):                               # two takes, hard left and right
        g = x.guitar_track(ev, 4300 if pan < 0.5 else 4700)
        g /= np.sqrt((g ** 2).mean())
        x.l += g * np.cos(pan * np.pi / 2) * 0.26
        x.r += g * np.sin(pan * np.pi / 2) * 0.26
    lead = [74, 77, 76, 74, 72, 74, 69, 68]
    for bar in range(16, 32, 2):                           # a cold lead line in the second half
        m = lead[(bar // 2) % 8]
        n = int(BAR * 1.6 * SR)
        s = np.tanh(filt(x.saw(hz(m), n, (-0.004, 0.004), 0.006), "low", 2600) * 2.0) * x.env(n, 0.05, 0.9)
        x.add(s, bar * BAR, 0.5, 0.11)
    return x.master(0.95, 0.16, 0.155)


def boss():
    x = Mix(23)
    ev = []
    chords = {38: (62, 65, 69), 34: (58, 62, 65), 36: (60, 64, 67), 41: (60, 65, 69), 39: (58, 63, 67)}
    for bar in range(BARS):
        root = ROOTS[bar % 8]
        sec = bar // 8
        ev += riff(bar, root, (2, 3, 2, 1)[sec] if bar % 8 != 7 else 0)
        drums(x, bar, 2 if sec != 1 else 0, bar % 8 == 7)
        for i in range(16):
            x.bass(bar * 4 + i / 4, 0.24, root, 0.4)
        x.choir(chords[root], bar * 4, 4.4, 0.34)
        x.choir([m - 12 for m in chords[root]], bar * 4, 4.4, 0.24, True)
    theme = [(62, 3), (65, 1), (64, 2), (60, 2), (62, 4), (57, 4), (58, 3), (62, 1), (65, 2), (69, 2), (68, 4), (64, 4)]
    for start in (32, 96):
        at = start
        for m, d in theme:
            x.brass(m, at, d * 0.98, 0.34)
            at += d
    for pan in (0.06, 0.94):
        g = x.guitar_track(ev, 4500 if pan < 0.5 else 4900)
        g /= np.sqrt((g ** 2).mean())
        x.l += g * np.cos(pan * np.pi / 2) * 0.25
        x.r += g * np.sin(pan * np.pi / 2) * 0.25
    return x.master(1.0, 0.2, 0.165)


def render(name):
    y = {"Explore": explore, "Combat": combat, "Boss": boss}[name]()
    path = os.path.join(OUT, f"S_Music_{name}.wav")
    wavfile.write(path, SR, (y * 32767).astype(np.int16))
    seam = float(np.abs(y[0] - y[-1]).max())
    return f"{name}: {len(y) / SR:.2f}s peak {np.abs(y).max():.2f} rms {np.sqrt((y ** 2).mean()):.3f} seam {seam:.3f}"


if __name__ == "__main__":
    names = sys.argv[1:] or ["Explore", "Combat", "Boss"]
    with ProcessPoolExecutor(3) as pool:
        for line in pool.map(render, names):
            print(line)
