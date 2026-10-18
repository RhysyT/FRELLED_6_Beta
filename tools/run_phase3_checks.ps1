param([switch]$Gui)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$workspaceRoot = Split-Path -Parent $repoRoot
$runName = 'run-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + [guid]::NewGuid().ToString('N').Substring(0,6)
$runPath = Join-Path $workspaceRoot ('User Stuff/Testing/Phase3-validation/' + $runName)
New-Item -ItemType Directory -Path (Join-Path $runPath 'config') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $runPath 'Temp') -Force | Out-Null
$env:FRELLED_CHECK_DIR = $runPath
$env:BLENDER_USER_CONFIG = Join-Path $runPath 'config'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:TEMP = Join-Path $runPath 'Temp'
$env:TMP = $env:TEMP
$blenderPath = Join-Path $workspaceRoot 'blender-5.2.1-windows-x64/blender.exe'
if ($env:FRELLED_BLENDER) { $blenderPath = $env:FRELLED_BLENDER }
$scriptPath = Join-Path $PSScriptRoot 'check_phase3_projects.py'
if ($Gui) { $scriptPath = Join-Path $PSScriptRoot 'review_phase3_projects.py' }
$blenderArgs = @('--factory-startup','--disable-autoexec','--python-exit-code','1','--python',$scriptPath)
if (-not $Gui) { $blenderArgs = @('--background') + $blenderArgs }
$ErrorActionPreference = 'Continue' # Native stderr is retained in the log, including failed assertions.
if ($Gui) {
    & $blenderPath --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot 'setup_phase3_gui.py') *> (Join-Path $runPath 'preferences.log')
    if ($LASTEXITCODE -ne 0) { Get-Content -LiteralPath (Join-Path $runPath 'preferences.log') -Tail 10; exit $LASTEXITCODE }
    $blenderArgs = @('--enable-autoexec','--python-exit-code','1','--python',$scriptPath)
}
& $blenderPath @blenderArgs *> (Join-Path $runPath 'blender.log')
$checkExit = $LASTEXITCODE
Write-Output "Run: $runPath"
Write-Output "Blender exit code: $checkExit"
Get-Content -LiteralPath (Join-Path $runPath 'blender.log') -Tail 18
if ($Gui -and -not (Test-Path -LiteralPath (Join-Path $runPath 'gui-checks.json'))) {
    if (Test-Path -LiteralPath (Join-Path $runPath 'gui-error.txt')) { Get-Content -LiteralPath (Join-Path $runPath 'gui-error.txt') }
    exit 1
}
exit $checkExit
