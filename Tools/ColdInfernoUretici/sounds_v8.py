"""Cold Inferno v0.8 sounds: cryo cannon, ice shatter, crystal explosion, ice bat, secrets, keys and locks,
hit and kill confirmation, leaderboard fanfare."""
import numpy as np
from sounds import SR, env, noise, lowpass, highpass, sweep, crush, mix, pad, save
from weapon_sounds import clk, metal, tt
from weapon_fire_sounds import shaped, echo, roar


def chime(freqs, step, d, gain=0.4, wave="sine"):
    parts = []
    for i, f in enumerate(freqs):
        x = tt(d)
        s = np.sin(2 * np.pi * f * x) if wave == "sine" else np.sign(np.sin(2 * np.pi * f * x)) * 0.6
        s = s + 0.3 * np.sin(2 * np.pi * f * 2.01 * x)
        parts.append(pad(s * env(len(x), 0.004, d * 0.45, 3) * gain, i * step))
    return mix(*parts)


def cryo_fire():
    whoosh = lowpass(noise(0.5), np.geomspace(7000, 600, int(SR * 0.5))) * env(int(SR * 0.5), 0.002, 0.15) * 0.9
    crack = mix(*[pad(metal(f, 0.35, 0.06) * 0.25, i * 0.012) for i, f in enumerate((2600, 3400, 4100))])
    thump = sweep(150, 55, 0.3) * env(int(SR * 0.3), 0.001, 0.08) * 0.9
    hiss = pad(highpass(noise(0.4), 5000) * env(int(SR * 0.4), 0.02, 0.15) * 0.25, 0.08)
    return crush(mix(whoosh, crack, thump, hiss), 8)


def ice_shatter():
    shards = mix(*[pad(metal(f, 0.5, 0.08) * 0.22, i * 0.018) for i, f in enumerate((1800, 2500, 3100, 3700, 4400, 2200, 2900))])
    crunch = shaped(0.35, 6000, 800, 0.08) * 0.8
    tinkle = pad(mix(*[pad(metal(f, 0.2, 0.05) * 0.12, i * 0.05) for i, f in enumerate((5200, 4700, 5800, 4300))]), 0.15)
    return crush(mix(shards, crunch, tinkle), 8)


def cryo_hit():
    return crush(mix(shaped(0.25, 5000, 600, 0.06) * 0.6, metal(2800, 0.3, 0.07) * 0.3, sweep(400, 120, 0.2) * env(int(SR * 0.2), 0.001, 0.05) * 0.5), 8)


def crystal_explode():
    from weapon_fire_sounds import plasma_explode
    return mix(plasma_explode() * 0.8, ice_shatter() * 0.8, pad(sweep(70, 25, 1.2) * env(int(SR * 1.2), 0.001, 0.4) * 0.8, 0.0))


def bat_screech(f0=2400, f1=1500, d=0.35):
    x = tt(d)
    f = np.geomspace(f0, f1, len(x)) * (1 + 0.04 * np.sin(2 * np.pi * 38 * x))
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = (np.sign(np.sin(ph)) * 0.4 + np.sin(ph * 1.5) * 0.3) * np.sin(np.linspace(0, np.pi, len(x))) ** 0.7
    return crush(highpass(v + highpass(noise(d), 3000) * 0.15, 600), 7, 3)


def bat_flap():
    out = np.zeros(int(SR * 0.4))
    for i in range(3):
        f = lowpass(noise(0.07), 900) * env(int(SR * 0.07), 0.01, 0.03) * 0.8
        i0 = int(SR * i * 0.12)
        out[i0:i0 + len(f)] += f
    return out


def secret_found():
    # bright rising chime with a shimmer, readable over combat
    return crush(mix(chime([523, 659, 784, 1047, 1319], 0.07, 0.6, 0.35),
                     pad(highpass(noise(0.6), 6000) * env(int(SR * 0.6), 0.05, 0.3) * 0.12, 0.2)), 9, 1)


def key_pickup():
    return crush(mix(chime([392, 587, 784], 0.06, 0.4, 0.4, "square"), pad(metal(2200, 0.3, 0.08) * 0.3, 0.12)), 8)


