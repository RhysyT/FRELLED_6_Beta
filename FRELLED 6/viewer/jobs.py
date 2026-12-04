"""Independent export/import selection with transactional Blender construction."""
from . import runtime_locations
import json
import math
from pathlib import Path
import uuid
import atexit
import bpy
from . import geometry, naming, cache, sampling, progress, asset_store, project_assets, work_paths
from .process_tree import ProcessTree
from .worker_config import default_workers, process_limit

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
    transient = job.get('export_policy') == 'temporary'
    scratch = Path(job['transient_root']) / ('control-'+uuid.uuid4().hex) if transient else work_paths.job('cube-'+phase)
    scratch.mkdir(parents=True, exist_ok=True)
    directory = (Path(job['transient_root']) / ('images-'+uuid.uuid4().hex) if transient else
                 scratch / naming.cache_name(request['source'], phase, uuid.uuid4().hex)) if phase == 'export' else scratch
    directory.mkdir(parents=True, exist_ok=True)
    request = dict(request, operation=phase, directory=str(directory))
    req, result = scratch / 'request.json', scratch / 'result.json'
    req.write_text(json.dumps(request, indent=2) + '\n', encoding='utf-8')
    log = (scratch / 'worker.log').open('w', encoding='utf-8')
    tree = None
    try:
        tree = ProcessTree(process_limit(request))
        process = tree.start(runtime_locations.worker_command('External_RenderImages.py',
                              '--request', req, '--result', result), log)
    except Exception:
        if tree:
            tree.close()
        log.close()
        raise
    job.update(directory=directory, scratch=scratch, result=result, worker_request=request, phase=phase,
               process=process, tree=tree, log=log, log_offset=0, log_pending=b'')
    progress.status(job['scene'], {'levels': 'Reading FITS data...', 'export': 'Exporting selected FITS slices...'}[phase])


def export_transient(scene, request, projections, directory):
    """Export for one animation frame, without publishing assets or changing the viewer."""
    job = dict(scene=scene, request=request, export_policy='temporary', transient_root=str(directory),
               process=None, tree=None, log=None)
    launch(job, dict(request, projections=projections), 'export')
    return job


def transient_result(job):
    if job['process'].poll() is None:
        return None
    code = job['process'].returncode
    release_worker(job, stop=True)
    result = json.loads(job['result'].read_text(encoding='utf-8'))
    if code or not result.get('success'):
        raise ValueError(result.get('error', 'Animation FITS export failed.'))
    cache.validate(job['directory'], result, job['worker_request'])
    return sampling.normalize(result)


def suspend_fits(job):
    """Keep the previous dataset intact but hidden throughout replacement."""
    scene = job['scene']
    job['show_fits_restore'] = scene.frelled.show_fits
    scene.frelled.show_fits = False
    geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative', False)))
    progress.redraw(scene)


def restore_fits(job):
    if 'show_fits_restore' not in job:
        return
    scene = job['scene']
    scene.frelled.show_fits = job.pop('show_fits_restore')
    geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative', False)))
    progress.redraw(scene)


