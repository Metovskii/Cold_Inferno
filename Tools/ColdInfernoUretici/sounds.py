"""Procedural retro sound effects and music loops for Cold Inferno (16-bit mono WAV, 44.1 kHz)."""
import os
import wave
import numpy as np

SR = 44100
import pathlib
OUT = str(pathlib.Path(__file__).resolve().parents[2] / "SourceArt" / "ColdInferno" / "Audio")
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.002, decay=0.2, curve=4.0):
    x = np.arange(n) / SR
    att = np.clip(x / max(a, 1e-4), 0, 1)
    return att * np.exp(-curve * x / max(decay, 1e-4))


def noise(d):
    return rng.uniform(-1, 1, int(SR * d))


def lowpass(x, cutoff):
    """One-pole low-pass; cutoff may be a scalar or an array (sweep)."""
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = np.exp(-2 * np.pi * c / SR)
    y = np.empty_like(x); prev = 0.0
    for i in range(len(x)):
        prev = (1 - a[i]) * x[i] + a[i] * prev
        y[i] = prev
    return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def sweep(f0, f1, d, wave_="sine"):
    f = np.geomspace(f0, f1, int(SR * d))
    ph = 2 * np.pi * np.cumsum(f) / SR
    if wave_ == "square":
        return np.sign(np.sin(ph))
    if wave_ == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    return np.sin(ph)


def crush(x, bits=8, hold=2):
    x = np.repeat(x[::hold], hold)[: len(x)]
    q = 2 ** (bits - 1)
    return np.round(x * q) / q


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def pad(x, d):
    return np.concatenate([np.zeros(int(SR * d)), x])


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x / m * peak


