"""Cold Inferno v0.9 sounds: abilities, bomber, shade, the three new bosses, shields, breakable walls,
timed doors and level ambience loops."""
import numpy as np
from sounds import SR, env, noise, lowpass, highpass, sweep, crush, mix, pad, save
from weapon_sounds import clk, metal, tt
from weapon_fire_sounds import shaped, echo, roar
from sounds_v8 import chime, ice_shatter, bat_screech


def nova():
    boom = sweep(160, 35, 1.2) * env(int(SR * 1.2), 0.002, 0.45) * 1.0
    wind = lowpass(noise(1.4), np.geomspace(9000, 500, int(SR * 1.4))) * env(int(SR * 1.4), 0.01, 0.6) * 0.7
    return crush(mix(boom, wind, pad(ice_shatter() * 0.7, 0.05), pad(chime([1047, 1568, 2093], 0.03, 0.8, 0.2), 0.0)), 8)


def dash():
    whoosh = lowpass(noise(0.6), np.geomspace(1200, 9000, int(SR * 0.6))) * np.sin(np.linspace(0, np.pi, int(SR * 0.6))) * 0.9
    thrum = sweep(90, 260, 0.5) * env(int(SR * 0.5), 0.01, 0.25) * 0.6
    return crush(mix(whoosh, thrum, pad(metal(2600, 0.3, 0.06) * 0.2, 0.05)), 8)


def meteor_call():
    rise = sweep(200, 1400, 0.7) * np.linspace(0.1, 0.6, int(SR * 0.7))
    whistle = sweep(3000, 900, 0.75, "square") * np.linspace(0.05, 0.25, int(SR * 0.75))
    return crush(mix(rise, whistle, lowpass(noise(0.75), 2000) * np.linspace(0.1, 0.7, int(SR * 0.75))), 8)


def meteor_impact():
    from weapon_fire_sounds import plasma_explode
    boom = sweep(90, 22, 1.8) * env(int(SR * 1.8), 0.001, 0.7) * 1.2
    rumble = lowpass(noise(2.0), 300) * env(int(SR * 2.0), 0.01, 1.0) * 1.0
    return crush(mix(boom, rumble, plasma_explode() * 0.6, pad(ice_shatter() * 0.9, 0.02)), 8)


def ability_ready():
    return crush(mix(chime([659, 988, 1319], 0.05, 0.4, 0.3), pad(highpass(noise(0.3), 7000) * env(int(SR * 0.3), 0.02, 0.15) * 0.1, 0.05)), 9, 1)


def ability_get():
    return crush(mix(chime([392, 523, 659, 784, 1047], 0.09, 0.9, 0.35, "square"), pad(chime([1319, 1568, 2093], 0.08, 1.2, 0.25), 0.45),
                     pad(sweep(80, 40, 1.5) * env(int(SR * 1.5), 0.01, 0.6) * 0.6, 0.0)), 8)


def bomber_fuse():
    x = tt(0.8)
    fizz = highpass(noise(0.8), 4000) * (0.4 + 0.3 * np.sin(2 * np.pi * 23 * x))
    giggle = mix(*[pad(sweep(900 + i * 60, 1300 + i * 80, 0.07, "square") * env(int(SR * 0.07), 0.002, 0.04) * 0.3, i * 0.09) for i in range(4)])
    return crush(mix(fizz * 0.5, giggle), 7)


def bomber_explode():
    from weapon_fire_sounds import plasma_explode
    return crush(mix(plasma_explode() * 0.9, pad(sweep(110, 30, 0.9) * env(int(SR * 0.9), 0.001, 0.3) * 0.9, 0.0), ice_shatter() * 0.5), 8)


def bomber_death():
    return crush(mix(sweep(1200, 300, 0.25, "square") * env(int(SR * 0.25), 0.002, 0.1) * 0.4, shaped(0.3, 4000, 600, 0.08) * 0.5), 8)


def shade_blink():
    x = tt(0.45)
    swoop = sweep(2200, 200, 0.45) * env(int(SR * 0.45), 0.01, 0.2) * 0.4
    air = lowpass(noise(0.45), np.geomspace(6000, 300, len(x))) * env(len(x), 0.002, 0.15) * 0.7
    return crush(echo(mix(swoop, air), 0.07, 0.4, 3), 8)


def shade_wail(f0=520, f1=330, d=0.9):
    x = tt(d)
    f = np.geomspace(f0, f1, len(x)) * (1 + 0.03 * np.sin(2 * np.pi * 6 * x))
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = (np.sin(ph) * 0.5 + np.sin(ph * 2.01) * 0.25 + np.sin(ph * 0.5) * 0.2) * np.sin(np.linspace(0, np.pi, len(x)))
    return crush(echo(v + highpass(noise(d), 3000) * 0.06, 0.11, 0.35, 3), 8, 2)


def colossus_roar():
    return crush(mix(roar(70, 45, 1.6, 1.0), pad(lowpass(noise(1.6), 250) * env(int(SR * 1.6), 0.05, 0.8) * 0.8, 0.0)), 8)


def colossus_throw():
    grunt = roar(120, 80, 0.4, 0.9) * 0.7
    whoosh = pad(lowpass(noise(0.5), np.geomspace(800, 4000, int(SR * 0.5))) * np.sin(np.linspace(0, np.pi, int(SR * 0.5))) * 0.6, 0.15)
    return crush(mix(grunt, whoosh, pad(clk(300, 0.06, 1.0), 0.1)), 8)


