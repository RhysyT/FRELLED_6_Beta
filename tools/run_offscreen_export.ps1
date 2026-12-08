param(
    [ValidateSet('feasibility','integration','particles','refinements','selection','edit_transitions','map_steps','velocity','confirmation','policy')][string]$Check = 'integration',
    [string]$RoutingRef = ''
)
$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$allowedRoot = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing'))
$jobRoot = Join-Path $allowedRoot 'P62'
if ($Check -eq 'refinements') { $jobRoot = Join-Path $allowedRoot 'P63' }
if ($Check -eq 'selection') { $jobRoot = Join-Path $allowedRoot 'P64' }
if ($Check -eq 'edit_transitions') { $jobRoot = Join-Path $allowedRoot 'P65' }
if ($Check -eq 'map_steps') { $jobRoot = Join-Path $allowedRoot 'P64' }
if ($Check -in @('velocity','confirmation','policy')) { $jobRoot = Join-Path $allowedRoot 'P64' }
if (-not $jobRoot.StartsWith($allowedRoot + [IO.Path]::DirectorySeparatorChar)) { throw 'Unexpected test root' }
$runNumber = 1
while (Test-Path -LiteralPath (Join-Path $jobRoot "r$runNumber")) { $runNumber++ }
$runName = "r$runNumber"
$runRoot = Join-Path $jobRoot $runName
$expectedLongest = Join-Path $runRoot ('Assets/Cubes/' + ('a' * 64) + '/ZY/00000000.png')
if ($Check -eq 'edit_transitions') {
    $expectedLongest = Join-Path $runRoot ('edit-transitions/Project/Assets/Cubes/M33__export__' + ('a' * 32) + '/ZY/M33_ZY_00000000.png')
}
if ($expectedLongest.Length -ge 240) { throw 'Test paths are too long' }
foreach ($resource in @('config','scripts','datafiles','extensions','temp','mpl')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $runRoot $resource) | Out-Null
}
New-Item -ItemType Directory -Force -Path $runRoot | Out-Null
$env:FRELLED_WORK_DIR = $runRoot
$env:BLENDER_USER_CONFIG = Join-Path $runRoot 'config'
$env:BLENDER_USER_SCRIPTS = Join-Path $runRoot 'scripts'
$env:BLENDER_USER_DATAFILES = Join-Path $runRoot 'datafiles'
$env:BLENDER_USER_EXTENSIONS = Join-Path $runRoot 'extensions'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONNOUSERSITE = '1'
$env:FRELLED_IMAGE_REPOSITORY = Join-Path $runRoot 'repo'
$env:FRELLED_MANAGEMENT_SETTINGS = Join-Path $runRoot 'management.json'
$env:MPLCONFIGDIR = Join-Path $runRoot 'mpl'
$env:TEMP = Join-Path $runRoot 'temp'
$env:TMP = $env:TEMP
$blender = [IO.Path]::GetFullPath((Join-Path $repo '../blender-5.2.1-windows-x64/blender.exe'))
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $PSScriptRoot 'check_flat_gpu.py') *> (Join-Path $jobRoot 'profile.log')
if ($LASTEXITCODE -ne 0) { throw 'Profile preparation failed' }
$fixture = [IO.Path]::GetFullPath((Join-Path $repo '../Beta Release Testing/P55/intensity/Project/Intensity.blend'))
$script = if ($Check -eq 'feasibility') { 'check_offscreen_export.py' } else { 'check_direct_gpu_export.py' }
$arguments = @('--factory-startup','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot $script))
if ($Check -eq 'refinements') {
    $arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot 'check_stage40_refinements.py'))
}
if ($Check -eq 'selection') {
    $arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot 'check_stage40_selection.py'))
}
if ($Check -eq 'map_steps') {
    $arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot 'check_stage40_selection.py'),'--','--map-controls-only')
}
if ($Check -eq 'edit_transitions') {
    $arguments = @('--factory-startup','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot 'check_stage40_edit_transitions.py'))
    if ($RoutingRef) { $arguments += @('--','--routing-ref',$RoutingRef) }
}
$gpuChecks = @{velocity='check_velocity_gpu.py';confirmation='check_gpu_confirmation.py';policy='check_renderer_modes.py'}
if ($gpuChecks.ContainsKey($Check)) {
    $arguments = @('--factory-startup','--enable-event-simulate','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--enable-autoexec',$fixture,'--python',(Join-Path $PSScriptRoot $gpuChecks[$Check]))
}
if ($Check -eq 'particles') {
    $arguments = @('--factory-startup','--gpu-backend','opengl','--window-geometry','40','40','1350','920','--disable-autoexec','--python',(Join-Path $PSScriptRoot 'check_particle_animation.py'))
}
$log = Join-Path $jobRoot ($runName + '.log')
$errorLog = Join-Path $jobRoot ($runName + '-errors.log')
$process = Start-Process -FilePath $blender -ArgumentList ($arguments | ForEach-Object { '"' + $_ + '"' }) -WindowStyle Hidden -PassThru -RedirectStandardOutput $log -RedirectStandardError $errorLog
Write-Output "Started offscreen checks: PID $($process.Id). Log: $log"
