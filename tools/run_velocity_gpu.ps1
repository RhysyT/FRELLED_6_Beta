param([ValidateSet('policy','returns','confirmation','transition','velocity')][string]$Check = 'velocity')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$allowedRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing'))
$jobRoot = Join-Path $allowedRoot 'P61'
if (-not $jobRoot.StartsWith($allowedRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected test root' }
$runNumber = 1
while (Test-Path -LiteralPath (Join-Path $jobRoot "$Check-r$runNumber")) { $runNumber++ }
$runName = "$Check-r$runNumber"
$runRoot = Join-Path $jobRoot $runName
$expectedLongest = Join-Path $runRoot ('Assets/Cubes/' + ('a' * 64) + '/ZY/00000000.png')
if ($expectedLongest.Length -ge 240) { throw 'Test paths are too long' }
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
$script = Join-Path $PSScriptRoot 'check_renderer_modes.py'
if ($Check -eq 'returns') { $script = Join-Path $PSScriptRoot 'check_renderer_returns.py' }
if ($Check -eq 'confirmation') { $script = Join-Path $PSScriptRoot 'check_gpu_confirmation.py' }
if ($Check -eq 'velocity') { $script = Join-Path $PSScriptRoot 'check_velocity_gpu.py' }
if ($Check -eq 'transition') { $script = Join-Path $PSScriptRoot 'check_renderer_transition.py' }
$arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',$script)
$log = Join-Path $jobRoot ($runName + '.log')
$errorLog = Join-Path $jobRoot ($runName + '-errors.log')
$process = Start-Process -FilePath $blender -ArgumentList ($arguments | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError $errorLog
Write-Output "Started $Check checks: PID $($process.Id). Log: $log"
