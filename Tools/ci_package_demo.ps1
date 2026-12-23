# Builds the free demo: a Shipping package that holds only the main menu and MAP_Demo, wrapped in one setup program.
#   powershell -File Tools/ci_package_demo.ps1 [-SetupOnly]    writes PackagedDemo/ColdInferno_Demo_Setup.exe
# -SetupOnly wraps the package of the last run again. The game sees that the campaign maps are missing
# (FCIRun::IsDemoBuild) and shows only the demo in its menu. The setup itself is Tools/Setup/Setup.cs.
param([switch]$SetupOnly)
$ErrorActionPreference = "Stop"
$p = Split-Path $PSScriptRoot -Parent
$out = "$p\PackagedDemo"
$ue = "C:\Program Files\Epic Games\UE_5.3\Engine"
if (-not $SetupOnly) {
    $log = "$p\Saved\Logs\PackageDemo.log"
    # The three bosses that only the campaign has stay out of the demo. The rule file exists only during this run,
    # because the full game's package reads the same file name.
    $bosses = "Boss", "Kolos", "Rahibe"
    $rules = "$p\Config\DefaultPakFileRules.ini"
    if (Test-Path $rules) { "$rules already exists, remove it or merge it first"; exit 1 }
    $lines = @("[ColdInfernoDemo]", "bExcludeFromPaks=true", "bOverrideChunkManifest=true")
    foreach ($b in $bosses) {
        $lines += "+Files=`".../ColdInferno/Enemies/BP_Enemy_$b.*`"", "+Files=`".../ColdInferno/Enemies/$b/...`"", "+Files=`".../ColdInferno/Textures/Enemies/T_${b}_Sheet.*`""
    }
    $lines | Out-File $rules -Encoding ascii
    $ErrorActionPreference = "Continue"
    try {
    & "$ue\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$p\Doomlike.uproject" -noP4 -platform=Win64 -clientconfig=Shipping `
        -build -cook -map=/Game/ColdInferno/Maps/MAP_MainMenu+/Game/ColdInferno/Maps/MAP_Demo -stage "-stagingdirectory=$p\Saved\StagedDemo" -pak -archive "-archivedirectory=$out" -nodebuginfo -utf8output -unattended *> $log
    $code = $LASTEXITCODE
    } finally { Remove-Item $rules }
    if ($code -ne 0) { "package failed, see $log"; exit 1 }
    $ErrorActionPreference = "Stop"
    $maps = (Get-ChildItem "$p\Saved\Cooked\Windows\Doomlike\Content" -Recurse -Filter "*.umap").Name
    "maps: $($maps -join ', ')"
    if (Compare-Object $maps @("MAP_Demo.umap", "MAP_MainMenu.umap")) { "unexpected maps in the demo"; exit 1 }
    $index = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes("$out\Windows\Doomlike\Content\Paks\Doomlike-Windows.utoc"))
    if (-not $index.Contains("BP_Enemy_KisKrali")) { "cannot read the file list of the package"; exit 1 }
    foreach ($b in $bosses) { if ($index.Contains("BP_Enemy_$b.") -or $index.Contains("T_${b}_Sheet")) { "$b is still in the demo"; exit 1 } }
    "campaign bosses left out: $($bosses -join ', ')"
}

# What the player gets: the game and the few system files it needs, so nothing else has to be installed.
$game = "$out\Game"
if (Test-Path $game) { Remove-Item $game -Recurse -Force }
robocopy "$out\Windows" $game /MIR /XF *.pdb Manifest_*.txt "Doomlike.exe" "Cold Inferno Demo.exe" /XD Extras /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { "copy failed"; exit 1 }
$bin = "$game\Doomlike\Binaries\Win64"
Move-Item "$bin\Doomlike-Win64-Shipping.exe" "$bin\Cold Inferno Demo.exe"
$crt = Get-ChildItem "C:\Program Files\Microsoft Visual Studio\2022\*\VC\Redist\MSVC\*\x64\Microsoft.VC143.CRT" -Directory | Sort-Object FullName | Select-Object -Last 1
Copy-Item "$($crt.FullName)\*.dll" $bin
Copy-Item "$ue\Binaries\ThirdParty\AppLocalDependencies\Win64\DirectX\xinput1_3.dll" $bin

$src = "$PSScriptRoot\Setup"
$csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$opt = @("/nologo", "/optimize+", "/target:winexe", "/platform:anycpu", "/utf8output", "/win32icon:$p\Build\Windows\Application.ico", "/win32manifest:$src\Setup.manifest",
    "/r:System.dll", "/r:System.Core.dll", "/r:Microsoft.CSharp.dll", "/r:System.Drawing.dll", "/r:System.Windows.Forms.dll", "/r:System.IO.Compression.dll")
& $csc @opt "/out:$game\Uninstall.exe" "$src\Setup.cs"
if ($LASTEXITCODE -ne 0) { exit 1 }
python "$PSScriptRoot\ci_zip.py" $game "$out\payload.zip" .
(Get-FileHash "$out\payload.zip").Hash | Out-File "$out\payload.sha256" -Encoding ascii
$setup = "$out\ColdInferno_Demo_Setup.exe"
& $csc @opt "/out:$setup" "/resource:$out\payload.zip,payload.zip" "/resource:$out\payload.sha256,payload.sha256" "/resource:$src\banner.png,banner.png" "$src\Setup.cs"
if ($LASTEXITCODE -ne 0) { exit 1 }
"$([math]::Round((Get-Item $setup).Length / 1MB, 1)) MB  SHA-256 $((Get-FileHash $setup).Hash)"
