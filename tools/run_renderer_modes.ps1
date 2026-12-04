param([ValidateSet('policy','legacy','map','status','defaults','returns','controls','native-returns','dialogs','confirmation','transition')][string]$Check = 'policy')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$allowedRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing'))
$jobRoot = Join-Path $allowedRoot 'P60'
if (-not $jobRoot.StartsWith($allowedRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected test root' }
$runNumber = 1
while (Test-Path -LiteralPath (Join-Path $jobRoot "$Check-r$runNumber")) { $runNumber++ }
$runName = "$Check-r$runNumber"
$runRoot = Join-Path $jobRoot $runName
if ((Join-Path $runRoot 'renderer-modes/velocity-confirmation.png').Length -ge 240) { throw 'Test paths are too long' }
foreach ($resource in @('config','scripts','datafiles','extensions','temp','mpl')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $jobRoot $resource) | Out-Null
}
New-Item -ItemType Directory -Force -Path $runRoot | Out-Null
$env:FRELLED_WORK_DIR = $runRoot
$env:BLENDER_USER_CONFIG = Join-Path $jobRoot 'config'
$env:BLENDER_USER_SCRIPTS = Join-Path $jobRoot 'scripts'
$env:BLENDER_USER_DATAFILES = Join-Path $jobRoot 'datafiles'
$env:BLENDER_USER_EXTENSIONS = Join-Path $jobRoot 'extensions'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONNOUSERSITE = '1'
$env:MPLCONFIGDIR = Join-Path $jobRoot 'mpl'
$env:TEMP = Join-Path $jobRoot 'temp'
$env:TMP = $env:TEMP
$blender = [IO.Path]::GetFullPath((Join-Path $repo '../blender-5.2.1-windows-x64/blender.exe'))
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot 'check_flat_gpu.py') *> (Join-Path $jobRoot 'profile.log')
if ($LASTEXITCODE -ne 0) { throw 'Profile preparation failed' }
$fixture = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing/P55/intensity/Project/Intensity.blend'))
if ($Check -eq 'legacy') { $fixture = Join-Path $allowedRoot 'P59/temp/quit.blend' }
if ($Check -eq 'defaults') { $fixture = Join-Path $repo 'FRELLED 6/FRELLED_v6.0.0_dev.blend' }
$script = Join-Path $PSScriptRoot 'check_renderer_modes.py'
if ($Check -eq 'status') { $script = Join-Path $PSScriptRoot 'check_preparation_status.py' }
if ($Check -eq 'dialogs') { $script = Join-Path $PSScriptRoot 'check_renderer_dialogs.py' }
if ($Check -in @('defaults','returns','controls','native-returns')) { $script = Join-Path $PSScriptRoot 'check_renderer_returns.py' }
if ($Check -eq 'confirmation') { $script = Join-Path $PSScriptRoot 'check_gpu_confirmation.py' }
if ($Check -eq 'transition') { $script = Join-Path $PSScriptRoot 'check_renderer_transition.py' }
$arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',$script)
if ($Check -eq 'legacy') { $arguments += @('--','--legacy') }
if ($Check -eq 'map') { $arguments += @('--','--map') }
if ($Check -eq 'defaults') { $arguments += @('--','--defaults') }
if ($Check -eq 'controls') { $arguments += @('--','--controls') }
if ($Check -eq 'native-returns') { $arguments += @('--','--native-returns') }
$log = Join-Path $jobRoot ($runName + '.log')
$errorLog = Join-Path $jobRoot ($runName + '-errors.log')
$process = Start-Process -FilePath $blender -ArgumentList ($arguments | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError $errorLog
Write-Output "Started $Check checks: PID $($process.Id). Log: $log"