def save(name, x, peak=0.9):
    os.makedirs(OUT, exist_ok=True)
    data = (norm(x, peak) * 32767).astype(np.int16)
    with wave.open(f"{OUT}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())


# ---------------------------------------------------------------- weapons
def gunshot(d, body_hz, cutoff, crack=0.6, bits=8):
    n = noise(d)
    e = env(len(n), 0.001, d * 0.35, 5)
    boom = sweep(body_hz, body_hz * 0.35, d) * env(len(n), 0.001, d * 0.4, 5)
    snap = highpass(noise(0.03), 2000) * crack
    return crush(mix(lowpass(n, np.geomspace(cutoff, 300, len(n))) * e, boom * 0.8, snap), bits)


def build():
    save("S_Pistol_Fire", gunshot(0.35, 180, 5000))
    save("S_Shotgun_Fire", mix(gunshot(0.7, 110, 3500, 0.8, 7), pad(lowpass(noise(0.4), 800) * env(int(SR * 0.4), 0.01, 0.3) * 0.4, 0.05)))
    clk = lambda f: highpass(noise(0.025), f) * env(int(SR * 0.025), 0.0005, 0.01)
    save("S_Shotgun_Pump", mix(clk(1500), pad(lowpass(noise(0.08), 900) * env(int(SR * 0.08), 0.005, 0.05), 0.06), pad(clk(1200) * 1.2, 0.22)))
    save("S_MachineGun_Fire", gunshot(0.16, 220, 6000, 0.5))
    zap = sweep(1800, 220, 0.45, "saw") * env(int(SR * 0.45), 0.002, 0.2, 4)
    save("S_Plasma_Fire", crush(mix(lowpass(zap, 4000), sweep(900, 120, 0.45) * env(int(SR * 0.45), 0.002, 0.25) * 0.6), 7, 3))
    ex = lowpass(noise(1.4), np.geomspace(3000, 120, int(SR * 1.4))) * env(int(SR * 1.4), 0.003, 0.6, 4)
    save("S_Plasma_Explode", crush(mix(ex, sweep(90, 30, 1.4) * env(int(SR * 1.4), 0.002, 0.5, 4) * 0.9, sweep(2400, 300, 0.3, "square") * env(int(SR * 0.3), 0.001, 0.08) * 0.25), 8))
    save("S_Blade_Swing", mix(lowpass(noise(0.3), np.geomspace(800, 4000, int(SR * 0.3))) * np.sin(np.linspace(0, np.pi, int(SR * 0.3))), crush(sweep(60, 90, 0.3, "saw") * 0.3 * np.sin(np.linspace(0, np.pi, int(SR * 0.3))), 6, 4)))
    save("S_Blade_Hit", crush(mix(lowpass(noise(0.25), 1200) * env(int(SR * 0.25), 0.001, 0.08), sweep(140, 60, 0.25) * env(int(SR * 0.25), 0.001, 0.1), highpass(noise(0.05), 3000) * 0.5), 8))
    save("S_Empty_Click", highpass(noise(0.04), 2500) * env(int(SR * 0.04), 0.0005, 0.008), 0.6)
    save("S_Weapon_Switch", mix(highpass(noise(0.05), 1500) * env(int(SR * 0.05), 0.001, 0.02), pad(lowpass(noise(0.12), 2000) * env(int(SR * 0.12), 0.004, 0.05) * 0.7, 0.08)), 0.7)
    # impacts
    save("S_Hit_Wall", crush(mix(highpass(noise(0.12), 1500) * env(int(SR * 0.12), 0.0005, 0.03), sweep(900, 400, 0.12) * env(int(SR * 0.12), 0.001, 0.03) * 0.3), 8), 0.7)
    save("S_Hit_Flesh", lowpass(noise(0.18), 700) * env(int(SR * 0.18), 0.002, 0.06) + sweep(160, 80, 0.18) * env(int(SR * 0.18), 0.002, 0.06) * 0.6, 0.8)
    # pickups (rising arpeggios)
    def arp(notes, step=0.06, wave_="square", d=0.09):
        out = np.zeros(int(SR * (step * len(notes) + d)))
        for i, f in enumerate(notes):
            s = sweep(f, f, d, wave_) * env(int(SR * d), 0.002, d * 0.6, 3)
            i0 = int(SR * step * i); out[i0:i0 + len(s)] += s
        return crush(lowpass(out, 5000), 8)
    save("S_Pickup_Ammo", arp([440, 660]), 0.6)
    save("S_Pickup_Health", arp([523, 659, 784, 1046]), 0.6)
    save("S_Pickup_Armor", arp([392, 523, 659, 784], 0.07, "saw"), 0.6)
    save("S_Pickup_Weapon", arp([262, 330, 392, 523, 659, 784], 0.07, "square", 0.14), 0.7)
    # player
    grunt = lambda f0, f1, d: lowpass(sweep(f0, f1, d, "saw"), 1200) * env(int(SR * d), 0.01, d * 0.5, 3)
    save("S_Player_Hurt", crush(mix(grunt(220, 140, 0.3), lowpass(noise(0.3), 900) * env(int(SR * 0.3), 0.005, 0.1) * 0.4), 8))
    save("S_Player_Death", crush(mix(grunt(240, 60, 1.2), lowpass(noise(1.2), 600) * env(int(SR * 1.2), 0.01, 0.5) * 0.3), 8))
    # enemies: growls with vibrato and noise
    def growl(f0, f1, d, rough=0.6):
        base = sweep(f0, f1, d, "saw") * (1 + 0.3 * np.sin(2 * np.pi * 28 * t(d)))
        return crush(lowpass(base + rough * noise(d), 900) * np.sin(np.linspace(0, np.pi, int(SR * d))) ** 0.5, 7, 3)
    save("S_Enemy_Growl", growl(90, 70, 1.0))
    save("S_Enemy_Attack", growl(140, 260, 0.45, 0.8))
    save("S_Enemy_Pain", growl(200, 120, 0.3, 0.5))
    save("S_Enemy_Death", mix(growl(160, 40, 1.3, 0.7), pad(lowpass(noise(0.6), 500) * env(int(SR * 0.6), 0.01, 0.3) * 0.5, 0.7)))
    # world
    door = lowpass(sweep(70, 55, 1.2, "saw"), 400) * np.sin(np.linspace(0, np.pi, int(SR * 1.2))) ** 0.3 * 0.7
    save("S_Door_Open", crush(mix(door, lowpass(noise(1.2), 300) * 0.3, pad(highpass(noise(0.1), 800) * env(int(SR * 0.1), 0.001, 0.04), 1.1)), 8))
    # UI
    save("S_UI_Hover", crush(sweep(1200, 1200, 0.03, "square") * env(int(SR * 0.03), 0.001, 0.015), 8), 0.35)
    save("S_UI_Click", crush(mix(sweep(660, 660, 0.06, "square") * env(int(SR * 0.06), 0.001, 0.03), pad(sweep(990, 990, 0.08, "square") * env(int(SR * 0.08), 0.001, 0.04), 0.05)), 8), 0.45)
    save("S_UI_Back", crush(mix(sweep(660, 660, 0.06, "square") * env(int(SR * 0.06), 0.001, 0.03), pad(sweep(440, 440, 0.08, "square") * env(int(SR * 0.08), 0.001, 0.04), 0.05)), 8), 0.45)


# ---------------------------------------------------------------- music (seamless loops)
def note_hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def music_menu(bars=8, bpm=70):
    beat = 60 / bpm; d = bars * 4 * beat; n = int(SR * d)
    x = t(d); out = np.zeros(n)
    chords = [(45, 52, 57, 60), (41, 48, 53, 57), (43, 50, 55, 58), (40, 47, 52, 56)]  # Am F Gm E (dark)
    for b in range(bars):
        ch = chords[b % 4]; i0, i1 = int(SR * b * 4 * beat), int(SR * (b + 1) * 4 * beat)
        seg = x[i0:i1] - x[i0]
        sw = np.sin(np.linspace(0, np.pi, i1 - i0)) ** 0.6
        for k, m in enumerate(ch):
            f = note_hz(m)
            out[i0:i1] += (np.sin(2 * np.pi * f * seg) + 0.3 * np.sin(2 * np.pi * f * 2.003 * seg)) * sw * (0.25 if k else 0.4)
        for s in range(8):  # slow bell arpeggio
            m = ch[s % 4] + 24; j0 = i0 + int(SR * s * beat / 2)
            dd = min(int(SR * 1.2), n - j0)
            bt = np.arange(dd) / SR
            out[j0:j0 + dd] += np.sin(2 * np.pi * note_hz(m) * bt) * np.exp(-3 * bt) * 0.18
    out = lowpass(out, 2500)
    return out


def music_ambient(d=24.0):
    x = t(d)
    drone = sum(np.sin(2 * np.pi * f * x + p) * a for f, p, a in ((55, 0, 0.5), (55.4, 1, 0.4), (82.5, 2, 0.25), (110.2, 0.5, 0.15)))
    wind = lowpass(rng.uniform(-1, 1, len(x)), 400) * (0.6 + 0.4 * np.sin(2 * np.pi * x / d * 3))
    return drone * (0.8 + 0.2 * np.sin(2 * np.pi * x / d * 2)) + wind * 1.5


def music_combat(bars=8, bpm=140):
    beat = 60 / bpm; d = bars * 4 * beat; n = int(SR * d); out = np.zeros(n)
    kick = sweep(150, 45, 0.18) * env(int(SR * 0.18), 0.001, 0.1, 3)
    snare = mix(highpass(noise(0.15), 1500) * env(int(SR * 0.15), 0.001, 0.05), sweep(220, 180, 0.15) * env(int(SR * 0.15), 0.001, 0.05) * 0.5)
    riff = [40, 40, 43, 40, 46, 45, 43, 38]
    for b in range(bars * 4):
        i0 = int(SR * b * beat)
        out[i0:i0 + len(kick)] += kick[: n - i0] * 0.9
        if b % 2 == 1:
            out[i0:i0 + len(snare)] += snare[: n - i0] * 0.6
        for h in range(2):  # chugging power-chord eighths
            j0 = i0 + int(SR * h * beat / 2); dd = min(int(SR * beat / 2 * 0.9), n - j0)
            f = note_hz(riff[(b // 2) % len(riff)]); bt = np.arange(dd) / SR
            g = np.tanh(4 * (np.sign(np.sin(2 * np.pi * f * bt)) + 0.7 * np.sign(np.sin(2 * np.pi * f * 1.498 * bt)))) * np.exp(-6 * bt)
            out[j0:j0 + dd] += lowpass(g, 1800) * 0.35
    return out


def build_music():
    save("M_Menu_Loop", music_menu(), 0.7)
    save("M_Ambient_Loop", music_ambient(), 0.6)
    save("M_Combat_Loop", music_combat(), 0.75)


if __name__ == "__main__":
    build(); build_music()
    print(sorted(os.listdir(OUT)))
