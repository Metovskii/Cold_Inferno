# Cold Inferno trailer

1. Rebuild the editor (CIDemo.cpp adds the recorder), then run `Tools/record_trailer.bat`.
   The game starts in MAP_Arena with `-CIDemo -benchmark -fps=30`, fights a scripted scene in each of the
   8 maps and quits. Frames: `Saved/Demo/f00000.jpg ...`, scene cuts: `Saved/Demo/scenes.txt`.
   (If UE 5.3 is installed elsewhere, fix the UnrealEditor.exe path in the .bat.)
2. `python trailer_music.py 48` -> `trailer_music.wav` + `cues.json` (beat / hit times).
3. `python trailer_edit.py <Saved/Demo folder> ColdInferno_Trailer.mp4` (needs numpy, opencv-python, pillow, ffmpeg).
   Run it from this folder (it reads cues.json and trailer_music.wav here).
