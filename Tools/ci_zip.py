"""Zips a folder under a new top folder name:  python Tools/ci_zip.py <folder> <file.zip> <top folder, . for none>"""
import os
import sys
import zipfile

src, out, top = sys.argv[1:4]
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for folder, _, files in os.walk(src):
        for f in files:
            path = os.path.join(folder, f)
            z.write(path, os.path.normpath(os.path.join(top, os.path.relpath(path, src))))
