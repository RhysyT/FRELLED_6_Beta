"""Focused Windows runtime/bootstrap checks in the retained Stage 2 test install.

No downloads, wheel installation or extension lifecycle checks. All generated
files use a unique job under Beta Release Testing, with isolated user resources.
"""
import ast
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
VIEWER = REPO / 'FRELLED 6/viewer'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inside_blender():
    import bpy
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(VIEWER.parent))
    import viewer
    from viewer import jobs, runtime_locations as locations
    from viewer.process_tree import ProcessTree
    from viewer import work_paths
    out = Path(os.environ['FRELLED_STAGE3A_OUT'])
    assert out.is_relative_to(work_paths.root())
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == out / 'config'
    bpy.context.preferences.use_preferences_save = False
    before_path, before_modules = list(sys.path), dict(sys.modules)
    report = dict(python=str(locations.python_executable()),
                  sites=[str(p) for p in locations.dependency_sites()])
    assert locations.python_executable().is_relative_to(Path(sys.prefix).resolve())
    assert locations.resource('docs', 'help', 'analysis-spectra.md').is_file()
    try:
        locations.resource('..', 'outside')
    except ValueError:
        pass
    else:
        raise AssertionError('Resource path escape accepted')
    assert report['sites'], 'Expected retained Stage 2 managed dependencies'

    def command(script, *args):
        return locations.worker_command(script, *args)

    def execute(name, argv, limit=1, expected=0):
        with (out / (name + '.log')).open('w', encoding='utf-8') as log:
            tree = ProcessTree(limit)
            try:
                process = tree.start(argv, log)
                process.wait(timeout=60)
                assert process.returncode == expected, (out / (name + '.log')).read_text()
                tree.stop()
                assert tree.counts()[0] == 0
            finally:
                tree.close()

    # Probe all scientific entry point imports without running their network/UI
    # mains. The fixture also verifies child isolation and managed module origins.
    probe = out / 'imports.py'
    probe.write_text('''import json,runpy,sys
from pathlib import Path
import numpy,astropy,scipy,skimage,parmap,PySide6,OpenImageIO
from worker_bootstrap import wait_for_start
assert wait_for_start()
assert sys.flags.isolated and sys.flags.dont_write_bytecode
assert 'bpy' not in sys.modules
assert not any('stage3a-poison' in p for p in sys.path)
root=Path(sys.argv[1])
sys.path.insert(0,str(root))
for script in ('External_RenderImages.py','particle_worker.py','catalogue_worker.py',
               'query_worker.py','query_transport.py','survey_worker.py',
               'spectrum_job.py','resolve_source.py'):
    runpy.run_path(str(root/script),run_name='stage3a_import')
Path(sys.argv[2]).write_text(json.dumps({m.__name__:m.__file__ for m in
    (numpy,astropy,scipy,skimage,parmap,PySide6,OpenImageIO)},indent=2))
''', encoding='utf-8')
    execute('imports', command(probe, VIEWER, out / 'imports.json'))
    origins = json.loads((out / 'imports.json').read_text())
    assert 'extensions' in origins['astropy']
    report['entry_point_imports'] = 8
    report['child_origins'] = origins

    # Real exporter entry point with two spawned workers, tiny synthetic FITS.
    import numpy as np
    from astropy.io import fits
    source = out / 'tiny.fits'
    fits.PrimaryHDU(np.arange(60, dtype='float32').reshape(3, 4, 5)).writeto(source)
    request = dict(version=2, source=str(source), operation='export', workers=2,
        directory=str(out / 'images'), projections=['XY'], sparse_factor=0,
        settings=dict(low=0., high=59., log=False), storage='PNG16')
    (out / 'request.json').write_text(json.dumps(request))
    execute('export', command('External_RenderImages.py', '--request', out / 'request.json',
                             '--result', out / 'result.json'), limit=3)
    import re
    pool = re.search(r'Worker PIDs: (.*)', (out / 'export.log').read_text())
    assert pool and len(pool[1].split(',')) == 2
    result = json.loads((out / 'result.json').read_text())
    assert result['success'] and len(result['projections']['XY']) == 3
    assert not (out / 'images/scalar-working.npy').exists()
    from PIL import Image
    from viewer import fits_data
    expected = fits_data.scale_cube(np.arange(60, dtype='float32').reshape(3, 4, 5), 0., 59., False, 'PNG16')
    for z, image in enumerate(result['projections']['XY']):
        assert np.array_equal(np.asarray(Image.open(image)), np.flipud(expected[z]))
    report['spawn_export_pixels'] = True

    # The standalone exporter wrapper must carry explicit sites to its own
    # contained child, rather than falling back to PYTHONPATH or host packages.
    with (out / 'standalone.log').open('w') as log:
        p = subprocess.run(command('External_RenderImages.py', '--request', out / 'request.json',
            '--result', out / 'standalone-result.json'), stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
    assert p.returncode == 0, (out / 'standalone.log').read_text()
    assert json.loads((out / 'standalone-result.json').read_text())['success']
    report['standalone_wrapper_sites_and_spawn'] = True

    # Exercise the actual Blender cube launch/release path too, without saving or
    # building a scene. Only register its status property, restoring it afterwards.
    bpy.utils.register_class(viewer.ui.FRELLED_VolumeRow)
    bpy.utils.register_class(viewer.ui.FRELLED_Settings)
    bpy.types.Scene.frelled = bpy.props.PointerProperty(type=viewer.ui.FRELLED_Settings)
    job = dict(scene=bpy.context.scene)
    try:
        jobs.launch(job, dict(request, lower=0., upper=100.), 'levels')
        job['process'].wait(timeout=60)
        assert job['process'].returncode == 0
        assert json.loads(job['result'].read_text())['success']
    finally:
        jobs.release_worker(job, stop=True)
        del bpy.types.Scene.frelled
        bpy.utils.unregister_class(viewer.ui.FRELLED_Settings)
        bpy.utils.unregister_class(viewer.ui.FRELLED_VolumeRow)
    report['blender_launch_release'] = True

    particle = out / 'particle'
    particle.mkdir()
    table = particle / 'table.txt'
    table.write_text('X Y Z\n1 2 3\n4 5 6\n')
    (particle / 'request.json').write_text(json.dumps(dict(
        arguments=[str(table), False, 1, 1, 1, 0, None], frame=1)))
    execute('particle', command('particle_worker.py', particle))
    assert 'error' not in json.loads((particle / 'result.json').read_text())
    assert np.array_equal(np.load(particle / 'rows.npy'), [[1, 2, 3], [4, 5, 6]])
    report['particle_read'] = True

    # Process-cap enforcement with the new bootstrap argv.
    cap = out / 'cap.py'
    cap.write_text('''import subprocess,sys
from worker_bootstrap import wait_for_start
assert wait_for_start()
try:
    p=subprocess.Popen([sys.executable,'-I','-B','-c','pass'])
except OSError:
    pass
else:
    p.wait()
    raise AssertionError('Process cap not enforced')
''')
    execute('cap', command(cap))
    report['process_cap'] = True
    from unittest.mock import patch
    with patch.object(bpy.utils, 'user_resource', return_value=str(out / 'absent-extensions')):
        assert locations.dependency_sites() == ()
        execute('no-managed-site', command(cap))
    with patch.object(sys, 'prefix', str(out / 'absent-python')):
        try:
            locations.python_executable()
        except FileNotFoundError:
            pass
        else:
            raise AssertionError('Missing bundled interpreter accepted')
    report['no_managed_site_and_missing_interpreter'] = True
    assert '-u' in locations.worker_command('spectrum_job.py', '--help', unbuffered=True)
    execute('spectrum-parser', command('spectrum_job.py', '--help'))
    report['spectrum_entry_parser'] = True

    # Gate .pth execution as well as the target script, and fail closed on EOF.
    gated = out / 'gated.py'
    marker = out / 'should-not-run'
    gated.write_text('from pathlib import Path\nPath(' + repr(str(marker)) + ').touch()\n')
    site_dir = out / 'gated-site'
    site_dir.mkdir()
    (site_dir / 'gate.pth').write_text('import pathlib; pathlib.Path(' + repr(str(marker)) + ').touch()\n')
    argv = command(gated)
    index = argv.index('--')
    argv[index:index] = ['--site', str(site_dir)]
    with (out / 'gate.log').open('w') as log:
        p = subprocess.Popen(argv + ['--contained'], stdin=subprocess.PIPE, stdout=log, stderr=log,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            time.sleep(.3)
            assert p.poll() is None and not marker.exists()
            p.stdin.close()
            assert p.wait(timeout=10) != 0 and not marker.exists()
        finally:
            if p.poll() is None:
                p.kill(); p.wait(timeout=3)
    report['handshake_gates_pth_and_target'] = True

    # Cancellation stops a coordinator and its child. Closing the owner handle
    # also exercises kill-on-job-close, independently of explicit stop().
    sleeper = out / 'sleeper.py'
    pidfile = out / 'sleeper-pids.json'
    sleeper.write_text('''import json,os,subprocess,sys,time
from pathlib import Path
from worker_bootstrap import wait_for_start
assert wait_for_start()
p=subprocess.Popen([sys.executable,'-I','-B','-c','import time; time.sleep(60)'],creationflags=subprocess.CREATE_NO_WINDOW)
path=Path(sys.argv[1])
path.with_suffix('.tmp').write_text(json.dumps([os.getpid(),p.pid]))
path.with_suffix('.tmp').replace(path)
time.sleep(60)
''')
    import ctypes as C
    from ctypes import wintypes as W
    api = C.WinDLL('kernel32', use_last_error=True)
    api.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]; api.OpenProcess.restype = W.HANDLE
    api.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]; api.WaitForSingleObject.restype = W.DWORD
    api.CloseHandle.argtypes = [W.HANDLE]
    for method in ('stop', 'close'):
        pidfile.unlink(missing_ok=True)
        with (out / ('cancel-' + method + '.log')).open('w') as log:
            tree = ProcessTree(2)
            handles = []
            try:
                p = tree.start(command(sleeper, pidfile), log)
                deadline = time.monotonic() + 15
                while not pidfile.exists():
                    assert p.poll() is None and time.monotonic() < deadline
                    time.sleep(.02)
                for pid in json.loads(pidfile.read_text()):
                    handle = api.OpenProcess(0x100000, False, pid)
                    assert handle
                    handles.append(handle)
                getattr(tree, method)()
                assert all(api.WaitForSingleObject(h, 3000) == 0 for h in handles)
                p.wait(timeout=3)
            finally:
                tree.close()
                for h in handles:
                    api.CloseHandle(h)
    report['cancel_and_owner_handle_close'] = True

    # Abrupt owner death must work without Python shutdown/finally callbacks.
    owner = out / 'owner.py'
    owner.write_text('''import sys,time
sys.path.insert(0,''' + repr(str(VIEWER)) + ''')
from process_tree import ProcessTree
tree=ProcessTree(2)
tree.start(''' + repr(command(sleeper, pidfile)) + ''',None)
time.sleep(60)
''')
    pidfile.unlink(missing_ok=True)
    handles = []
    with (out / 'owner-death.log').open('w') as log:
        owner_process = subprocess.Popen([str(locations.python_executable()), '-I', '-B', str(owner)],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic() + 15
            while not pidfile.exists():
                assert owner_process.poll() is None and time.monotonic() < deadline
                time.sleep(.02)
            for pid in json.loads(pidfile.read_text()):
                handle = api.OpenProcess(0x100000, False, pid)
                assert handle
                handles.append(handle)
            owner_process.kill(); owner_process.wait(timeout=3)
            assert all(api.WaitForSingleObject(h, 3000) == 0 for h in handles)
        finally:
            if owner_process.poll() is None:
                owner_process.kill(); owner_process.wait(timeout=3)
            for h in handles:
                api.CloseHandle(h)
    report['owner_death_kills_descendants'] = True
    assert sys.path == before_path
    assert all(sys.modules.get(name) is module for name, module in before_modules.items())
    report['blender_import_state_preserved'] = True
    (out / 'checks.json').write_text(json.dumps(report, indent=2) + '\n')
    print('STAGE3A_CHECKS_PASSED', json.dumps(report))


def controller():
    packaging = load('stage2_packaging', REPO / 'tools/stage2_packaging.py')
    before = packaging.protected_snapshot()
    # Unique job, shared proven dependencies read in place. No install/remove.
    env = packaging.environment('stage3a')
    env['BLENDER_USER_EXTENSIONS'] = packaging.environment('extended')['BLENDER_USER_EXTENSIONS']
    work_paths = load('work_paths', VIEWER / 'work_paths.py')
    os.environ['FRELLED_WORK_DIR'] = str(packaging.ROOT / 'Work')
    out = work_paths.job('stage3a-runtime')
    for key, folder in (('BLENDER_USER_CONFIG', 'config'), ('MPLCONFIGDIR', 'matplotlib'),
                        ('TEMP', 'temp'), ('TMP', 'temp'), ('TMPDIR', 'temp')):
        (out / folder).mkdir(exist_ok=True)
        env[key] = str(out / folder)
    env['FRELLED_STAGE3A_OUT'] = str(out)
    env['PYTHONPATH'] = str(out / 'stage3a-poison')
    # Syntax-only check: writes no bytecode into the authoritative source.
    for path in VIEWER.glob('*.py'):
        ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
    with (out / 'blender.log').open('w', encoding='utf-8') as log:
        p = subprocess.run([str(packaging.BLENDER), '--background', '--factory-startup',
            '--disable-autoexec', '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
            '--', '--inside-blender'], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=240)
    print('Stage 3A results:', out)
    if p.returncode:
        print((out / 'blender.log').read_text(encoding='utf-8')[-6000:])
        raise SystemExit(p.returncode)
    after = packaging.protected_snapshot()
    assert before == after, 'Protected runtime/setup files changed during checks'
    (out / 'preservation.json').write_text(json.dumps(dict(
        protected_files=len(before), unchanged=True, before=before, after=after), indent=2))
    print((out / 'checks.json').read_text())


if __name__ == '__main__':
    if '--inside-blender' in sys.argv:
        inside_blender()
    else:
        controller()
