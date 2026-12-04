"""Auto-import defaults and mode-specific preview policy."""
import copy
from pathlib import Path
import uuid
from . import modes, sampling, spectral


def shortest_projection(shape):
    # Ordered axes make XY win ties, including an exactly cubic input.
    return min(sampling.AXIS, key=lambda axis: shape[sampling.AXIS[axis]])


def preview_projection(scene):
    """Match the active viewport, falling back to the scene's last projection."""
    import bpy
    from mathutils import Vector
    from . import geometry
    area = bpy.context.area if bpy.context.scene == scene else None
    if area is None or area.type != 'VIEW_3D':
        areas = [a for window in bpy.context.window_manager.windows if window.scene == scene
                 for a in window.screen.areas if a.type == 'VIEW_3D']
        area = max(areas, key=lambda a: a.width*a.height) if areas else None
    current = scene.get('frelled_projection', 'XY')
    if area and area.spaces.active.region_3d:
        direction = area.spaces.active.region_3d.view_rotation @ Vector((0, 0, 1))
        return geometry.choose_projection(direction, current)
    return current if current in sampling.AXIS else 'XY'


def settings(props, defaults=False):
    result = {}
    for prop in props.bl_rna.properties:
        if prop.identifier in {'rna_type', 'volume_items', 'volume_index', 'status'}:
            continue
        is_array = getattr(prop, 'is_array', False)
        value = (prop.default_array if is_array else prop.default) if defaults else getattr(props, prop.identifier)
        result[prop.identifier] = list(value) if is_array else value
    return result


def restore(props, values):
    previous = modes.updating
    modes.updating = True
    try:
        for name, value in values.items():setattr(props, name, value)
    finally:
        modes.updating = previous


def prepare_auto(job):
    from . import volumes, image_variants
    scene = job['scene']; manifest = job['manifest']
    defaults = settings(scene.frelled, defaults=True)
    values = {name: defaults[name] for name in modes.DISPLAY_FIELDS}
    low, high, median, upper = job['auto_levels']
    values.update(live_low=median, live_high=upper, colour_low=low, colour_high=high)
    token = next((v['source_token'] for v in volumes.entries(scene)
                  if v['manifest']['source']==manifest['source'] and v['manifest']['settings']==manifest['settings']
                  and v['manifest'].get('encoding') == manifest.get('encoding')
                  and v.get('source_identity')==job['request']['source_identity']), uuid.uuid4().hex)
    item = dict(id=uuid.uuid4().hex, source_token=token, source_identity=job['request']['source_identity'],
                name=Path(manifest['source']).name, manifest=manifest, visible=True,
                banks={mode: copy.deepcopy(values) for mode in ('3D', '2D')})
    image_variants.assign(item, manifest, job['mode'], job.get('separate', False), pair=job.get('mode_manifests'))
    job['entries']=[item];job['active_volume']=item['id']


def apply_auto(job):
    scene=job['scene'];p=scene.frelled
    if modes.current(scene)=='2D':modes.leave_timeline(scene)
    scene['frelled_mode']=job['mode'];scene['frelled_components']=False
    scene['frelled_slice_frames']='{}'
    defaults=settings(p,defaults=True)
    defaults.update(filepath=job['request']['source'],data_min=job['manifest']['settings']['low'],data_max=job['manifest']['settings']['high'],
                    spectral_stretch=spectral.cube_factor(job['manifest']['shape']))
    if 'show_fits_restore' in job:
        defaults['show_fits'] = False
    restore(p,defaults)


def apply_preview(job):
    for kind in ('export','import'):
        for axis in sampling.AXIS:
            setattr(job['scene'].frelled,kind+'_'+axis.lower(),axis in job['imports'])
    if job['mode'] == '2D':
        scene = job['scene']
        scene['frelled_2d_preview'] = True
        projection = job['imports'][0]
        scene['frelled_projection'] = projection
        modes.remember(scene, projection, 1)


def is_2d_preview(scene):
    if scene.get('frelled_2d_preview'):
        return True
    # Recognise viewers saved before the explicit preview marker was added.
    manifest = modes.manifest(scene)
    indices = manifest['indices']
    return (sum(map(len, indices.values())) == 1 and
            all(values == [(manifest['shape'][sampling.AXIS[axis]]-1)//2]
                for axis, values in indices.items()) and
            indices != sampling.indices(manifest['shape'], manifest.get('sparse_factor', 0), indices))


def restore_preview_3d(scene):
    """Stage ordinary cached coverage, or retain the preview for an axes-only 3D view."""
    from . import asset_store, cache, jobs, project_assets, volumes
    # Preview bundles are deliberately insufficient evidence for a 3D load,
    # including degenerate/sparse grids where ordinary sampling has one slice.
    directories = []
    for directory in asset_store.candidates(project_assets.cubes(scene)):
        try:
            request, _result = asset_store.read_bundle(directory)
            if 'indices' not in request:
                directories.append(directory)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    modes.stash(scene)
    items = copy.deepcopy(volumes.entries(scene))
    for item in items:
        previous = item['manifest']
        request = dict(source=previous['source'], source_identity=item['source_identity'],
                       exporter=cache.exporter_id(), settings=previous['settings'],
                       storage=cache.scalar_encoding.format_for(previous),
                       sparse_factor=previous.get('sparse_factor', 0))
        found = cache.resolve(project_assets.cubes(scene), request, list(sampling.AXIS),
                              exact_log=True, directories=directories)
        if not found:
            return False
        item['manifest'] = found
    if not items:
        return False
    common = [axis for axis in sampling.AXIS
              if all(axis in item['manifest']['projections'] and
                     item['manifest']['indices'][axis] == items[0]['manifest']['indices'].get(axis)
                     for item in items)]
    if not common:
        return False
    old = modes.manifest(scene)
    slice_frames = {}
    for axis in common:
        original = (old['indices'][axis][modes.frame_for(scene, axis)-1] if axis in old['indices']
                    else (old['shape'][sampling.AXIS[axis]]-1)//2)
        values = items[0]['manifest']['indices'][axis]
        slice_frames[axis] = min(range(len(values)), key=lambda i: abs(values[i]-original))+1
    for item in items:
        item['manifest'] = sampling.subset(item['manifest'], common)
        previous = item.get('variants', {})
        if previous and previous.get('2D') == previous.get('3D'):
            item['variants'] = {mode: copy.deepcopy(item['manifest']) for mode in ('2D','3D')}
        elif previous:
            item['variants']['3D'] = copy.deepcopy(item['manifest'])
    job = dict(scene=scene, token=uuid.uuid4().hex, entries=items,
               status_before=scene.frelled.status,
               active_volume=volumes.active(scene)['id'], volume_action='preview_3d',
               mode='3D', target_mode='3D', manifest=items[0]['manifest'],
               slice_frames=slice_frames, exports=[], imports=common, coverage=None,
               process=None, tree=None, log=None, operation='assembly')
    job['builder'] = volumes.build(scene, items, job['token'], '3D')
    jobs.active = job
    jobs.suspend_fits(job)
    from . import progress
    progress.status(scene, 'Preparing cached 3D images...')
    return True
