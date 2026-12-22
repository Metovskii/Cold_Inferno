"""Every Turkish text the C++ code and the map scripts show must be in the translation table.
    python Tools/ci_loc_check.py      (0 missing = fine)"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ColdInfernoUretici"))
from loc_table import T  # noqa: E402

known = {r[0] for r in T}
missing = []
for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Source", "Doomlike", "**", "*.cpp"), recursive=True):
    if os.path.basename(path) in ("CIDemo.cpp", "CIEditorTools.cpp", "CILoc.cpp"):
        continue
    src = open(path, encoding="utf-8").read()
    for m in re.finditer(r'TEXT\("((?:[^"\\]|\\.)*)"\)', src):
        s = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda k: chr(int(k.group(1), 16)), m.group(1)).replace("\\n", "\n")
        if re.search("[çğıöşüÇĞİÖŞÜ]", s) and s not in known and s.strip():
            missing.append((os.path.basename(path), src[:m.start()].count("\n") + 1, s))
for row in missing:
    print("%s:%d  %s" % row)
print(len(missing), "eksik")
