# Plays the features that need a running game, without a window, all at once (about a minute).
#   powershell -File Tools/ci_game_tests.ps1            prints one PASS or FAIL line per test
$p = Split-Path $PSScriptRoot -Parent
$exe = "C:\Program Files\Epic Games\UE_5.3\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tests = @(@("endless", "MAP_Arena"), @("checkpoint", "MAP_Arena"), @("music", "MAP_Arena"))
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
