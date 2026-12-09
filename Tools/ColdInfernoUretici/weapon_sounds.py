"""Per-weapon sounds: a looping hum for weapons lying in the map, a pickup sound and an equip sound for each weapon."""
import numpy as np
from sounds import SR, env, noise, lowpass, highpass, sweep, crush, mix, pad, save

LOOP = 2.0  # seconds; every frequency below completes whole cycles in this time so the loop is seamless


def tt(d):
    return np.arange(int(SR * d)) / SR


def clk(f, d=0.025, gain=1.0):
    return highpass(noise(d), f) * env(int(SR * d), 0.0005, d * 0.4) * gain


def metal(f, d, decay):
    """Short metallic ring (inharmonic partials)."""
    x = tt(d)
    ring = sum(np.sin(2 * np.pi * f * r * x) * g for r, g in ((1.0, 1.0), (2.76, 0.5), (5.40, 0.25), (8.93, 0.12)))
    return ring * env(len(x), 0.0005, decay, 5)




# ---------------------------------------------------------------- hums (looping, played at the pickup)
def hum_shotgun():
    x = tt(LOOP)
    tone = np.sin(2 * np.pi * 55 * x) * 0.7 + np.sin(2 * np.pi * 110 * x) * 0.35 + np.sin(2 * np.pi * 165.5 * x) * 0.1
    pulse = 0.55 + 0.45 * np.sin(2 * np.pi * 1.0 * x) ** 2          # slow heartbeat
    return crush(tone * pulse, 9, 2)


def hum_machinegun():
    x = tt(LOOP)
    buzz = np.sign(np.sin(2 * np.pi * 120 * x)) * 0.25 + np.sin(2 * np.pi * 240 * x) * 0.2
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * 8 * x)
    out = lowpass(buzz * trem, 1400)
    for i in range(8):                                             # mechanical ticking, 4 per second
        i0 = int(SR * (i * 0.25 + 0.01))
        c = clk(2500, 0.02, 0.5)
        out[i0:i0 + len(c)] += c
    return crush(out, 8, 2)


def hum_plasma():
    x = tt(LOOP)
    whine = np.sin(2 * np.pi * 440 * x) * 0.35 + np.sin(2 * np.pi * 660 * x) * 0.2 + np.sin(2 * np.pi * 110 * x) * 0.3
    trem = 0.5 + 0.5 * np.sin(2 * np.pi * 12 * x)
    wobble = 0.8 + 0.2 * np.sin(2 * np.pi * 0.5 * x)
    out = whine * trem * wobble
    rng = np.random.default_rng(3)
    for _ in range(10):                                            # electric crackles
        i0 = rng.integers(0, int(SR * (LOOP - 0.05)))
        c = highpass(noise(0.03), 3000) * env(int(SR * 0.03), 0.0005, 0.008) * 0.6
        out[i0:i0 + len(c)] += c
    return crush(out, 8, 2)


# ---------------------------------------------------------------- pickups
def pickup_shotgun():
    pump = mix(clk(1400, 0.03, 1.2), pad(lowpass(noise(0.09), 900) * env(int(SR * 0.09), 0.004, 0.05), 0.05),
               pad(clk(1100, 0.03, 1.4), 0.2), pad(metal(420, 0.25, 0.08) * 0.5, 0.2))
    thump = pad(sweep(90, 45, 0.35) * env(int(SR * 0.35), 0.002, 0.15), 0.32) * 0.8
    return crush(mix(pump, thump), 8)


def pickup_machinegun():
    bolt_back = lowpass(highpass(noise(0.12), 900), np.geomspace(1500, 5000, int(SR * 0.12))) * env(int(SR * 0.12), 0.01, 0.08)
    rattle = np.zeros(int(SR * 0.3))
    for i in range(7):                                             # belt links
        c = metal(900 + 70 * i, 0.04, 0.012) * 0.5
        i0 = int(SR * i * 0.035); rattle[i0:i0 + len(c)] += c
    slam = mix(clk(1800, 0.03, 1.5), metal(640, 0.3, 0.07) * 0.6)
    return crush(mix(bolt_back, pad(rattle, 0.1), pad(slam, 0.38)), 8)


def pickup_plasma():
    charge = sweep(180, 1800, 0.6, "square") * np.linspace(0.2, 1, int(SR * 0.6)) * 0.35
    sparkle = sweep(1800, 2400, 0.3) * env(int(SR * 0.3), 0.002, 0.15) * 0.4
    tail = sweep(440, 440, 0.6) * env(int(SR * 0.6), 0.01, 0.3) * 0.3 * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * tt(0.6)))
    return crush(mix(lowpass(charge, 5000), pad(sparkle, 0.55), pad(tail, 0.6)), 7, 3)


def pickup_pistol():
    return crush(mix(clk(1600, 0.03, 1.2), pad(clk(1300, 0.03, 1.3), 0.12), pad(metal(700, 0.2, 0.06) * 0.4, 0.12)), 8)


# ---------------------------------------------------------------- equip (when switching to the weapon)
def equip_shotgun():
    return crush(mix(clk(1300, 0.03, 1.2), pad(lowpass(noise(0.07), 800) * env(int(SR * 0.07), 0.004, 0.04), 0.04),
                     pad(clk(1000, 0.03, 1.3), 0.15)), 8)


def equip_machinegun():
    return crush(mix(lowpass(highpass(noise(0.08), 900), 4000) * env(int(SR * 0.08), 0.01, 0.05), pad(clk(2000, 0.025, 1.4), 0.1),
                     pad(metal(800, 0.12, 0.04) * 0.4, 0.1)), 8)


def equip_plasma():
    return crush(mix(sweep(300, 1200, 0.25, "square") * np.linspace(0.3, 1, int(SR * 0.25)) * 0.3,
                     pad(sweep(1200, 1200, 0.15) * env(int(SR * 0.15), 0.002, 0.07) * 0.4, 0.22)), 7, 3)


def equip_pistol():
    return crush(mix(clk(1700, 0.025, 1.0), pad(clk(1400, 0.025, 1.1), 0.08)), 8)


def build():
    save("S_Hum_Shotgun", hum_shotgun(), 0.5)
    save("S_Hum_MachineGun", hum_machinegun(), 0.5)
    save("S_Hum_Plasma", hum_plasma(), 0.5)
    save("S_Pickup_Shotgun", pickup_shotgun(), 0.85)
    save("S_Pickup_MachineGun", pickup_machinegun(), 0.85)
    save("S_Pickup_Plasma", pickup_plasma(), 0.8)
    save("S_Pickup_Pistol", pickup_pistol(), 0.8)
    save("S_Equip_Shotgun", equip_shotgun(), 0.7)
    save("S_Equip_MachineGun", equip_machinegun(), 0.7)
    save("S_Equip_Plasma", equip_plasma(), 0.65)
    save("S_Equip_Pistol", equip_pistol(), 0.6)


if __name__ == "__main__":
    build()
