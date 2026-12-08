$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$allowedRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing'))
$jobRoot = Join-Path $allowedRoot 'P66'
$runNumber = 1
while (Test-Path -LiteralPath (Join-Path $jobRoot "r$runNumber")) { $runNumber++ }
$runRoot = [IO.Path]::GetFullPath((Join-Path $jobRoot "r$runNumber"))
if (-not $runRoot.StartsWith($allowedRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected test root' }
if ((Join-Path $runRoot 'invalid-folder.png').Length -ge 240) { throw 'Test paths are too long' }
foreach ($resource in @('config','scripts','datafiles','extensions','temp')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $runRoot $resource) | Out-Null
}
$env:FRELLED_WORK_DIR = $runRoot
$env:BLENDER_USER_CONFIG = Join-Path $runRoot 'config'
$env:BLENDER_USER_SCRIPTS = Join-Path $runRoot 'scripts'
$env:BLENDER_USER_DATAFILES = Join-Path $runRoot 'datafiles'
$env:BLENDER_USER_EXTENSIONS = Join-Path $runRoot 'extensions'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONNOUSERSITE = '1'
$env:TEMP = Join-Path $runRoot 'temp'
$env:TMP = $env:TEMP
$blender = [IO.Path]::GetFullPath((Join-Path $repo '../blender-5.2.1-windows-x64/blender.exe'))
$script = Join-Path $PSScriptRoot 'check_working_folder_popup.py'
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python $script *> (Join-Path $runRoot 'prepare.log')
if ($LASTEXITCODE -ne 0) { throw 'Profile preparation failed' }
$arguments = @('--factory-startup','--enable-event-simulate','--window-geometry','40','40','1350','920','--disable-autoexec','--python',$script)
$process = Start-Process -FilePath $blender -ArgumentList ($arguments | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runRoot 'checks.log') -RedirectStandardError (Join-Path $runRoot 'errors.log')
Write-Output "Started working-folder popup checks: PID $($process.Id). Results: $runRoot"
