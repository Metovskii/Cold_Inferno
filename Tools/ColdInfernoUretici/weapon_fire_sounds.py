"""Weapon fire sounds designed per weapon, plus portal, rune and boss sounds (Cold Inferno v0.4)."""
import numpy as np
from sounds import SR, env, noise, lowpass, highpass, sweep, crush, mix, pad, save
from weapon_sounds import clk, metal, tt


def echo(x, delay, gain, times=2):
    out = x.copy()
    for i in range(1, times + 1):
        out = mix(out, pad(lowpass(x, 2500 / i) * gain ** i, delay * i))
    return out


def shaped(d, cutoff_from, cutoff_to, decay, a=0.0008):
    n = noise(d)
    return lowpass(n, np.geomspace(cutoff_from, cutoff_to, len(n))) * env(len(n), a, decay, 5)


# ---------------------------------------------------------------- weapons
def pistol_fire():
    crack = highpass(noise(0.04), 2500) * env(int(SR * 0.04), 0.0003, 0.012) * 1.1
    body = shaped(0.25, 6000, 400, 0.06)
    thump = sweep(240, 90, 0.2) * env(int(SR * 0.2), 0.0005, 0.05) * 0.9
    ring = metal(1900, 0.18, 0.05) * 0.18                      # bright metallic ring of a small frame
    slide = pad(mix(clk(2200, 0.02, 0.6), pad(clk(1800, 0.02, 0.5), 0.03)), 0.07)
    return crush(echo(mix(crack, body, thump, ring, slide), 0.09, 0.25, 2), 9, 1)


def shotgun_fire():
    blast = shaped(0.9, 4200, 160, 0.22, 0.001) * 1.1
    sub = sweep(95, 32, 0.8) * env(int(SR * 0.8), 0.001, 0.25, 4) * 1.3
    crack = highpass(noise(0.05), 1800) * env(int(SR * 0.05), 0.0003, 0.015) * 0.9
    rattle = pad(lowpass(noise(0.15), 3000) * env(int(SR * 0.15), 0.002, 0.04) * 0.3, 0.03)  # pellets / wad
    return crush(echo(mix(blast, sub, crack, rattle), 0.16, 0.35, 3), 7, 2)


def shotgun_pump():
    back = mix(clk(1100, 0.04, 1.2), lowpass(highpass(noise(0.1), 600), 2500) * env(int(SR * 0.1), 0.005, 0.05) * 0.7,
               metal(380, 0.15, 0.04) * 0.35)
    fwd = mix(clk(1500, 0.035, 1.4), metal(520, 0.2, 0.05) * 0.45, pad(sweep(80, 60, 0.12) * env(int(SR * 0.12), 0.001, 0.04) * 0.6, 0.005))
    shell = pad(mix(metal(2600, 0.25, 0.06) * 0.25, pad(metal(2400, 0.15, 0.04) * 0.15, 0.09)), 0.42)  # shell hits the floor
    return crush(mix(back, pad(fwd, 0.17), shell), 8)


def machinegun_fire():
    crack = highpass(noise(0.03), 2200) * env(int(SR * 0.03), 0.0003, 0.01)
    body = shaped(0.14, 5500, 500, 0.035)
    thump = sweep(300, 120, 0.12) * env(int(SR * 0.12), 0.0005, 0.03) * 0.9
    bolt = pad(clk(3200, 0.015, 0.7), 0.035)                  # bolt cycling
    return crush(mix(crack, body, thump, bolt), 8, 2)


def plasma_fire():
    zap = sweep(1600, 260, 0.38, "square") * env(int(SR * 0.38), 0.001, 0.12) * 0.45
    fm = np.sin(2 * np.pi * 180 * tt(0.38) + 6 * np.sin(2 * np.pi * 37 * tt(0.38))) * env(int(SR * 0.38), 0.002, 0.15) * 0.5
    thump = sweep(120, 50, 0.25) * env(int(SR * 0.25), 0.001, 0.08) * 0.8
    sizzle = highpass(noise(0.3), 4000) * env(int(SR * 0.3), 0.001, 0.08) * 0.25
    whine = pad(sweep(500, 1400, 0.25) * np.linspace(0, 0.18, int(SR * 0.25)), 0.3)  # recharge whine
    return crush(mix(zap, fm, thump, sizzle, whine), 7, 3)


def plasma_explode():
    boom = shaped(1.2, 3000, 120, 0.3, 0.001)
    sub = sweep(80, 28, 1.2) * env(int(SR * 1.2), 0.001, 0.4, 4)
    shatter = mix(*[pad(metal(f, 0.4, 0.09) * 0.2, i * 0.025) for i, f in enumerate((2100, 2700, 3300, 1700, 3900))])
    return crush(mix(boom, sub, shatter), 8)


