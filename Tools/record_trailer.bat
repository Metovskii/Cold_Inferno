@echo off
rem Cold Inferno trailer recorder: plays scripted fights in every map, frames go to Saved\Demo
start "" "C:\Program Files\Epic Games\UE_5.3\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0..\Doomlike.uproject" MAP_Arena -game -CIDemo -benchmark -fps=30 -windowed -resx=1600 -resy=900 -nosound -nosplash
