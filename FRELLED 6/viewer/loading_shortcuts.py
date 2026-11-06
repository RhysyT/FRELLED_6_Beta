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
    from . import volumes
    scene = job['scene']; manifest = job['manifest']
    defaults = settings(scene.frelled, defaults=True)
    values = {name: defaults[name] for name in modes.DISPLAY_FIELDS}
    low, high, median, upper = job['auto_levels']
    values.update(live_low=median, live_high=upper, colour_low=low, colour_high=high)
    token = next((v['source_token'] for v in volumes.entries(scene)
                  if v['manifest']['source']==manifest['source'] and v['manifest']['settings']==manifest['settings']
                  and v.get('source_identity')==job['request']['source_identity']), uuid.uuid4().hex)
    item = dict(id=uuid.uuid4().hex, source_token=token, source_identity=job['request']['source_identity'],
                name=Path(manifest['source']).name, manifest=manifest, visible=True,
                banks={mode: copy.deepcopy(values) for mode in ('3D', '2D')})
    job['entries']=[item];job['active_volume']=item['id']


def apply_auto(job):
    scene=job['scene'];p=scene.frelled
    if modes.current(scene)=='2D':modes.leave_timeline(scene)
    scene['frelled_mode']='3D';scene['frelled_components']=False
    scene['frelled_slice_frames']='{}'
    defaults=settings(p,defaults=True)
    defaults.update(filepath=job['request']['source'],data_min=job['auto_levels'][0],data_max=job['auto_levels'][1],
                    spectral_stretch=spectral.cube_factor(job['manifest']['shape']))
    restore(p,defaults)


def apply_preview(job):
    for kind in ('export','import'):
        for axis in sampling.AXIS:
            setattr(job['scene'].frelled,kind+'_'+axis.lower(),axis in job['imports'])
    if job['mode'] == '2D':
        scene = job['scene']
        projection = job['imports'][0]
        scene['frelled_projection'] = projection
        modes.remember(scene, projection, 1)
