"""Independent export/import selection with transactional Blender construction."""
import json
import math
from pathlib import Path
import uuid
import atexit
import bpy
from . import geometry, naming, cache, sampling, progress
from .process_tree import ProcessTree
from .worker_config import default_workers, process_limit

ROOT = Path(__file__).resolve().parents[1]
CACHE_ROOT = ROOT / 'work/viewer-cache'
active = None


def shutdown_worker():
    if active:
        release_worker(active, stop=True)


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
    if job.get('log'):
        job['log'].close()
        job['log'] = None


def selected(props, kind):
    return [p for p in sampling.AXIS if getattr(props, kind + '_' + p.lower())]


def launch(job, request, phase):
    directory = CACHE_ROOT / naming.cache_name(request['source'], phase, uuid.uuid4().hex)
    directory.mkdir(parents=True)
    request = dict(request, operation=phase, directory=str(directory))
    req, result = directory / 'request.json', directory / 'result.json'
    req.write_text(json.dumps(request, indent=2) + '\n', encoding='utf-8')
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
    job.update(directory=directory, result=result, worker_request=request, phase=phase,
               process=process, tree=tree, log=log, log_offset=0, log_pending=b'')
    progress.status(job['scene'], {'levels': 'Reading FITS data...', 'export': 'Exporting selected FITS slices...'}[phase])


def start_job(scene, operation):
    global active
    from . import modes
    if active or modes.active_build or bpy.app.is_job_running('RENDER'):
        raise ValueError('A FITS operation is already running.')
    source = Path(bpy.path.abspath(scene.frelled.filepath)).resolve()
    if not source.is_file():
        raise ValueError('Choose an existing FITS file first.')
    props = scene.frelled
    settings = dict(low=props.data_min, high=props.data_max, log=props.log_scale)
    if operation != 'levels' and (not all(math.isfinite(settings[k]) for k in ('low', 'high')) or settings['low'] >= settings['high']):
        raise ValueError('Data minimum must be finite and smaller than maximum.')
    exports, imports = selected(props, 'export'), selected(props, 'import')
    if operation != 'levels' and not exports and not imports:
        raise ValueError('Select at least one export or import projection.')
    request = dict(version=2, operation='export', source=str(source),
                   lower=props.lower_cut, upper=props.upper_cut, settings=settings,
                   sparse_factor=props.sparse_factor, workers=default_workers(),
                   source_identity=cache.identity(source), exporter=cache.exporter_id())
    job = dict(scene=scene, token=uuid.uuid4().hex, operation=operation, request=request,
               exports=exports, imports=imports, mode=modes.current(scene),
               builder=None, process=None, tree=None, log=None, coverage=None)
    active = job
    progress.console('Source: ' + str(source))
    try:
        if operation == 'levels':
            launch(job, request, 'levels')
            return
        wanted = [p for p in sampling.AXIS if p in exports or p in imports]
        coverage = cache.resolve(CACHE_ROOT, request, wanted)
        job['coverage'] = coverage
        if coverage:
            request['settings'] = dict(coverage['settings'])
        missing = [p for p in exports if not coverage or p not in coverage['projections']]
        if missing:
            launch(job, dict(request, projections=missing), 'export')
        else:
            advance(job)
    except Exception:
        cancel_job()
        raise


def summary(job, loaded):
    coverage = job['coverage']
    if job['exports'] and coverage:
        progress.console('Exported/reused projections: ' + ', '.join(job['exports']))
        for directory in coverage.get('cache_directories', []):
            progress.console('Images: ' + directory)
    skipped = [p for p in job['imports'] if p not in loaded]
    if skipped:
        progress.console('Skipped unavailable projections: ' + ', '.join(skipped))
    if loaded:
        return 'Loaded ' + ', '.join(loaded)
    return 'No requested images available' if job['imports'] else 'Export complete'


def relay_worker(job, final=False):
    """Non-blocking tail of the owned worker's regular log file."""
    if not job.get('process'):
        return
    with (job['directory'] / 'worker.log').open('rb') as stream:
        stream.seek(job.get('log_offset', 0))
        chunk = stream.read() if final else stream.read(65536)
        job['log_offset'] = stream.tell()
    lines = (job.get('log_pending', b'') + chunk).split(b'\n')
    job['log_pending'] = b'' if final else lines.pop()
    for line in lines:
        message = line.decode('utf-8', errors='replace').rstrip()
        if message:
            progress.console(message)
            if message.startswith('Exporting slices:'):
                job['scene'].frelled.status = message


