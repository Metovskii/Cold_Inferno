# Plays the features that need a running game, without a window, three at a time (about two minutes).
#   powershell -File Tools/ci_game_tests.ps1 [-Batch 0|1]      prints one PASS or FAIL line per test
param([int[]]$Batch = @(0, 1))
$p = Split-Path $PSScriptRoot -Parent
$exe = "C:\Program Files\Epic Games\UE_5.3\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$batches = @(@(@("endless", "MAP_Arena"), @("checkpoint", "MAP_Arena"), @("music", "MAP_Arena")),
             @(@("checkpoint", "MAP_04_Sehir"), @("checkpoint", "MAP_06_Meydan"), @("checkpoint", "MAP_08_Sarnic")))
foreach ($n in $Batch) {
$tests = $batches[$n]
$running = foreach ($t in $tests) {
    $log = "Test_$($t[0])_$($t[1]).log"
    $a = "`"$p\Doomlike.uproject`" $($t[1]) -game -CITest=$($t[0]) -nullrhi $(if ($t[0] -ne "music") { "-nosound" }) -unattended -nosplash -log=$log"
    @{ Name = "$($t[0]) $($t[1])"; Log = "$p\Saved\Logs\$log"; Proc = Start-Process $exe $a -PassThru -WindowStyle Hidden }
}
foreach ($r in $running) {
    if (-not $r.Proc.WaitForExit(150000)) { $r.Proc.Kill(); "TIMEOUT $($r.Name)" }
    "--- $($r.Name)"
    Select-String -Path $r.Log -Pattern "CITEST |Error:|Fatal|Assertion" | ForEach-Object { $_.Line } | Select-Object -Last 14
}
}