# ---------------------------------------------------------------- portal, rune, teleport
def portal_loop():
    x = tt(2.0)
    drone = np.sin(2 * np.pi * 55 * x) * 0.5 + np.sin(2 * np.pi * 82.5 * x) * 0.3 + np.sin(2 * np.pi * 330 * x) * 0.12
    swirl = 0.6 + 0.4 * np.sin(2 * np.pi * 1.5 * x)
    shimmer = np.sin(2 * np.pi * 880 * x + 3 * np.sin(2 * np.pi * 3 * x)) * 0.08
    return crush(drone * swirl + shimmer, 9, 2)


def portal_open():
    rise = sweep(60, 900, 1.4) * np.linspace(0.1, 1, int(SR * 1.4)) * 0.6
    air = lowpass(noise(1.4), np.geomspace(300, 6000, int(SR * 1.4))) * np.linspace(0, 0.5, int(SR * 1.4))
    burst = pad(mix(shaped(0.8, 5000, 200, 0.25), sweep(200, 50, 0.8) * env(int(SR * 0.8), 0.001, 0.3)), 1.35)
    return crush(mix(rise, air, burst), 8)


def teleport():
    down = sweep(1800, 120, 0.6) * env(int(SR * 0.6), 0.001, 0.25) * 0.6
    whoosh = lowpass(noise(0.6), np.geomspace(6000, 300, int(SR * 0.6))) * env(int(SR * 0.6), 0.01, 0.25)
    return crush(mix(down, whoosh), 8)


def rune_activate():
    tones = mix(*[pad(np.sin(2 * np.pi * f * tt(1.0)) * env(int(SR * 1.0), 0.005, 0.5) * 0.4, i * 0.12)
                  for i, f in enumerate((392, 523, 784))])
    grind = pad(lowpass(noise(0.6), 400) * env(int(SR * 0.6), 0.05, 0.3) * 0.6, 0.2)   # stone shifting
    return crush(mix(tones, grind), 8)


# ---------------------------------------------------------------- boss
def roar(f0, f1, d, grit=0.8):
    x = tt(d)
    f = np.geomspace(f0, f1, len(x))
    ph = 2 * np.pi * np.cumsum(f) / SR
    voice = np.sign(np.sin(ph)) * 0.4 + np.sin(ph * 2.01) * 0.3 + np.sin(ph * 0.5) * 0.5
    gr = lowpass(noise(d), 900) * grit
    shape = np.sin(np.linspace(0, np.pi, len(x))) ** 0.6
    return crush(lowpass(voice + gr, 2200) * shape, 7, 3)


def boss_roar():
    return mix(roar(70, 45, 2.0), pad(roar(140, 90, 1.6, 0.5) * 0.5, 0.15), pad(metal(1200, 1.0, 0.4) * 0.1, 0.2))


def boss_cast():
    return crush(mix(sweep(200, 1200, 0.5, "square") * np.linspace(0.1, 0.5, int(SR * 0.5)),
                     pad(shaped(0.5, 6000, 500, 0.15) * 0.6, 0.45)), 7, 3)


def boss_slam():
    return crush(mix(shaped(1.4, 2500, 80, 0.4, 0.001) * 1.2, sweep(60, 22, 1.4) * env(int(SR * 1.4), 0.001, 0.5, 4) * 1.4,
                     *[pad(metal(f, 0.5, 0.12) * 0.18, i * 0.04) for i, f in enumerate((1500, 2200, 2900))]), 7)


def boss_death():
    return mix(roar(120, 30, 3.0, 1.0), pad(boss_slam() * 0.7, 1.2), pad(rune_activate() * 0.5, 2.0))


def build():
    save("S_Pistol_Fire", pistol_fire(), 0.9)
    save("S_Shotgun_Fire", shotgun_fire(), 0.95)
    save("S_Shotgun_Pump", shotgun_pump(), 0.8)
    save("S_MachineGun_Fire", machinegun_fire(), 0.85)
    save("S_Plasma_Fire", plasma_fire(), 0.85)
    save("S_Plasma_Explode", plasma_explode(), 0.9)
    save("S_Portal_Loop", portal_loop(), 0.55)
    save("S_Portal_Open", portal_open(), 0.9)
    save("S_Teleport", teleport(), 0.85)
    save("S_Rune_Activate", rune_activate(), 0.8)
    save("S_Boss_Roar", boss_roar(), 0.95)
    save("S_Boss_Cast", boss_cast(), 0.8)
    save("S_Boss_Slam", boss_slam(), 0.95)
    save("S_Boss_Death", boss_death(), 0.95)


if __name__ == "__main__":
    build()
