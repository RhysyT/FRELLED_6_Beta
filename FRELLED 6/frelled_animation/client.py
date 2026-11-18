"""Owned Blender launch, progress and cancellation, using only the standard library."""
import atexit
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from . import recipe

INSTALLATION = Path(__file__).resolve().parents[1]
_jobs = set()


def process_token(pid):
    """Creation identity protects abandoned-job cleanup against PID reuse."""
    if sys.platform.startswith('linux'):
        return helper('posix_process_tree').process_token(pid)
    if os.name != 'nt':
        return 'unknown'  # Preserve evidence on an unverified platform.
    import ctypes as C
    from ctypes import wintypes as W
    api = C.WinDLL('kernel32',use_last_error=True)
    api.OpenProcess.argtypes = [W.DWORD,W.BOOL,W.DWORD]; api.OpenProcess.restype = W.HANDLE
    api.GetProcessTimes.argtypes = [W.HANDLE]+[C.POINTER(W.FILETIME)]*4
    api.WaitForSingleObject.argtypes = [W.HANDLE,W.DWORD]
    api.WaitForSingleObject.restype = W.DWORD
    api.CloseHandle.argtypes = [W.HANDLE]
    handle = api.OpenProcess(0x1000 | 0x100000,False,int(pid))
    if not handle: return 'unknown' if C.get_last_error()==5 else None
    try:
        state = api.WaitForSingleObject(handle,0)
        if state == 0: return None
        if state != 0x102: return 'unknown'
        values = [W.FILETIME() for _ in range(4)]
        if not api.GetProcessTimes(handle,*(C.byref(v) for v in values)): return 'unknown'
        return str((values[0].dwHighDateTime<<32)|values[0].dwLowDateTime)
    finally: api.CloseHandle(handle)