def door_locked():
    buzz = np.sign(np.sin(2 * np.pi * 110 * tt(0.35))) * env(int(SR * 0.35), 0.005, 0.2) * 0.4
    rattle = mix(clk(900, 0.03, 1.0), pad(clk(800, 0.03, 0.9), 0.08), pad(metal(300, 0.25, 0.06) * 0.4, 0.02))
    return crush(mix(buzz, rattle), 8)


def door_unlock():
    clunk = mix(clk(1200, 0.04, 1.2), pad(metal(420, 0.4, 0.12) * 0.5, 0.01), pad(lowpass(noise(1.2), 350) * env(int(SR * 1.2), 0.1, 0.6) * 0.6, 0.15))
    return crush(mix(clunk, pad(chime([294, 440], 0.1, 0.5, 0.3), 0.05)), 8)


def hit_confirm():
    return crush(mix(highpass(noise(0.03), 3000) * env(int(SR * 0.03), 0.0005, 0.008) * 0.7, sweep(1800, 1800, 0.04, "square") * env(int(SR * 0.04), 0.0005, 0.012) * 0.3), 8)


def kill_confirm():
    return crush(mix(sweep(900, 1800, 0.08, "square") * env(int(SR * 0.08), 0.001, 0.04) * 0.35,
                     pad(sweep(1800, 1800, 0.12, "square") * env(int(SR * 0.12), 0.001, 0.05) * 0.3, 0.06)), 8)


def health_burst():
    return crush(mix(sweep(300, 900, 0.2) * env(int(SR * 0.2), 0.002, 0.1) * 0.4, pad(chime([784, 988, 1175], 0.04, 0.3, 0.25), 0.1)), 8)


def new_record():
    return crush(mix(chime([392, 523, 659, 784], 0.12, 0.5, 0.35, "square"), pad(chime([1047, 1319, 1568], 0.1, 0.9, 0.3), 0.5)), 8)


def cryo_equip():
    return crush(mix(clk(1500, 0.03, 1.0), pad(sweep(400, 1600, 0.25) * np.linspace(0.2, 0.6, int(SR * 0.25)), 0.03),
                     pad(metal(3000, 0.25, 0.06) * 0.25, 0.25)), 8)


def cryo_pickup():
    return crush(mix(cryo_equip(), pad(chime([523, 784, 1047], 0.07, 0.5, 0.3), 0.3)), 8)


def cryo_hum():
    x = tt(2.0)
    tone = np.sin(2 * np.pi * 220 * x) * 0.25 + np.sin(2 * np.pi * 330 * x) * 0.2 + np.sin(2 * np.pi * 55 * x) * 0.3
    shimmer = np.sin(2 * np.pi * 1760 * x) * 0.06 * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * x))
    return crush((tone + shimmer) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * x)), 9, 2)


def build():
    save("S_Cryo_Fire", cryo_fire(), 0.9)
    save("S_Ice_Shatter", ice_shatter(), 0.9)
    save("S_Cryo_Hit", cryo_hit(), 0.8)
    save("S_Crystal_Explode", crystal_explode(), 0.95)
    save("S_Bat_Screech", bat_screech(), 0.75)
    save("S_Bat_Attack", bat_screech(3200, 1800, 0.25), 0.8)
    save("S_Bat_Death", mix(bat_screech(2000, 600, 0.5), pad(bat_flap() * 0.6, 0.1)), 0.8)
    save("S_Secret_Found", secret_found(), 0.85)
    save("S_Key_Pickup", key_pickup(), 0.8)
    save("S_Door_Locked", door_locked(), 0.8)
    save("S_Door_Unlock", door_unlock(), 0.85)
    save("S_Hit_Confirm", hit_confirm(), 0.5)
    save("S_Kill_Confirm", kill_confirm(), 0.6)
    save("S_Health_Burst", health_burst(), 0.7)
    save("S_New_Record", new_record(), 0.85)
    save("S_Equip_Cryo", cryo_equip(), 0.7)
    save("S_Pickup_Cryo", cryo_pickup(), 0.8)
    save("S_Hum_Cryo", cryo_hum(), 0.5)


if __name__ == "__main__":
    build()