def advance(job):
    global active
    from . import modes
    if cache.identity(job['request']['source']) != job['request']['source_identity']:
        raise ValueError('FITS file changed during the operation. Please load it again.')
    coverage = job['coverage']
    manifest = sampling.subset(coverage, job['imports']) if coverage else None
    if not manifest or not manifest['projections']:
        progress.status(job['scene'], summary(job, []))
        active = None
        return
    # Check conversion feasibility before creating staged data or committing it.
    p = job['scene'].frelled
    if p.log_scale or (p.independent_colours and p.colour_log) or manifest['settings']['log']:
        from .transfer import log_span
        log_span(manifest['settings'])
    modes.pause(job['scene'])
    if job['scene'].get('frelled_dataset'):
        modes.stash(job['scene'])
    job['manifest'] = manifest
    job['builder'] = geometry.build_cube(job['scene'], manifest, job['token'], mode=job['mode'])
    progress.status(job['scene'], 'Importing selected projections...')


def cancel_job():
    global active
    job, active = active, None
    if not job:
        return
    release_worker(job, stop=True)
    if job['builder']:
        job['builder'].close()
    geometry.dispose_dataset(job['token'])
    try:
        progress.status(job['scene'], 'Cancelled', 'Previous data retained.')
    except ReferenceError:
        pass
    # Keep successful caches and failed-job evidence; never prune here.


def commit(job):
    """Rollback metadata/appearance too if final activation fails."""
    from . import modes
    scene = job['scene']
    state = {k: scene[k] for k in scene.keys() if k.startswith('frelled_')}
    appearance = modes.snapshot(scene)
    timeline = {k: getattr(scene, k) for k in modes.TIMELINE_FIELDS}
    lock = scene.render.use_lock_interface
    old = scene.get('frelled_dataset')
    try:
        scene['frelled_dataset'] = job['token']
        scene['frelled_manifest'] = json.dumps(job['manifest'])
        modes.loaded(scene)
    except Exception:
        for key in list(scene.keys()):
            if key.startswith('frelled_') and key not in state:
                del scene[key]
        for key, value in state.items():
            scene[key] = value
        modes.restore(scene, appearance)
        for key in ('live_low', 'live_high', 'colour_low', 'colour_high'):
            if key not in appearance and key in scene.frelled:
                del scene.frelled[key]
            elif old:
                settings = json.loads(state['frelled_manifest'])['settings']
                scene.frelled.id_properties_ui(key).update(min=settings['low'], max=settings['high'],
                                                         soft_min=settings['low'], soft_max=settings['high'])
        for key, value in timeline.items():
            setattr(scene, key, value)
        scene.render.use_lock_interface = lock
        raise
    geometry.dispose_dataset(old)
    from .runtime import frame_cube
    frame_cube(scene, job['manifest']['shape'], first_import=not bool(old))
    from . import gpu_preparation
    gpu_preparation.views(scene)


def poll_job():
    global active
    from . import modes
    if bpy.app.is_job_running('RENDER') or not active:
        return
    job = active
    scene = job['scene']
    try:
        if job['builder'] is not None:
            try:
                progress.status(scene, next(job['builder']))
                return
            except StopIteration:
                manifest = job['manifest']
                commit(job)
                progress.status(scene, summary(job, manifest['projections']))
                active = None
                return
        relay_worker(job)
        code = job['process'].poll()
        if code is None:
            return
        release_worker(job, stop=True)
        relay_worker(job, final=True)
        result = json.loads(job['result'].read_text(encoding='utf-8'))
        if code != 0 or not result.get('success'):
            raise ValueError(result.get('error', 'External exporter failed.'))
        if result.get('version') not in (1, 2) or result.get('source') != job['request']['source']:
            raise ValueError('External result does not match this request.')
        if job['phase'] == 'levels':
            scene.frelled.data_min, scene.frelled.data_max = result['levels']
            progress.status(scene, 'Data levels ready')
            active = None
            return
        if job['phase'] == 'export':
            cache.validate(job['directory'], result, job['worker_request'])
            result = sampling.normalize(result)
            coverage = job['coverage']
            if coverage:
                if any(coverage.get(k) != result.get(k) for k in ('shape', 'hdu', 'settings', 'encoding')):
                    raise ValueError('Cached and exported projections are incompatible.')
                coverage['projections'].update(result['projections'])
                coverage['indices'].update(result['indices'])
                coverage['cache_directories'].append(str(job['directory']))
            else:
                result['cache_directories'] = [str(job['directory'])]
                job['coverage'] = result
        job['process'] = None
        advance(job)
    except Exception as exc:
        cancel_job()
        progress.status(scene, 'Operation failed', str(exc))
