"""Capture, validate and publish Stage 16 packages inside Blender."""
from copy import deepcopy
import json
import math
import os
import sys
from pathlib import Path
import uuid

import bpy
from frelled_animation import recipe
from . import cache, modes, volumes, figure_export, camera_animation, project_assets, saving, sampling

MAP_SETTINGS = ('scaling', 'minimum', 'maximum', 'level', 'step', 'factor', 'thickness',
                'spacing', 'stretch', 'palette', 'image_palette', 'colour', 'colour_by',
                'colour_range', 'display', 'opacity', 'brightness', 'contrast', 'reverse')
FIGURE_SETTINGS = ('preset', 'background', 'grid_colour', 'axes_colour', 'show_grid', 'selectable')
ANALYSIS_SETTINGS = ('filepath', 'rest_frequency', 'convention', 'sky', 'hide', 'label_size', 'line_width')
IMAGE_SETTINGS = ('width', 'height', 'format', 'title_size', 'title_gap', 'bottom_left', 'clip_fits', 'hide_others')


def properties(group, names):
    def plain(v):
        return v if isinstance(v, (str, int, float, bool)) else list(v)
    return {name: plain(getattr(group, name)) for name in names}


def snapshot(context, frame):
    from . import regions, header_editor
    scene = context.scene
    volumes.ensure(scene)
    volumes.stash(scene)
    from . import particle_animation
    particle_values, active_particle = particle_animation.snapshot(scene)
    if not volumes.entries(scene) and not particle_values:
        raise ValueError('Load FITS data or particles before setting a display.')
    owner = figure_export.owner(context)
    cam = figure_export.camera_for(scene, owner)
    if cam is None: raise ValueError('Use "Image edit" to create a camera for this region first.')
    if not owner.get('frelled_animation_id'): owner['frelled_animation_id'] = uuid.uuid4().hex
    camera_animation.sync(scene)
    p, image = cam.data.frelled_animation, cam.data.frelled_image
    camera = properties(p, recipe.CAMERA_FIELDS[:-2]+('projection', 'turn_frames'))
    camera.update(fov=image.fov, perspective_fov=image.perspective_fov,
                  base_azimuth=p.get('base_azimuth', p.azimuth),
                  matrix=[list(row) for row in cam.matrix_world])
    if not p.turn_frames: camera['azimuth'] = p.get('base_azimuth', p.azimuth)
    mode = modes.current(scene) if volumes.entries(scene) else '3D'
    items = {}
    for v in volumes.entries(scene):
        manifest = deepcopy(v['manifest'])
        active = v['id'] == scene.get('frelled_active_volume')
        bounds = dict(low=scene.frelled.data_min, high=scene.frelled.data_max) if active else {
            k:manifest['settings'][k] for k in ('low','high')}
        projection = [p for p in ('XY','XZ','ZY') if getattr(scene.frelled, 'import_'+p.lower())] if active else list(manifest['projections'])
        items[v['id']] = dict(source=manifest['source'], identity=deepcopy(v.get('source_identity')),
            exporter=cache.exporter_id(), storage=scene.frelled_encoding.storage,
            export_log=scene.frelled_encoding.encoding == 'LOG',
            manifest=manifest, display=deepcopy(v['banks'][mode]), export=bounds,
            projections=projection, sparse_factor=scene.frelled.sparse_factor if active else manifest.get('sparse_factor',0),
            visible=v['visible'], name=v['name'])
    product = scene.frelled_mapping.product
    if not items and not scene.frelled_analysis.filepath:
        product = None
    maps = {key:properties(getattr(scene.frelled_mapping,key.lower()), MAP_SETTINGS) for key in recipe.MAP_FIELDS}
    maps['ISOSURFACES']['opacity'] = scene.frelled_mapping.isosurfaces.iso_opacity
    path = camera_animation.output_path(scene, cam)
    return dict(frame=int(frame), region=owner['frelled_animation_id'], region_name=owner.name,
        mode=mode, projection=scene.get('frelled_projection','XY'), negative=bool(scene.get('frelled_negative',False)),
        active_volume=scene.get('frelled_active_volume'), volumes=items, maps=maps,
        particles=particle_values, active_particle=active_particle,
        product=product if product in recipe.MAP_FIELDS else None,
        **{'global':dict(spectral_stretch=scene.frelled.spectral_stretch,
            height_scale=scene.frelled.height_scale, background=list(scene.frelled_figures.background))},
        camera=camera, slice=modes.frame_for(scene,scene.get('frelled_projection','XY')) if mode=='2D' else 1,
        fixed=dict(figures=properties(scene.frelled_figures,FIGURE_SETTINGS),
            analysis=dict(properties(scene.frelled_analysis,ANALYSIS_SETTINGS),filepath=bpy.path.abspath(scene.frelled_analysis.filepath)),
            image=properties(image,IMAGE_SETTINGS),
            height=properties(scene.frelled,('height_enabled','height_function','height_lock','height_limit','height_vertices')),
            show_fits=scene.frelled.show_fits, region_clip=scene.frelled.region_clip,
            components=bool(scene.get('frelled_components',False)),
            headers=deepcopy(header_editor.records(scene))),
        output=dict(path=str(path), format=p.format))


