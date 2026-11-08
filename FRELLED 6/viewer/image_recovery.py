"""Explicit, cancellable reconstruction of a missing saved image set."""
import copy
import json
from pathlib import Path
from uuid import uuid4
import bpy
from . import shared_images, image_repository, asset_store, cache, work_paths
from .process_tree import ProcessTree
from .worker_config import default_workers, process_limit

active = None


def start(scene, identifier, source, central=False, accept_changed=False):
    global active
    if active:
        raise ValueError('An image recovery is already running.')
    ref = shared_images.references(scene)[identifier]
    request = copy.deepcopy(ref['record']['request'])
    source = str(Path(bpy.path.abspath(source or request['source'])).resolve())
    identity = cache.identity(source)
    changed = identity != request['source_identity']
    if changed and not accept_changed:
        raise ValueError('The FITS source has changed or moved. Confirm use of the selected data first.')
    if changed:
        directory = Path(bpy.path.abspath(ref['directory'])).resolve()
        from . import volumes, image_variants
        for item in volumes.entries(scene):
            parents = {Path(bpy.path.abspath(p)).resolve().parent for m in image_variants.manifests(item)
                       for paths in m['projections'].values() for p in paths}
            if directory in parents and len(parents) > 1:
                raise ValueError('This volume uses multiple image sets. Reload the whole volume to use a changed FITS source consistently.')
        for manifest in shared_images.manifests(scene):
            parents = {Path(bpy.path.abspath(p)).resolve().parent for paths in manifest['projections'].values() for p in paths}
            if directory in parents and len(parents) > 1:
                raise ValueError('This volume combines multiple image sets. Reload the whole volume to use a changed FITS source consistently.')
    from . import project_assets, naming
    parent = image_repository.root() if central else project_assets.cubes(scene)
    scratch = work_paths.job('image-recovery')
    directory = scratch / naming.cache_name(source, 'export', uuid4().hex)
    directory.mkdir(parents=True)
    request.update(source=source, source_identity=identity, directory=str(directory), operation='export',
                   workers=default_workers(), exporter=cache.exporter_id())
    request['projections'] = list(ref['record']['result']['projections'])
    req, result = scratch/'request.json', scratch/'result.json'
    asset_store.write_json(req, request)
    python = Path(bpy.app.binary_path).parent / f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
    log = (scratch/'worker.log').open('w', encoding='utf-8')
    tree = ProcessTree(process_limit(request))
    try:
        process = tree.start([str(python), str(Path(__file__).with_name('External_RenderImages.py')),
                              '--request', str(req), '--result', str(result)], log)
    except Exception:
        tree.close()
        log.close()
        raise
    active = dict(scene=scene, identifier=identifier, reference=ref, request=request,
                  directory=directory, destination=parent, result=result, process=process, tree=tree, log=log, changed=changed,
                  redraw_pending=True)
    try:
        bpy.app.timers.register(poll, first_interval=.2)
        from . import project_management
        project_management.redraw()
    except Exception:
        cancel()
        raise


def cancel():
    global active
    if active:
        job = active
        active = None
        try:
            job['tree'].close()
        finally:
            job['log'].close()
            from . import project_management
            project_management.redraw()


def finish(job):
    result = json.loads(job['result'].read_text(encoding='utf-8-sig'))
    if not result.get('success'):
        raise ValueError(result.get('error', 'Image recovery failed.'))
    if cache.identity(job['request']['source']) != job['request']['source_identity']:
        raise ValueError('FITS source changed during recovery.')
    cache.validate(job['directory'], result, job['request'])
    old = job['reference']['record']['result']
    for key in ('shape', 'encoding', 'settings', 'hdu'):
        if result.get(key) != old.get(key):
            raise ValueError('Recovered data are incompatible with this saved viewer. Load them as a new volume.')
    if not set(job['reference']['files']).issubset({Path(p).name for paths in result['projections'].values() for p in paths}):
        raise ValueError('Recovery did not produce every required slice.')
    asset_store.publish(job['directory'], job['request'], result,
                        identifier=None if job['changed'] else job['identifier'])
    path = job['directory']/asset_store.BUNDLE
    record = json.loads(path.read_text(encoding='utf-8'))
    image_repository.register(job['directory'])
    job['directory'] = image_repository.relocate(job['directory'], job['destination'])
    scene = job['scene']
    shared_images.remap(scene, {job['reference']['directory']: str(job['directory'])})
    refs = shared_images.references(scene)
    previous = refs.pop(job['identifier'])
    refs[record['id']] = dict(previous, directory=str(job['directory']), record=record)
    scene[shared_images.KEY] = json.dumps(refs)
    if job['changed']:
        from . import volumes, analysis
        directory = job['directory'].resolve()
        def affected(manifest):
            return any(Path(p).parent.resolve() == directory for paths in manifest['projections'].values() for p in paths)
        main = json.loads(scene['frelled_manifest'])
        if affected(main):
            main['source'] = job['request']['source']
            scene['frelled_manifest'] = json.dumps(main)
            analysis.set_display_path(scene, job['request']['source'])
        entries = volumes.entries(scene)
        for item in entries:
            from . import image_variants
            changed_item = False
            for manifest in image_variants.manifests(item):
                if affected(manifest):
                    manifest['source'] = job['request']['source']
                    changed_item = True
            if changed_item:
                item['source_identity'] = job['request']['source_identity']
                item['name'] = Path(job['request']['source']).name
        volumes.write(scene, entries)
        if bpy.path.abspath(scene.frelled_analysis.filepath) == job['reference']['record']['request']['source']:
            scene.frelled_analysis.filepath = job['request']['source']
            analysis.redraw(scene)
    for image in bpy.data.images:
        if image.get('frelled_image_set') == job['identifier'] and not image.packed_file:
            image['frelled_image_set'] = record['id']
            image.reload()
    shared_images.resolve(scene)
    from . import project_management
    project_management.refresh_availability(scene)
    if scene.frelled_project.directory and job['directory'].parent != image_repository.root():
        image_repository.notice(job['directory'].parent.parent.parent)


def poll():
    job = active
    if not job:
        return None
    if job.pop('redraw_pending', False):
        # The first draw allocates the taller panel. Repaint its new bounds once
        # the recovery dialog has closed, without redrawing every worker poll.
        from . import project_management
        project_management.redraw()
    if job['process'].poll() is None:
        return .2
    try:
        finish(job)
        job['scene'].frelled_management.status = 'Images recovered. Save the viewer to retain updated references.'
    except Exception as exc:
        job['scene'].frelled_management.status = 'Recovery failed: ' + str(exc)
    finally:
        cancel()
    return None
