"""Steam screenshots, About-section clips and the 1080p trailer from HUD-free footage.

    UnrealEditor.exe Doomlike.uproject MAP_Arena -game -CIDemo -CINoHUD -CIDemoDir=DemoSteam -benchmark -fps=30 -windowed -resx=1920 -resy=1080 -ForceRes -nosound
    python steam_media.py <Saved/DemoSteam> <trailer frames: out/ of trailer_edit.py> [--trailer: only the trailer]

Frame numbers belong to the recording of 22.12.2026; a new recording needs new numbers. Screenshots are untouched frames.
"""
import os
import subprocess
import sys

import cv2
import imageio_ffmpeg
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "Marketing", "Steam"))
DEMO, TRAILER = sys.argv[1], sys.argv[2]
FF = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y"]
SHOTS = [("buzlu_cukur", 188), ("kis_krali", 3172), ("bombaci", 1352), ("golge_katedrali", 2610), ("kale_sehri", 400), ("buz_novasi", 2792),
         ("buz_meteoru", 3124), ("kemik_mahzenleri", 1856), ("kale_sehri_2", 376), ("taht", 3232)]
CLIPS = {"arena": [(180, 283)], "weapons": [(224, 262), (376, 428), (2816, 2854), (1826, 1868)],
         "powers": [(2786, 2828), (2184, 2216), (3098, 3146)], "bosses": [(2690, 2732), (2590, 2614), (1636, 1680), (3160, 3190), (3214, 3242)]}


def path(i):
    return os.path.join(DEMO, "f%05d.jpg" % i)


ONLY_TRAILER = "--trailer" in sys.argv
for d in ("ekran_goruntuleri", "about", "trailer"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
for n, (name, i) in enumerate([] if ONLY_TRAILER else SHOTS, 1):
    im = cv2.imread(path(i))
    assert im.shape[:2] == (1080, 1920)
    cv2.imwrite(f"{OUT}/ekran_goruntuleri/{n:02d}_{name}.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95])
for name, parts in ({} if ONLY_TRAILER else CLIPS).items():
    p = subprocess.Popen(FF + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1170x658", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "slow",
                               "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", f"{OUT}/about/{name}.mp4"], stdin=subprocess.PIPE)
    for a, b in parts:
        for i in range(a, b + 1):
            p.stdin.write(cv2.resize(cv2.imread(path(i)), (1170, 658), interpolation=cv2.INTER_AREA).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    mb = os.path.getsize(f"{OUT}/about/{name}.mp4") / 1e6
    print(name, round(sum(b - a + 1 for a, b in parts) / 30, 1), "s", round(mb, 2), "MB")
    assert mb < 5
subprocess.run(FF + ["-framerate", "30", "-i", TRAILER + "/t%05d.jpg", "-i", HERE + "/trailer/trailer_music.wav", "-map", "0:v", "-map", "1:a",
                     "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p", "-color_range", "tv",
                     "-c:v", "libx264", "-preset", "medium", "-b:v", "12M", "-maxrate", "18M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-c:a", "aac",
                     "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", OUT + "/trailer/ColdInferno_Trailer_1080p.mp4"], check=True)