def make_recipe(start, end, *, animate_camera=True, animate_fits=False, sequences=None, overrides=None):
    result = dict(version=recipe.VERSION, start=deepcopy(start), end=deepcopy(end),
        animate_camera=bool(animate_camera), sequences=deepcopy(sequences or {}), overrides=deepcopy(overrides or {}),
        output=deepcopy(end['output']), scene='setup.blend')
    if animate_fits:
        if not start['volumes']:
            raise ValueError('"Animate FITS" needs a loaded FITS volume.')
        vid = start['active_volume']
        if vid != end['active_volume']:
            raise ValueError('Keep the same volume active while setting a FITS sequence.')
        result['sequences'].setdefault(vid, end['volumes'][vid]['source'])
    return recipe.validate(result)


def grid(path):
    """Canonical WCS calibration, ignoring observation/comment cards."""
    from astropy.io import fits
    from astropy.wcs import WCS
    from .fits_metadata import _cube_metadata
    with fits.open(path, memmap=True, do_not_scale_image_data=True) as hdus:
        meta = _cube_metadata(hdus)
        header = hdus[meta['hdu']].header
        wcs = WCS(header, relax=True)
        observation = {'DATE-OBS','MJD-OBS','DATE-AVG','MJD-AVG','DATE-BEG','MJD-BEG','DATE-END','MJD-END'}
        return dict(shape=meta['shape'], calibration={k:v for k,v in wcs.to_header(relax=True).items() if k not in observation})


def same_grid(a, b):
    if a['shape'] != b['shape'] or set(a['calibration']) != set(b['calibration']): return False
    for key, value in a['calibration'].items():
        other = b['calibration'][key]
        if isinstance(value, (int,float)) and isinstance(other,(int,float)):
            if not math.isclose(value, other, rel_tol=1e-10, abs_tol=1e-10): return False
        elif value != other: return False
    return True


