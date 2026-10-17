"""An owned external process tree, with transactional Blender construction."""
import json
from pathlib import Path
import uuid
import atexit
import bpy
from . import geometry, naming, cache
from .process_tree import ProcessTree
from .worker_config import default_workers, process_limit

ROOT = Path(__file__).resolve().parents[1]
active = None


def shutdown_worker():
    # At interpreter shutdown Blender datablocks may already be unavailable.
    if active:
        release_worker(active, stop=True)
        if active['log']:
            active['log'].close()


atexit.register(shutdown_worker)


def release_worker(job, *, stop=False):
    tree = job.get('tree')
    if tree:
        try:
            if stop:
                tree.stop()
        finally:
            tree.close()
            job['tree'] = None
        (job['directory'] / 'scalar-working.npy').unlink(missing_ok=True)


def start_job(scene, operation):
    global active
    from . import modes
    if active or modes.active_build or bpy.app.is_job_running('RENDER'):
        raise ValueError('A FITS operation is already running.')
    if scene.get('frelled_dataset'):
        modes.stash(scene)
    mode = modes.current(scene)
    source = Path(bpy.path.abspath(scene.frelled.filepath)).resolve()
    if not source.is_file():
        raise ValueError('Choose an existing FITS file first.')
    token = uuid.uuid4().hex
    directory = ROOT / 'work/viewer-cache' / naming.cache_name(source, operation, token)
    props = scene.frelled
    request = dict(version=1, operation=operation, source=str(source), directory=str(directory),
                   lower=props.lower_cut, upper=props.upper_cut,
                   settings=dict(low=props.data_min, high=props.data_max, log=props.log_scale), workers=default_workers())
    request.update(source_identity=cache.identity(source), exporter=cache.exporter_id())
    if operation == 'export':
        match = cache.find(ROOT / 'work/viewer-cache', request)
        if match:
            directory, manifest = match
            active = dict(scene=scene, token=token, directory=directory, result=directory/'result.json',
                          process=None, log=None, operation=operation, request=request,
                          manifest=manifest, builder=geometry.build_cube(scene, manifest, token, mode=mode))
            props.status = 'Matching cached images found; importing…'
            return
    directory.mkdir(parents=True)
    req, result = directory / 'request.json', directory / 'result.json'
    req.write_text(json.dumps(request, indent=2) + '\n', encoding='utf-8')
    # Use the running Blender installation, independent of the viewer location.
    python = Path(bpy.app.binary_path).parent / f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
    log = (directory / 'worker.log').open('w', encoding='utf-8')
    tree = None
    try:
        tree = ProcessTree(process_limit(request))
        process = tree.start([str(python), str(ROOT / 'viewer/External_RenderImages.py'),
                              '--request', str(req), '--result', str(result)], log)
    except Exception:
        if tree:
            tree.close()
        log.close()
        raise
    active = dict(scene=scene, token=token, directory=directory, result=result, process=process,
                  log=log, tree=tree, operation=operation, request=request, builder=None)
    props.status = 'Reading FITS data…' if operation == 'levels' else 'Exporting FITS slices…'


def cancel_job():
    global active
    job, active = active, None
    if not job:
        return
    release_worker(job, stop=True)
    if job['log']:
        job['log'].close()
    if job['builder']:
        job['builder'].close()
    geometry.dispose_dataset(job['token'])
    try:
        job['scene'].frelled.status = 'Cancelled; previous data retained.'
    except ReferenceError:
        pass
    # Retain logs and partial files for diagnosis; never remove a successful cache.


def poll_job():
    global active
    from . import modes
    if bpy.app.is_job_running('RENDER'):
        return
    job = active
    if not job:
        return
    scene = job['scene']
    try:
        if job['builder'] is not None:
            try:
                scene.frelled.status = next(job['builder'])
                return
            except StopIteration:
                manifest = job['manifest']
                old = scene.get('frelled_dataset')
                scene['frelled_dataset'] = job['token']
                scene['frelled_manifest'] = json.dumps(manifest)
                modes.loaded(scene)
                geometry.dispose_dataset(old)
                from .runtime import frame_cube
                frame_cube(scene, manifest['shape'])
                scene.frelled.status = 'Loaded ' + Path(manifest['source']).name + (' (cached images)' if job['process'] is None else '')
                active = None
                return
        code = job['process'].poll()
        if code is None:
            return
        release_worker(job, stop=True)
        job['log'].close()
        result = json.loads(job['result'].read_text(encoding='utf-8'))
        if code != 0 or not result.get('success'):
            raise ValueError(result.get('error', 'External exporter failed.'))
        if result.get('version') != 1 or result.get('source') != job['request']['source']:
            raise ValueError('External result does not match this request.')
        if job['operation'] == 'levels':
            scene.frelled.data_min, scene.frelled.data_max = result['levels']
            scene.frelled.status = 'Data levels set, then press "Load data"'
            active = None
        else:
            if cache.identity(job['request']['source']) != job['request']['source_identity']:
                raise ValueError('FITS file changed during export. Please load it again.')
            cache.validate(job['directory'], result, job['request'])
            job['manifest'] = result
            job['builder'] = geometry.build_cube(scene, result, job['token'], mode=modes.current(scene))
    except Exception as exc:
        cancel_job()
        scene.frelled.status = 'Error: ' + str(exc)
        print('FRELLED:', exc, flush=True)