def helper(name):
    spec = importlib.util.spec_from_file_location('frelled_'+name, INSTALLATION/'viewer'/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def blender_binary():
    value = os.environ.get('FRELLED_BLENDER')
    relative = ('blender-5.2.1-windows-x64/blender.exe' if os.name == 'nt' else
                'blender-5.2.1-linux-x64/blender')
    candidates = [Path(value).expanduser()] if value else [
        INSTALLATION.parent.parent/relative, INSTALLATION.parent/relative]
    if not value and shutil.which('blender'): candidates.append(Path(shutil.which('blender')))
    for candidate in candidates:
        if candidate.is_file(): return candidate.resolve()
    raise ValueError('Blender was not found. Set FRELLED_BLENDER to its executable path.')


def bootstrap_config(binary, config, env, log, extension_module=None):
    """Suppress first-run dialogs in this worker's isolated preferences only."""
    expression = ('import bpy,os; from pathlib import Path; '
        'assert Path(bpy.utils.user_resource("CONFIG")).resolve()==Path(os.environ["BLENDER_USER_CONFIG"]).resolve(); '
        'bpy.context.preferences.use_preferences_save=False; bpy.context.preferences.view.show_splash=False; ')
    if extension_module:
        repository = extension_module.split('.')[1]
        expression += ('repo=bpy.context.preferences.extensions.repos.new(name="FRELLED animation",module='
            +repr(repository)+',custom_directory='+repr(str(INSTALLATION.parent))+'); '
            'repo.use_custom_directory=True; repo.use_remote_url=False; ')
    expression += 'assert bpy.ops.wm.save_userpref()=={"FINISHED"}'
    result = subprocess.run([str(binary),'--background','--factory-startup','--disable-autoexec',
        '--python-exit-code','1','--python-expr',expression],stdout=log,stderr=subprocess.STDOUT,
        env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=30)
    if result.returncode or not (config/'userpref.blend').is_file():
        raise RuntimeError('Could not initialize isolated animation preferences.')


def remove_transient(directory):
    root = Path(directory).resolve()
    publication = root/'publication.json'
    if publication.is_file():
        record = json.loads(publication.read_text(encoding='utf-8'))
        path = Path(record['path']).resolve()
        if path.parent != Path(record['destination']).resolve().parent or not path.name.startswith('.frelled-'+root.name+'-'):
            raise ValueError('Refusing to clean an unowned output staging file.')
        path.unlink(missing_ok=True)
        publication.unlink()
    # The job owns only these named children. Never follow a path read from a recipe.
    for name in ('transient', 'config'):
        path = root/name
        if path.exists():
            if path.is_symlink() or path.resolve().parent != root:
                raise ValueError('Refusing to clean a redirected animation job directory.')
            shutil.rmtree(path)


def cleanup_abandoned_jobs():
    parent = helper('work_paths').directory('Jobs')/'display-animation'
    if not parent.is_dir(): return
    for directory in parent.iterdir():
        if directory.is_symlink() or not directory.is_dir() or directory.resolve().parent != parent.resolve(): continue
        try:
            owner = json.loads((directory/'owner.json').read_text(encoding='utf-8'))
            if Path(owner['job']).resolve()!=directory.resolve(): continue
            token = process_token(owner['pid'])
            if token=='unknown' or token is not None and (not owner.get('process_token') or token==owner['process_token']): continue
            remove_transient(directory)
            if not (directory/'result.json').exists():
                recipe.write_json(directory/'result.json',dict(status='Abandoned',success=False,
                    error='The rendering process exited before reporting a result.',exit_code=1))
        except (OSError,ValueError,KeyError):
            continue  # Retain malformed or inaccessible evidence for inspection.


class Job:
    """Keep this handle alive until completion. Closing the launcher stops its children."""
    def __init__(self, request):
        cleanup_abandoned_jobs()
        self.directory = helper('work_paths').job('display-animation')
        self.result_path = self.directory/'result.json'
        self.progress_path = self.directory/'progress.json'
        self.done, self.result = False, None
        self.tree = self.log = None
        self.started = time.monotonic()
        config = self.directory/'config'
        config.mkdir()
        (self.directory/'transient').mkdir()
        parent = __package__.rpartition('.')[0]
        extension_module = parent if parent.startswith('bl_ext.') else None
        request = dict(request, job=str(self.directory), extension_module=extension_module)
        recipe.write_json(self.directory/'request.json', request)
        env = dict(os.environ, BLENDER_USER_CONFIG=str(config), PYTHONDONTWRITEBYTECODE='1',
                   TEMP=str(self.directory/'transient'),TMP=str(self.directory/'transient'),
                   TMPDIR=str(self.directory/'transient'))
        self.log = (self.directory/'worker.log').open('w', encoding='utf-8')
        try:
            binary = blender_binary()
            bootstrap_config(binary,config,env,self.log,extension_module)
            self.tree = helper('process_tree').ProcessTree(max(16, (os.cpu_count() or 4)+8))
            # Installed workers need the repository registered in their freshly
            # prepared private preferences. Factory startup would discard it.
            startup = [] if extension_module else ['--factory-startup']
            self.process = self.tree.start([str(binary), *startup, '--enable-autoexec',
                '--python-exit-code', '1', '--python', str(INSTALLATION/'viewer/display_animation_worker.py'),
                '--', str(self.directory/'request.json')], self.log, hide_window=True, env=env)
            recipe.write_json(self.directory/'owner.json', dict(pid=self.process.pid, parent=os.getpid(),
                              created=time.time(), job=str(self.directory),process_token=process_token(self.process.pid)))
            _jobs.add(self)
        except BaseException:
            if self.tree: self.tree.close()
            self.log.close()
            remove_transient(self.directory)
            raise

    @property
    def progress(self):
        try: return json.loads(self.progress_path.read_text(encoding='utf-8'))
        except (OSError, ValueError): return dict(status='Starting Blender', frames=0)

    def poll(self):
        if self.done: return self.result
        code = self.process.poll()
        if code is None: return None
        try:
            self.tree.stop()
            try: result = json.loads(self.result_path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                result = dict(status='Failed', success=False, error='Blender exited without a result.', **{
                    k:v for k,v in self.progress.items() if k in ('frames', 'last_frame')})
            if code and result.get('success'):
                result.update(status='Failed', success=False, error=f'Blender exited with code {code}.')
            result['exit_code'] = code if code else 0 if result.get('success') else 1
            result['elapsed'] = time.monotonic()-self.started
            self._finish(result)
            return result
        finally:
            self.tree.close()

    def _finish(self, result):
        self.log.close()
        try: remove_transient(self.directory)
        except (OSError,ValueError) as exc:
            result.update(success=False,status='Failed',exit_code=1,error='Animation stopped, but temporary cleanup failed: '+str(exc))
        self.result, self.done = result, True
        recipe.write_json(self.result_path, result)
        _jobs.discard(self)

    def wait(self, timeout=None):
        deadline = None if timeout is None else time.monotonic()+timeout
        while self.poll() is None:
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError('Animation is still running. The job handle can be cancelled or waited on again.')
            time.sleep(.05)
        return self.result

    def cancel(self):
        if self.done: return self.result
        self.tree.stop()
        self.tree.close()
        result = dict(self.progress, status='Cancelled', success=False, exit_code=2,
                      elapsed=time.monotonic()-self.started)
        self._finish(result)
        return result


def prepare(config, destination):
    """Build a reusable package from a viewer or FITS configuration. Returns its JSON path."""
    destination = Path(destination).expanduser().resolve()
    # A package belongs below the configured project. New FITS-only runs use destination's parent as project.
    request = dict(operation='prepare', config=config, destination=str(destination))
    job = Job(request)
    result = job.wait()
    if not result.get('success'):
        raise RuntimeError(result.get('error', 'Animation preparation failed.')+f' Log: {job.directory / "worker.log"}')
    return Path(result['package'])


def run(package, overwrite=False, *, output=None, interval=None):
    """Start an image sequence. interval narrows recording without changing interpolation endpoints."""
    record, path, _ = recipe.read(package)
    paths = recipe.frame_paths(record, output, interval)
    if not overwrite:
        existing = next((p for p in paths if p.exists()), None)
        if existing: raise FileExistsError('Animation output already exists: '+str(existing))
    return Job(dict(operation='run', package=str(path), overwrite=bool(overwrite),
                    output=output, interval=list(interval) if interval else None))


def cancel(job):
    return job.cancel()


def validate(package):
    """Check the complete package and every FITS header, without exporting or rendering."""
    job = Job(dict(operation='validate', package=str(Path(package).resolve())))
    return job.wait()


def stop_jobs():
    for job in list(_jobs):
        try: job.cancel()
        except Exception: pass


atexit.register(stop_jobs)