def start_job(scene, operation, *, volume_action='reload', source=None, reuse_location=None):
    global active
    from . import modes, volumes
    workflow = operation if operation in ('auto','preview') else None
    if workflow:operation='export'
    if workflow=='preview':volume_action='preview'
    if active or modes.active_build or bpy.app.is_job_running('RENDER'):
        raise ValueError('A FITS operation is already running.')
    if operation == 'levels':
        from . import particles, particle_runtime
        particle = particles.levels_target(scene)
        if particle:
            column = particles.levels_column(particle)
            levels = particle_runtime.data_levels(particle, column,
                scene.frelled.lower_cut, scene.frelled.upper_cut)
            scene.frelled.data_min, scene.frelled.data_max = levels
            progress.status(scene, 'Data levels ready',
                f'{particle.name}: {particle.columns[column - 1].name}')
            return
    volumes.ensure(scene)
    from . import components
    if volume_action == 'add' and components.enabled(scene) and len(volumes.entries(scene)) >= 2:
        raise ValueError('Multi component allows only one additional FITS file.')
    source = Path(bpy.path.abspath(source or scene.frelled.filepath)).resolve()
    if not source.is_file():
        raise ValueError('Choose an existing FITS file first.')
    props = scene.frelled
    encoding = scene.frelled_encoding
    settings = dict(low=props.data_min, high=props.data_max, log=encoding.encoding == 'LOG')
    if workflow=='auto':settings=dict(low=0.,high=1.,log=False)
    exports, imports = selected(props, 'export'), selected(props, 'import')
    if workflow=='auto':exports,imports=list(sampling.AXIS),list(sampling.AXIS)
    elif workflow=='preview':
        from .fits_metadata import cube_metadata
        from .loading_shortcuts import shortest_projection, preview_projection
        shape = cube_metadata(source)['shape']
        exports = [preview_projection(scene) if modes.current(scene) == '2D' else shortest_projection(shape)]
        imports = list(exports)
    if volume_action=='add' and not imports:
        raise ValueError('Select an import projection before adding a volume.')
    if operation != 'levels' and not exports and not imports:
        from . import analysis, axes, runtime, navigation
        analysis.ensure(scene)
        if not analysis.redraw(scene):
            raise ValueError(scene.frelled_analysis.status)
        if not scene.get('frelled_dataset'):
            runtime.frame_cube(scene, axes.model(scene)['shape'])
        runtime.material_view(scene)
        navigation.centre_loaded(scene, axes.model(scene)['shape'])
        progress.status(scene, 'Axes loaded')
        progress.console('Exporting slices: 0/0 (axes only)')
        return
    if operation != 'levels' and (not all(math.isfinite(settings[k]) for k in ('low', 'high')) or settings['low'] >= settings['high']):
        raise ValueError('Data minimum must be finite and smaller than maximum.')
    # Reject incompatible additions/replacements before cache lookup or any export worker.
    if workflow!='auto' and operation != 'levels' and imports and (volume_action == 'add' or volumes.multiple(scene)):
        from .fits_metadata import cube_metadata
        expected = modes.manifest(scene)['shape']
        actual = cube_metadata(source)['shape']
        if actual != expected:
            dimensions = lambda shape: ' x '.join(str(n) for n in reversed(shape))
            raise ValueError('Volume dimensions ' + dimensions(actual) + ' do not match the loaded grid ' +
                             dimensions(expected) + ' (X x Y x channels). No images were exported.')
    request = dict(version=2, operation='export', source=str(source),
                   lower=props.lower_cut, upper=props.upper_cut, settings=settings,
                   sparse_factor=0 if workflow=='auto' else props.sparse_factor, workers=default_workers(),
                   source_identity=cache.identity(source), exporter=cache.exporter_id(),
                   storage=encoding.storage, explicit_encoding=True)
    job = dict(scene=scene, token=uuid.uuid4().hex, operation=operation, request=request,
               exports=exports, imports=imports, mode=modes.current(scene), workflow=workflow,
               separate=encoding.separate, half=encoding.half,
               builder=None, process=None, tree=None, log=None, coverage=None)
    job['volume_action'] = volume_action
    job['reuse_location'] = reuse_location
    if workflow == 'preview' and job['mode'] == '2D':
        axis = imports[0]
        request['indices'] = {axis: [(shape[sampling.AXIS[axis]] - 1) // 2]}
    if workflow=='auto':request['auto_import']=True
    active = job
    progress.console('Source: ' + str(source))
    try:
        if operation != 'levels' and imports and (workflow == 'auto' or
                (not volumes.multiple(scene) and volume_action in ('reload', 'preview'))):
            suspend_fits(job)
        if operation == 'levels' or workflow=='auto':
            launch(job, request, 'levels')
            return
        begin_export(job)
    except Exception:
        cancel_job()
        raise


def begin_export(job):
    request=job['request']
    if cache.identity(request['source'])!=request['source_identity']:
        raise ValueError('FITS file changed during the operation. Please load it again.')
    wanted=[p for p in sampling.AXIS if p in job['exports'] or p in job['imports']]
    coverage=asset_store.resolve(project_assets.cubes(job['scene']),request,wanted)
    job['coverage']=coverage
    if coverage:request['settings']=dict(coverage['settings'])
    if coverage:
        from . import image_repository
        allowed = {project_assets.cubes(job['scene']), image_repository.root()}
        foreign = []
        for directory in coverage.get('cache_directories', []):
            path = Path(directory).resolve()
            if path.parent not in allowed:
                record = json.loads((path/asset_store.BUNDLE).read_text(encoding='utf-8'))
                foreign.append(dict(id=record['id'], directory=str(path)))
        if foreign and (job['scene'].frelled_project.directory or job.get('reuse_location')):
            job['foreign_sets'] = foreign
            job['waiting_location'] = True
            if job.get('reuse_location') or bpy.app.background:
                finish_reuse_location(job, job.get('reuse_location') or 'KEEP')
            else:
                progress.status(job['scene'], 'Choose where to keep the existing images...')
                bpy.ops.frelled.reuse_location('INVOKE_DEFAULT', token=job['token'])
            return
    continue_export(job)


def finish_reuse_location(job, action):
    """Resume the paused load only after an explicit placement decision."""
    if active is not job or not job.get('waiting_location'):
        raise ValueError('This image-location choice is no longer active.')
    if action not in {'CENTRAL', 'PROJECT', 'KEEP'}:
        raise ValueError('Choose a valid image location.')
    if cache.identity(job['request']['source']) != job['request']['source_identity']:
        raise ValueError('The FITS file changed while choosing an image location. Load it again.')
    from . import image_repository, project_folder, shared_images
    destination = (image_repository.root() if action == 'CENTRAL' else
                   project_folder.directory(job['scene'])/'Assets/Cubes' if action == 'PROJECT' else None)
    mappings = {}
    job['waiting_location'] = False
    try:
        for row in job['foreign_sets']:
            path = Path(row['directory'])
            record = json.loads((path/asset_store.BUNDLE).read_text(encoding='utf-8'))
            if record.get('id') != row['id']:
                raise ValueError('The existing image set has changed. Load the data again.')
            if destination:
                target = image_repository.relocate(path, destination)
                mappings[str(path)] = str(target)
                if action == 'PROJECT':
                    image_repository.notice(project_folder.directory(job['scene']))
    finally:
        if mappings:
            shared_images.remap(job['scene'], mappings)
            shared_images.resolve(job['scene'])
    if mappings:
        wanted = [p for p in sampling.AXIS if p in job['exports'] or p in job['imports']]
        job['coverage'] = asset_store.resolve(project_assets.cubes(job['scene']), job['request'], wanted)
        if not job['coverage']:
            raise ValueError('The relocated images could not be resolved. Load the data again.')
    continue_export(job)


def continue_export(job):
    request, coverage = job['request'], job['coverage']
    missing=[p for p in job['exports'] if not coverage or p not in coverage['projections']]
    if missing:launch(job,dict(request,projections=missing),'export')
    else:
        count = sum(len(coverage['projections'][p]) for p in job['exports']) if coverage else 0
        suffix = ' (cached images reused)' if count else ' (no export requested)'
        progress.status(job['scene'], f'Exporting slices: {count}/{count}'+suffix)
        advance(job)


def summary(job, loaded):
    if job.get('operation') == 'assembly':
        if job.get('renderer_notice'):
            return job['renderer_notice']
        return job['mode_status'] if 'mode_status' in job else 'Volumes updated'
    coverage = job['coverage']
    if job['exports'] and coverage:
        progress.console('Exported/reused projections: ' + ', '.join(job['exports']))
        for directory in coverage.get('cache_directories', []):
            progress.console('Images: ' + directory)
    skipped = [p for p in job['imports'] if p not in loaded]
    if skipped:
        progress.console('Skipped unavailable projections: ' + ', '.join(skipped))
    if loaded:
        message = 'Loaded ' + ', '.join(loaded)
        if job.get('mode') == '3D' and not skipped:
            progress.console(message)
            return ''
        return message
    return 'No requested images available' if job['imports'] else 'Export complete'


def relay_worker(job, final=False):
    """Non-blocking tail of the owned worker's regular log file."""
    if not job.get('process'):
        return
    with (job['scratch'] / 'worker.log').open('rb') as stream:
        stream.seek(job.get('log_offset', 0))
        chunk = stream.read() if final else stream.read(65536)
        job['log_offset'] = stream.tell()
    lines = (job.get('log_pending', b'') + chunk).split(b'\n')
    job['log_pending'] = b'' if final else lines.pop()
    for line in lines:
        message = line.decode('utf-8', errors='replace').rstrip()
        if message:
            from . import diagnostics
            if message.startswith(diagnostics.WORKER_WARNING):
                continue  # Session diagnostics records/prints these once.
            # Keep process diagnostics in worker.log, rather than echoing them
            # every time a scientific operator starts its worker.
            if message.startswith(('Coordinator PID:', 'Worker PIDs:')): continue
            if message.startswith('Exporting slices:'):
                progress.status(job['scene'], message)
            else:
                progress.console(message)


def advance(job):
    global active
    from . import modes, volumes
    if job.get('automatic_candidates') and not job.get('automatic_ready'):
        if not job['coverage']:
            raise ValueError('Automatic loading did not prepare the required images.')
        candidate = job['automatic_candidates'][job['candidate_index']]
        job.setdefault('mode_manifests', {})[candidate] = job['coverage']
        job['candidate_index'] += 1
        if job['candidate_index'] < len(job['automatic_candidates']):
            candidate = job['automatic_candidates'][job['candidate_index']]
            job['request']['settings'] = dict(job['automatic']['policies'][candidate])
            job['coverage'] = None
            begin_export(job)
            return
        job['coverage'] = job['mode_manifests'][job['mode']]
        job['request']['settings'] = dict(job['coverage']['settings'])
        if not job['separate']:
            job.pop('mode_manifests')
        job['automatic_ready'] = True
    if cache.identity(job['request']['source']) != job['request']['source_identity']:
        raise ValueError('FITS file changed during the operation. Please load it again.')
    coverage = job['coverage']
    manifest = sampling.subset(coverage, job['imports']) if coverage else None
    if not manifest or not manifest['projections']:
        if job.get('volume_action')=='add':
            raise ValueError('No requested images are available to add this volume.')
        progress.status(job['scene'], summary(job, []))
        restore_fits(job)
        active = None
        if job['exports'] and coverage:
            from . import navigation
            navigation.centre_loaded(job['scene'], coverage['shape'])
        return
    # Check conversion feasibility before creating staged data or committing it.
    p = job['scene'].frelled
    if manifest['settings']['log']:
        from .transfer import log_span
        log_span(manifest['settings'])
    modes.pause(job['scene'])
    if job['scene'].get('frelled_dataset'):
        modes.stash(job['scene'])
    job['manifest'] = manifest
    if manifest['projections']:
        if job.get('workflow')=='auto':
            from .loading_shortcuts import prepare_auto
            prepare_auto(job)
        else:volumes.prepare(job)
        job['builder'] = volumes.build(job['scene'],job['entries'],job['token'],job['mode'],
                                      component=False if job.get('workflow')=='auto' else None)
    else:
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
    from . import volumes
    volumes.clean_sources(job['scene'],[v['source_token'] for v in job.get('entries',[])])
    try:
        restore_fits(job)
        progress.status(job['scene'], 'Cancelled', 'Previous data retained.')
    except ReferenceError:
        pass
    # Keep successful caches and failed-job evidence; never prune here.


def commit(job):
    """Rollback metadata/appearance too if final activation fails."""
    from . import modes, volumes
    if 'entries' in job:
        volumes.commit(job)
        from . import project_management
        project_management.stale()
        return
    scene = job['scene']
    state = {k: scene[k] for k in scene.keys() if k.startswith('frelled_')}
    appearance = modes.snapshot(scene)
    stretch = scene.frelled.spectral_stretch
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
        scene.frelled.spectral_stretch = stretch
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
    volumes.ensure(scene)
    from . import shared_images
    shared_images.capture(scene)
    from . import project_management
    project_management.stale()
    from . import recreation
    recreation.loaded(scene)


def poll_job():
    global active
    from . import modes
    if bpy.app.is_job_running('RENDER') or not active:
        return
    job = active
    scene = job['scene']
    if job.get('waiting_location') or job.get('waiting_precision'):
        return
    try:
        if job['builder'] is not None:
            try:
                progress.status(scene, next(job['builder']))
                return
            except StopIteration:
                manifest = job['manifest']
                commit(job)
                if 'show_fits_restore' in job:
                    restore_fits(job)
                    from . import gpu_preparation
                    gpu_preparation.views(scene)
                if job.get('volume_action') == 'add':
                    scene.frelled.additional_filepath = ''
                progress.status(scene, summary(job, manifest['projections']))
                active = None
                if job.get('operation') != 'assembly' and job.get('volume_action') not in ('add', 'component_reload'):
                    from . import analysis
                    analysis.after_import(scene)
                    from . import navigation
                    navigation.centre_loaded(scene, manifest['shape'])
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
            if job.get('workflow')=='auto':
                levels=result['levels']
                if len(levels)!=4 or not all(math.isfinite(v) for v in levels) or not levels[0]<=levels[2]<=levels[3]<=levels[1] or levels[0]>=levels[1]:
                    raise ValueError('Invalid auto-import percentile result.')
                job['auto_levels']=levels
                job['automatic'] = result['automatic']
                job['automatic_candidates'] = ([job['mode'], '2D' if job['mode']=='3D' else '3D']
                                                if job['separate'] else [job['mode']])
                job['candidate_index'] = 0
                job['request']['settings'] = dict(job['automatic']['policies'][job['mode']])
                job['process']=None
                from .scalar_encoding import precision_warnings
                messages = []
                for mode in job['automatic_candidates']:
                    messages.extend(mode + ': ' + message for message in precision_warnings(
                        job['automatic']['intervals'], job['automatic']['policies'][mode],
                        job['request']['storage'], job['half']))
                if messages:
                    job['precision_warnings'] = messages
                    job['waiting_precision'] = True
                    for message in messages:
                        progress.console('WARNING: ' + message)
                    progress.status(scene, 'Image precision warning. Choose Proceed or Cancel.')
                    if not bpy.app.background:
                        bpy.ops.frelled.precision_warning('INVOKE_DEFAULT', token=job['token'])
                    return
                begin_export(job)
                return
            scene.frelled.data_min, scene.frelled.data_max = result['levels']
            progress.status(scene, 'Data levels ready')
            active = None
            return
        if job['phase'] == 'export':
            cache.validate(job['directory'], result, job['worker_request'])
            asset_store.publish(job['directory'], job['worker_request'], result)
            from . import image_repository
            job['directory'] = image_repository.relocate(job['directory'], project_assets.cubes(scene))
            _, result = asset_store.read_bundle(job['directory'])
            if scene.frelled_project.directory:
                from . import project_folder
                image_repository.notice(project_folder.directory(scene))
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


def confirm_precision(token):
    if not active or active['token'] != token or not active.get('waiting_precision'):
        raise ValueError('This precision choice is no longer active.')
    active['waiting_precision'] = False
    begin_export(active)
