# Builds the free demo: a Shipping package that holds only the main menu and MAP_Demo, cleaned up and zipped.
#   powershell -File Tools/ci_package_demo.ps1      writes PackagedDemo/ColdInferno_Demo.zip and prints its SHA-256
# The game sees that the campaign maps are missing (FCIRun::IsDemoBuild) and shows only the demo in its menu.
$p = Split-Path $PSScriptRoot -Parent
$out = "$p\PackagedDemo"
$log = "$p\Saved\Logs\PackageDemo.log"
& "C:\Program Files\Epic Games\UE_5.3\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$p\Doomlike.uproject" -noP4 -platform=Win64 -clientconfig=Shipping `
    -build -cook -map=/Game/ColdInferno/Maps/MAP_MainMenu+/Game/ColdInferno/Maps/MAP_Demo -stage "-stagingdirectory=$p\Saved\StagedDemo" -pak -archive "-archivedirectory=$out" -prereqs -nodebuginfo -utf8output -unattended *> $log
if ($LASTEXITCODE -ne 0) { "package failed, see $log"; exit 1 }
$maps = (Get-ChildItem "$p\Saved\Cooked\Windows\Doomlike\Content" -Recurse -Filter "*.umap").Name
"maps: $($maps -join ', ')"
if (Compare-Object $maps @("MAP_Demo.umap", "MAP_MainMenu.umap")) { "unexpected maps in the demo"; exit 1 }
$w = "$out\Windows"
Get-ChildItem $w -Recurse -Include "*.pdb", "Manifest_*.txt" | Remove-Item
Move-Item "$w\Doomlike.exe" "$w\Cold Inferno Demo.exe" -Force
$zip = "$out\ColdInferno_Demo.zip"
if (Test-Path $zip) { Remove-Item $zip }
python "$PSScriptRoot\ci_zip.py" $w $zip "Cold Inferno Demo"
"$([math]::Round((Get-Item $zip).Length / 1MB, 1)) MB  SHA-256 $((Get-FileHash $zip).Hash)"