def preflight(record, report=lambda message: None, *, verify_saved=False):
    recipe.validate(record)
    sources, grids = {}, {}
    previous = record.get('source_records', {})
    start, end = record['start'], record['end']
    common_shape = None
    common_indices = None
    for vid, item in end['volumes'].items():
        original = start['volumes'][vid]
        original_path = str(Path(original['source']).resolve())
        baseline = grid(original_path)
        if common_shape is None: common_shape = baseline['shape']
        elif baseline['shape'] != common_shape: raise ValueError('Volumes must use identical pixel/channel dimensions.')
        paths = {recipe.source_for(record,vid,f) for f in range(start['frame'],end['frame']+1)} | {original_path}
        for path in sorted(paths):
            path = str(Path(path).resolve())
            report('Checking '+Path(path).name)
            if not Path(path).is_file(): raise ValueError('Missing FITS sequence member: '+path)
            identity = cache.identity(path)
            if verify_saved and previous.get(path) != identity:
                raise ValueError('FITS source changed after preparation: '+path)
            if path == original_path and original.get('identity') != identity:
                raise ValueError('The original loaded FITS has changed. Load it again before preparing animation.')
            if path not in grids: grids[path] = grid(path)
            current = grids[path]
            if not same_grid(baseline,current): raise ValueError('Incompatible FITS sequence grid or coordinate calibration: '+path)
            sources[path] = identity
        if not item['projections']: raise ValueError('Select an import projection for every volume.')
        indices = sampling.indices(original['manifest']['shape'],item['sparse_factor'],item['projections'])
        if common_indices is None: common_indices = indices
        elif indices != common_indices: raise ValueError('All volumes must use identical projection sampling.')
        if original.get('exporter') != cache.exporter_id():
            raise ValueError('The scalar exporter changed. Load data and record the displays again.')
        if original['manifest'].get('encoding') != sampling.ENCODING:
            raise ValueError('Load data again with the current scalar exporter before preparing animation.')
        for paths in original['manifest']['projections'].values():
            if any(not Path(p).is_file() for p in paths): raise ValueError('Original cube PNGs are missing. Load data again.')
    analysis = end['fixed']['analysis']['filepath']
    for item in end.get('particles', {}).values():
        for path, expected in item.get('sources', {}).items():
            report('Checking particle source '+Path(path).name)
            if not Path(path).is_file(): raise ValueError('Missing particle source: '+path)
            if cache.identity(path) != expected:
                raise ValueError('Particle source changed after recording the end display: '+path)
    if end.get('product') and analysis:
        path = str(Path(analysis).resolve())
        ident = cache.identity(path)
        if verify_saved and previous.get(path) != ident: raise ValueError('Analysis FITS changed after preparation.')
        sources[path] = ident
    from . import fits_headers
    for path, overlay in end['fixed'].get('headers',{}).items():
        if overlay['identity'] != fits_headers.identity(path): raise ValueError('An accepted Analysis header is stale: '+path)
    if end.get('product') in ('FLUX_CONTOURS','PEAK_CONTOURS','ISOSURFACES'):
        from types import SimpleNamespace
        from .isosurface_science import levels
        for frame in range(start['frame'],end['frame']+1):
            state = recipe.evaluate(record,frame)
            levels(SimpleNamespace(**state['map']),0.,1.,'isosurface' if end['product']=='ISOSURFACES' else 'contour')
    record['source_records'] = sources
    return record


def prepare(context, record, destination=None):
    from . import operations
    if operations.busy(): raise ValueError('Finish or cancel the current operation before preparing animation.')
    scene = context.scene
    root = project_assets.ensure_project(scene)
    path = Path(destination) if destination else root/'Animations'/('animation-'+uuid.uuid4().hex[:8])
    path = path.resolve()
    if not path.is_relative_to(root/'Animations'):
        raise ValueError('Prepared animations belong inside the project’s "Animations" folder.')
    if (path/'animation.json').exists() or (path/'setup.blend').exists():
        raise FileExistsError('Choose a new animation package folder.')
    python = Path(sys.prefix)/'bin'/('python.exe' if os.name == 'nt' else 'python3')
    if not python.is_file(): raise RuntimeError('Blender’s standalone Python executable was not found: '+str(python))
    preflight(record)
    expected = set(record['end'].get('particles', {}))
    if expected - {c.uid for c in scene.frelled_particles.components}:
        raise ValueError('The scene is missing particle components from the recorded display.')
    record['summary'] = recipe.summary(record)
    record['summary'].update(export_frames=0,export_count=0,map_regenerations=0)
    from . import sampling
    previous_map = None
    for frame in range(record['start']['frame'],record['end']['frame']+1):
        state = recipe.evaluate(record,frame)
        exports = sum(not recipe.can_reuse(record,vid,state,source_identity=cache.identity(item['source']),
            indices=sampling.indices(item['manifest']['shape'],item['sparse_factor'],item['projections']))
            for vid,item in state['volumes'].items())
        record['summary']['export_frames'] += bool(exports)
        record['summary']['export_count'] += exports
        key = state.get('product')
        if key:
            source = state['fixed']['analysis']['filepath']
            followed = next((vid for vid in record.get('sequences',{}) if
                Path(record['end']['volumes'][vid]['source']).resolve()==Path(source).resolve()),None)
            source = state['volumes'][followed]['source'] if followed else source
            signature = (source,tuple(state['map'][k] for k in recipe.SCIENCE_FIELDS[key]))
            if signature != previous_map: record['summary']['map_regenerations'] += 1
            previous_map = signature
    path.mkdir(parents=True, exist_ok=True)
    scene['frelled_code_root'] = str(Path(__file__).resolve().parents[1])
    # Save Copy restores the live project ownership and shares existing assets in this project.
    if saving.save_project(str(path/'setup.blend'), copy=True, show_save_modified_images_dialog=False) != {'FINISHED'}:
        raise RuntimeError('Could not save the prepared scene.')
    record['project_root'] = os.path.relpath(root,path).replace('\\','/')
    recipe.write_json(path/'animation.json', recipe.relativize(record, root))
    recipe.write_json(path/'summary.json', record['summary'])
    from frelled_animation import standalone
    standalone.write(record,path/'animation.json',root,python=python,blender=bpy.app.binary_path,
        installation=Path(__file__).resolve().parents[1])
    return path/'animation.json'


