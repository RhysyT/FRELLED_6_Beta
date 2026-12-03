param([ValidateSet('probe','integration','confirmation','transition','height-ui')][string]$Check = 'probe')
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$jobRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing/P59'))
$allowedRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing'))
if (-not $jobRoot.StartsWith($allowedRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected test root' }
$runNumber = 1
while (Test-Path -LiteralPath (Join-Path $jobRoot "$Check-r$runNumber")) { $runNumber++ }
$runName = "$Check-r$runNumber"
$runRoot = Join-Path $jobRoot $runName
$expectedLongest = Join-Path $runRoot 'flat-gpu/orthographic-XY-channel-last-GPU.png'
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
$script = Join-Path $PSScriptRoot 'check_flat_gpu.py'
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python $script *> (Join-Path $jobRoot 'profile.log')
if ($LASTEXITCODE -ne 0) { throw 'Profile preparation failed' }
$arguments = @('--factory-startup','--gpu-backend','opengl','--window-geometry','40','40','1350','920')
if ($Check -ne 'probe') {
    $fixture = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing/P55/intensity/Project/Intensity.blend'))
    $arguments += @('--enable-autoexec', $fixture)
} else { $arguments += '--disable-autoexec' }
if ($Check -eq 'confirmation') { $script = Join-Path $PSScriptRoot 'check_gpu_confirmation.py' }
if ($Check -eq 'transition') { $script = Join-Path $PSScriptRoot 'check_renderer_transition.py' }
$arguments += @('--python', $script)
if ($Check -eq 'integration') { $arguments += @('--','--integration') }
if ($Check -eq 'height-ui') { $arguments += @('--','--height-ui') }
$log = Join-Path $jobRoot ($runName + '.log')
$errorLog = Join-Path $jobRoot ($runName + '-errors.log')
$process = Start-Process -FilePath $blender -ArgumentList ($arguments | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError $errorLog
Write-Output "Started $Check checks: PID $($process.Id). Log: $log"
