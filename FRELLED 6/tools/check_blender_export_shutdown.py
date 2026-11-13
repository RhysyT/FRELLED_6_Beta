"""Observe actual Blender shutdown independently of the regression runner cleanup."""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
import re
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'tools'))
from regression_paths import work, input_fits

ROOT = Path(__file__).resolve().parents[1]
OUT = work('viewer-checks/export-shutdown')
OUT.mkdir(parents=True, exist_ok=True)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def api():
    kernel = C.WinDLL('kernel32', use_last_error=True)
    for name, arguments, result in (
        ('OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        ('WaitForSingleObject', [W.HANDLE, W.DWORD], W.DWORD),
        ('TerminateProcess', [W.HANDLE, W.UINT], W.BOOL),
        ('CloseHandle', [W.HANDLE], W.BOOL)):
        fn = getattr(kernel, name)
        fn.argtypes, fn.restype = arguments, result
    return kernel


def child():
    import bpy
    import numpy as np
    from astropy.io import fits
    from regression_paths import save_project
    expected = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == expected
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.file_preview_type = 'NONE'
    bpy.context.preferences.filepaths.temporary_directory = os.environ['TEMP']
    sys.path.insert(0, str(ROOT))
    import viewer
    from viewer import jobs, project_folder, volumes
    viewer.register()
    jobs.default_workers = lambda: 2
    scene = bpy.context.scene
    scene['frelled_viewer'] = True
    project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
    tiny = OUT/'previous.fits'
    fits.writeto(tiny, np.arange(24, dtype='f4').reshape(2, 3, 4), overwrite=True)
    p = scene.frelled
    p.filepath, p.data_min, p.data_max = str(tiny), 0., 24.
    scene.frelled_encoding.encoding = 'LINEAR'
    for axis in ('xy', 'xz', 'zy'):
        setattr(p, 'export_'+axis, axis == 'xy')
        setattr(p, 'import_'+axis, axis == 'xy')
    jobs.start_job(scene, 'export')
    deadline = time.monotonic()+60
    while jobs.active:
        assert time.monotonic() < deadline
        jobs.poll_job()
        time.sleep(.005)
    assert p.status != 'Operation failed' and volumes.entries(scene)
    save_project(filepath=str(OUT/'Project/Previous.blend'))
    retained = {path: digest(path) for item in volumes.entries(scene)
                for paths in item['manifest']['projections'].values() for path in paths}
    retained[bpy.data.filepath] = digest(bpy.data.filepath)

    p.filepath = str(input_fits('M33.fits'))
    p.data_min, p.data_max = .00314159, 1.
    scene.frelled_encoding.encoding = 'LOG'
    for axis in ('xy', 'xz', 'zy'):
        setattr(p, 'export_'+axis, True)
        setattr(p, 'import_'+axis, False)
    jobs.start_job(scene, 'export')
    job = jobs.active
    assert job['process'] is not None
    deadline = time.monotonic()+30
    while True:
        log = (job['scratch']/'worker.log').read_text(errors='replace')
        match = re.search(r'Worker PIDs: (\d+), (\d+)', log)
        if match:
            break
        assert time.monotonic() < deadline and job['process'].poll() is None
        time.sleep(.005)
    scalar = job['directory']/'scalar-working.npy'
    assert scalar.is_file(), 'The export must have real scalar scratch data to clean'
    record = dict(blender=os.getpid(), coordinator=job['process'].pid,
                  workers=[int(match[1]), int(match[2])], scalar=str(scalar),
                  scratch=str(job['scratch']), images=str(job['directory']), retained=retained)
    (OUT/'ready.json').write_text(json.dumps(record, indent=2)+'\n')
    while not (OUT/'observer-ready').exists():
        assert time.monotonic() < deadline and job['process'].poll() is None
        time.sleep(.002)
    kernel = api()
    for pid in [record['coordinator'], *record['workers']]:
        handle = kernel.OpenProcess(0x100000, False, pid)
        assert handle, pid
        try:
            assert kernel.WaitForSingleObject(handle, 0) == 258, 'Export completed before shutdown'
        finally:
            kernel.CloseHandle(handle)
    assert scalar.exists() and jobs.active is job
    (OUT/'quit-requested.json').write_text(json.dumps(dict(active_export=True, scalar_present=True)))
    bpy.ops.wm.quit_blender()


def observe():
    binary = Path(os.environ['FRELLED_BLENDER'])
    command = [str(binary), '--background', '--factory-startup', '--disable-autoexec',
               '--python-exit-code', '1', '--python', str(Path(__file__).resolve()), '--', '--shutdown-child']
    kernel = api()
    handles = []
    checks = []
    process = None
    with (OUT/'blender.log').open('w', encoding='utf-8') as log:
        try:
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+100
            while not (OUT/'ready.json').exists():
                assert time.monotonic() < deadline and process.poll() is None, (OUT/'blender.log').read_text()[-2500:]
                time.sleep(.01)
            record = json.loads((OUT/'ready.json').read_text())
            assert record['blender'] == process.pid
            for pid in [record['coordinator'], *record['workers']]:
                handle = kernel.OpenProcess(0x100001, False, pid)
                assert handle, ('Cannot observe owned export process', pid)
                handles.append((pid, handle))
                assert kernel.WaitForSingleObject(handle, 0) == 258
            checks.append('Observer captured live coordinator and both worker handles before quit')
            (OUT/'observer-ready').write_text('ready\n')
            code = process.wait(timeout=30)
            assert code == 0, (code, (OUT/'blender.log').read_text()[-2500:])
            assert json.loads((OUT/'quit-requested.json').read_text())['active_export']
            checks.append('Actual Blender quit completed with an active export and exit code zero')
            # Outer runner is still alive here and has not closed its job object.
            for pid, handle in handles:
                assert kernel.WaitForSingleObject(handle, 5000) == 0, ('Export process survived Blender exit', pid)
            checks.append('All export processes exited before observer or runner cleanup')
            assert not Path(record['scalar']).exists(), 'Scalar scratch survived normal Blender exit'
            checks.append('Blender shutdown removed the actual scalar scratch array')
            assert all(Path(path).is_file() and digest(path) == sha for path, sha in record['retained'].items())
            checks.append('Previous saved blend and project PNG hashes are unchanged')
            (OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=checks, observed=record,
                exit_code=code, process_handles_signaled=[pid for pid, _ in handles]), indent=2)+'\n')
            print('BLENDER_EXPORT_SHUTDOWN_PASSED', len(checks), flush=True)
        finally:
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=5)
            for _, handle in handles:
                if kernel.WaitForSingleObject(handle, 0) == 258:
                    kernel.TerminateProcess(handle, 1)  # Failure cleanup only, after assertions.
                    kernel.WaitForSingleObject(handle, 5000)
                kernel.CloseHandle(handle)


if '--shutdown-child' in sys.argv:
    child()
else:
    observe()