def configure_endpoints(context, config):
    """Compact endpoint settings accept active display aliases and stable volume IDs."""
    base = snapshot(context, config.get('start',{}).get('frame',1))
    def endpoint(values):
        result = deepcopy(base)
        vid = result['active_volume']
        for group, value in values.items():
            if group in ('display','export','global','camera'):
                target = result['volumes'][vid][group] if group in ('display','export') else result[group]
                unknown=set(value)-set(target)
                if unknown: raise ValueError('Unknown '+group+' setting: '+', '.join(sorted(unknown)))
                target.update(value)
            elif group == 'map':
                key = config.get('product',result['product'])
                if key not in recipe.MAP_FIELDS: raise ValueError('Choose a supported map for map overrides.')
                result['maps'][key].update(value)
            elif group == 'volumes':
                for ident, entry in value.items():
                    if ident == 'active': ident = vid
                    if ident not in result['volumes']: raise ValueError('Unknown volume: '+ident)
                    for key, val in entry.items():
                        if isinstance(val,dict) and isinstance(result['volumes'][ident].get(key),dict):
                            result['volumes'][ident][key].update(val)
                        else: result['volumes'][ident][key] = deepcopy(val)
            elif group == 'particles':
                for ident, entry in value.items():
                    if ident == 'active': ident = result['active_particle']
                    if ident not in result['particles']: raise ValueError('Unknown particle component: '+str(ident))
                    if set(entry) - set(recipe.PARTICLE_FIELDS):
                        raise ValueError('Only opacity, colour and size accept particle endpoint overrides.')
                    result['particles'][ident].update(deepcopy(entry))
            elif group in ('frame','slice','projection','product'): result[group] = value
            else: raise ValueError('Unknown endpoint setting: '+group)
        if 'product' in config: result['product'] = config['product']
        if 'camera' in config: result['camera'].update(config['camera'])
        if 'output' in config: result['output'].update(config['output'])
        if 'camera' in values or 'camera' in config:
            from mathutils import Vector, Euler, Matrix
            c = result['camera']
            a,z = math.radians(c['altitude']),math.radians(c['azimuth'])
            target = Vector(tuple(c['target_'+axis] for axis in 'xyz'))
            location = target+Vector((math.cos(a)*math.sin(z),-math.cos(a)*math.cos(z),math.sin(a)))*c['distance']
            c['matrix'] = [list(row) for row in Matrix.LocRotScale(location,Euler((math.pi/2-a,0,z)),Vector((1,1,1)))]
            c['base_azimuth'] = c['azimuth']
        return result
    start, end = endpoint(config.get('start',{'frame':1})), endpoint(config.get('end',{'frame':250}))
    sequences = {base['active_volume'] if k=='active' else k:v for k,v in config.get('sequences',{}).items()}
    overrides = deepcopy(config.get('overrides',{}))
    for value in overrides.values():
        if 'active' in value.get('volumes',{}): value['volumes'][base['active_volume']] = value['volumes'].pop('active')
        if 'active' in value.get('particles',{}):
            value['particles'][base['active_particle']] = value['particles'].pop('active')
    return make_recipe(start,end,animate_camera=config.get('animate_camera',True),
                       animate_fits=config.get('animate_fits',False),sequences=sequences,overrides=overrides)