def priestess_cast():
    return crush(mix(chime([233, 277, 330, 392], 0.06, 0.9, 0.3), pad(shade_wail(700, 500, 0.7) * 0.5, 0.05)), 8)


def priestess_laugh():
    parts = [pad(shade_wail(800 - i * 40, 650 - i * 40, 0.16) * 0.7, i * 0.15) for i in range(5)]
    return crush(echo(mix(*parts), 0.13, 0.35, 3), 8)


def king_roar():
    return crush(mix(roar(55, 38, 2.2, 1.1), pad(ice_shatter() * 0.4, 0.3), pad(chime([110, 165], 0.2, 1.8, 0.4), 0.0)), 8)


def shield_up():
    return crush(mix(sweep(200, 1200, 0.6) * env(int(SR * 0.6), 0.01, 0.4) * 0.5, pad(chime([523, 784, 1047, 1568], 0.05, 1.0, 0.3), 0.15),
                     highpass(noise(0.8), 5000) * env(int(SR * 0.8), 0.05, 0.4) * 0.15), 8)


def shield_break():
    return crush(mix(ice_shatter() * 1.0, pad(ice_shatter() * 0.7, 0.07), sweep(400, 60, 0.9) * env(int(SR * 0.9), 0.001, 0.3) * 0.8), 8)


def shield_block():
    return crush(mix(metal(1900, 0.25, 0.06) * 0.5, metal(2700, 0.2, 0.05) * 0.3, clk(2400, 0.02, 0.8)), 8)


def wall_chip():
    return crush(mix(clk(700, 0.03, 1.0), shaped(0.12, 3000, 500, 0.03) * 0.6), 8)


def wall_break():
    rumble = lowpass(noise(1.6), 400) * env(int(SR * 1.6), 0.005, 0.6) * 1.0
    crack = shaped(0.5, 5000, 400, 0.12) * 0.9
    rocks = mix(*[pad(clk(300 + i * 70, 0.05, 0.8), 0.15 + i * 0.09) for i in range(8)])
    return crush(mix(rumble, crack, rocks), 8)


def clock_tick():
    return crush(mix(clk(2600, 0.015, 1.0), pad(clk(1800, 0.02, 0.6), 0.004)), 8)


def amb_wind():
    d = 8.0
    x = tt(d)
    base = lowpass(noise(d), 600) * (0.55 + 0.45 * np.sin(2 * np.pi * x / d * 2) ** 2)
    gust = lowpass(noise(d), 2200) * np.clip(np.sin(2 * np.pi * x / d * 3), 0, 1) ** 3 * 0.5
    howl = np.sin(2 * np.pi * (330 + 40 * np.sin(2 * np.pi * x / d)) * x) * 0.05 * np.clip(np.sin(2 * np.pi * x / d * 2 + 1), 0, 1)
    v = base + gust + howl
    fade = int(SR * 0.4)
    v[:fade] *= np.linspace(0, 1, fade); v[-fade:] *= np.linspace(1, 0, fade)
    return v


def amb_dark():
    d = 8.0
    x = tt(d)
    drone = np.sin(2 * np.pi * 55 * x) * 0.3 + np.sin(2 * np.pi * 82.4 * x) * 0.18 + np.sin(2 * np.pi * 110.5 * x) * 0.08
    drone *= 0.75 + 0.25 * np.sin(2 * np.pi * x / d)
    drips = mix(*[pad(metal(1300 + i * 170, 0.2, 0.05) * 0.12, 0.7 + i * 1.9) for i in range(4)])
    drips = np.pad(drips, (0, max(0, len(x) - len(drips))))[:len(x)]
    v = drone + lowpass(noise(d), 200) * 0.25 + drips
    fade = int(SR * 0.4)
    v[:fade] *= np.linspace(0, 1, fade); v[-fade:] *= np.linspace(1, 0, fade)
    return crush(v, 10, 1)


def build():
    save("S_Ability_Nova", nova(), 0.95)
    save("S_Ability_Dash", dash(), 0.85)
    save("S_Ability_Meteor", meteor_call(), 0.8)
    save("S_Meteor_Impact", meteor_impact(), 0.98)
    save("S_Ability_Ready", ability_ready(), 0.6)
    save("S_Ability_Get", ability_get(), 0.9)
    save("S_Bomber_Fuse", bomber_fuse(), 0.7)
    save("S_Bomber_Explode", bomber_explode(), 0.95)
    save("S_Bomber_Death", bomber_death(), 0.7)
    save("S_Shade_Blink", shade_blink(), 0.75)
    save("S_Shade_Wail", shade_wail(), 0.75)
    save("S_Shade_Attack", shade_wail(900, 600, 0.35), 0.8)
    save("S_Shade_Death", shade_wail(600, 120, 1.2), 0.8)
    save("S_Colossus_Roar", colossus_roar(), 0.95)
    save("S_Colossus_Throw", colossus_throw(), 0.9)
    save("S_Priestess_Cast", priestess_cast(), 0.85)
    save("S_Priestess_Laugh", priestess_laugh(), 0.85)
    save("S_King_Roar", king_roar(), 0.95)
    save("S_Shield_Up", shield_up(), 0.85)
    save("S_Shield_Break", shield_break(), 0.95)
    save("S_Shield_Block", shield_block(), 0.6)
    save("S_Wall_Chip", wall_chip(), 0.6)
    save("S_Wall_Break", wall_break(), 0.95)
    save("S_Clock_Tick", clock_tick(), 0.6)
    save("S_Amb_Wind", amb_wind(), 0.5)
    save("S_Amb_Dark", amb_dark(), 0.5)


if __name__ == "__main__":
    build()
