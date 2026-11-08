"""Versioned display recipes and deterministic evaluation. No Blender imports."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import re
import time
from uuid import uuid4

VERSION = 2
VOLUME_FIELDS = ('live_low', 'live_high', 'colour_low', 'colour_high', 'opacity',
                 'clip_alpha', 'base_colour', 'brightness', 'contrast')
GLOBAL_FIELDS = ('spectral_stretch', 'height_scale', 'background')
PARTICLE_FIELDS = ('opacity', 'colour', 'size')
CAMERA_FIELDS = ('altitude', 'azimuth', 'target_x', 'target_y', 'target_z', 'distance',
                 'fov', 'perspective_fov')
MAP_FIELDS = {
    **{key: ('minimum', 'maximum', 'opacity', 'brightness', 'contrast')
       for key in ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2')},
    **{key: ('minimum', 'maximum', 'step', 'factor', 'thickness', 'colour')
       for key in ('FLUX_CONTOURS', 'PEAK_CONTOURS')},
    'RENZOGRAM': ('level', 'thickness', 'colour'),
    'ISOSURFACES': ('minimum', 'maximum', 'step', 'factor', 'opacity', 'colour'),
}
SCIENCE_FIELDS = {
    **{key: () for key in ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2')},
    **{key: ('minimum', 'maximum', 'step', 'factor', 'spacing', 'scaling')
       for key in ('FLUX_CONTOURS', 'PEAK_CONTOURS', 'ISOSURFACES')},
    'RENZOGRAM': ('level', 'scaling'),
}
REGISTRY = dict(volume=VOLUME_FIELDS, particle=PARTICLE_FIELDS, global_display=GLOBAL_FIELDS,
                camera=CAMERA_FIELDS, maps=MAP_FIELDS, export=('low', 'high'), slice=('slice',))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name('.'+uuid4().hex[:8]+'.tmp')
    try:
        with temp.open('w', encoding='utf-8') as stream:
            json.dump(value, stream, indent=2, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        # Windows readers can briefly hold a handle without FILE_SHARE_DELETE.
        for attempt in range(20):
            try:
                os.replace(temp, path)
                break
            except PermissionError:
                if attempt == 19: raise
                time.sleep(.01*(attempt+1))
    finally:
        temp.unlink(missing_ok=True)


def finite(value, path='recipe'):
    if isinstance(value, dict):
        for key, item in value.items(): finite(item, path+'.'+str(key))
    elif isinstance(value, (list, tuple)):
        for i, item in enumerate(value): finite(item, f'{path}[{i}]')
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError(path+' must be finite.')


def numeric(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)) or (
        isinstance(value, (list, tuple)) and bool(value) and all(numeric(v) for v in value))


def same_numeric_shape(value, expected):
    if isinstance(expected,(list,tuple)):
        return isinstance(value,(list,tuple)) and len(value)==len(expected) and all(
            same_numeric_shape(v,e) for v,e in zip(value,expected))
    return isinstance(value,(int,float)) and not isinstance(value,bool)


def interpolate(a, b, t, logarithmic=False):
    if isinstance(b, (list, tuple)):
        if not isinstance(a, (list, tuple)) or len(a) != len(b):
            raise ValueError('Animation vectors must have matching lengths.')
        return [interpolate(x, y, t, logarithmic) for x, y in zip(a, b)]
    if not numeric(a) or not numeric(b):
        raise ValueError('Interpolated parameters must be numeric.')
    if t == 0 or a == b: return a
    if t == 1: return b
    if logarithmic and ((a > 0 and b > 0) or (a < 0 and b < 0)):
        return math.copysign(math.exp((1-t)*math.log(abs(a))+t*math.log(abs(b))), a)
    # A constant ratio cannot reach or cross zero. Keep those paths linear.
    return a+(b-a)*t


def fields(a, b, keys, t, logarithmic=()):
    result = deepcopy(b)
    for key in keys:
        if key in b and key in a:
            result[key] = interpolate(a[key], b[key], t, key in logarithmic)
    return result


def sequence_path(source, frame):
    match = re.fullmatch(r'(.*_)(\d+)(\.(?:fits|fit|fts)(?:\.gz)?)', str(source), re.IGNORECASE)
    if not match:
        raise ValueError('"Animate FITS" needs a final numerical suffix, for example cube_001.fits.')
    return match[1]+str(frame).zfill(len(match[2]))+match[3]


def source_for(record, volume, frame):
    sequence = record.get('sequences', {}).get(volume)
    if sequence is None: return record['end']['volumes'][volume]['source']
    if isinstance(sequence, str): return sequence_path(sequence, frame)
    try: return sequence[str(frame)]
    except KeyError: raise ValueError(f'No FITS file supplied for volume {volume}, frame {frame}.') from None


def apply_overrides(result, override):
    """Per-frame numeric values only; fixed policy cannot change mid-animation."""
    allowed = {'global': GLOBAL_FIELDS, 'camera': CAMERA_FIELDS}
    for scope, values in override.items():
        if scope == 'slice':
            if not numeric(values) or isinstance(values, (list, tuple)):
                raise ValueError('Slice override must be a number.')
            result['slice'] = values
        elif scope in allowed:
            for key, value in values.items():
                if key not in allowed[scope] or not same_numeric_shape(value,result[scope][key]):
                    raise ValueError(f'Unsupported numeric override: {scope}.{key}')
                result[scope][key] = deepcopy(value)
        elif scope == 'volumes':
            for vid, entry in values.items():
                if vid not in result['volumes']: raise ValueError('Unknown override volume: '+vid)
                for section, props in entry.items():
                    keys = VOLUME_FIELDS if section == 'display' else ('low', 'high') if section == 'export' else ()
                    for key, value in props.items():
                        if key not in keys or not same_numeric_shape(value,result['volumes'][vid][section][key]):
                            raise ValueError(f'Unsupported numeric override: volumes.{vid}.{section}.{key}')
                        result['volumes'][vid][section][key] = deepcopy(value)
        elif scope == 'particles':
            for uid, props in values.items():
                if uid not in result.get('particles', {}):
                    raise ValueError('Unknown particle component: '+uid)
                for key, value in props.items():
                    if key not in PARTICLE_FIELDS or not same_numeric_shape(value, result['particles'][uid][key]):
                        raise ValueError(f'Unsupported numeric override: particles.{uid}.{key}')
                    result['particles'][uid][key] = deepcopy(value)
        elif scope == 'map':
            for key, value in values.items():
                if key not in MAP_FIELDS.get(result.get('product'), ()) or not same_numeric_shape(value,result['map'][key]):
                    raise ValueError('Unsupported map override: '+key)
                result['map'][key] = deepcopy(value)
        else: raise ValueError('Unsupported override group: '+scope)


def evaluate(record, frame):
    a, b = record['start'], record['end']
    if not a['frame'] <= frame <= b['frame']:
        raise ValueError('Frame is outside the endpoint interval.')
    t = (frame-a['frame'])/(b['frame']-a['frame'])
    result = deepcopy(b)
    result['frame'] = frame
    scaled = record.get('version', 1) >= 2
    for vid, item in result['volumes'].items():
        display = item['display']
        logarithmic = set()
        if scaled:
            if display.get('log_scale'): logarithmic.update(('live_low','live_high'))
            colour_log = display.get('colour_log') if display.get('independent_colours') else display.get('log_scale')
            if colour_log:
                logarithmic.update(('colour_low','colour_high'))
        item['display'] = fields(a['volumes'][vid]['display'], display, VOLUME_FIELDS, t, logarithmic)
        item['export'] = fields(a['volumes'][vid]['export'], item['export'], ('low', 'high'), t)
        item['source'] = source_for(record, vid, frame)
    result['global'] = fields(a['global'], b['global'], GLOBAL_FIELDS, t)
    for uid, item in result.get('particles', {}).items():
        result['particles'][uid] = fields(a.get('particles', {}).get(uid, item), item, PARTICLE_FIELDS, t)
    product = b.get('product')
    props = b.get('maps', {}).get(product, {})
    logarithmic = set()
    if scaled:
        if product in ('FLUX','PEAK','MOMENT1','MOMENT2') and props.get('stretch') == 'LOG':
            logarithmic.update(('minimum','maximum'))
        if product in ('FLUX_CONTOURS','PEAK_CONTOURS','ISOSURFACES') and props.get('spacing') == 'MULTIPLY':
            logarithmic.update(('minimum','maximum','factor'))
    result['map'] = fields(a.get('maps', {}).get(product, {}), b.get('maps', {}).get(product, {}),
                           MAP_FIELDS.get(product, ()), t, logarithmic)
    result['camera'] = deepcopy(b['camera'])
    if record.get('animate_camera', True):
        keys = ('distance', 'fov', 'perspective_fov') if b['camera'].get('turn_frames', 0) else CAMERA_FIELDS
        result['camera'] = fields(a['camera'], b['camera'], keys, t)
    result['slice'] = interpolate(a.get('slice', 1), b.get('slice', 1), t)
    apply_overrides(result, record.get('overrides', {}).get(str(frame), {}))
    # With camera animation off, even script overrides cannot move the camera.
    if not record.get('animate_camera', True): result['camera'] = deepcopy(b['camera'])
    result['slice'] = max(1, int(math.floor(result['slice']+.5)))
    finite(result)
    return result


def validate_frame(state):
    for item in state.get('particles', {}).values():
        for key in ('opacity', 'size'):
            if not numeric(item[key]) or isinstance(item[key], (list, tuple)):
                raise ValueError('Particle '+key+' must be a number.')
        maximum = 1 if item['fixed']['opacity_source'] == 'CUSTOM' else float('inf')
        if not 0 <= item['opacity'] <= maximum or item['size'] < .0001:
            raise ValueError('Particle opacity and size must lie within their GUI ranges.')
        rgb = item['colour']
        if not isinstance(rgb, (list, tuple)) or len(rgb) != 3 or any(
                not numeric(v) or isinstance(v, (list, tuple)) or not 0 <= v <= 1 for v in rgb):
            raise ValueError('Particle colour needs three RGB numbers between 0 and 1.')
    for vid, item in state['volumes'].items():
        if item['export']['low'] >= item['export']['high']:
            raise ValueError(f'Frame {state["frame"]}: invalid export range for {vid}.')
        p = item['display']
        for name in ('opacity', 'clip_alpha'):
            if not 0 <= p[name] <= 1: raise ValueError(name+' must lie between 0 and 1.')
        if len(p['base_colour']) != 3 or not all(0 <= x <= 1 for x in p['base_colour']):
            raise ValueError('Base colour needs three RGB values between 0 and 1.')
        if not -1 <= p['brightness'] <= 1 or not 0 <= p['contrast'] <= 4:
            raise ValueError('Volume brightness and contrast must lie within their GUI ranges.')
    if state['global']['spectral_stretch'] < 0: raise ValueError('Spectral stretch cannot be negative.')
    background=state['global']['background']
    if not isinstance(background,(list,tuple)) or len(background)!=3 or not all(0 <= x <= 1 for x in background):
        raise ValueError('Background colour needs three RGB values between 0 and 1.')
    c = state['camera']
    if not -90 <= c['altitude'] <= 90 or c['distance'] < .00009999:
        raise ValueError('Invalid camera altitude or distance.')
    if c['fov'] < 0 or not 1 <= c['perspective_fov'] <= 175:
        raise ValueError('Invalid camera field of view.')
    p, key = state.get('map', {}), state.get('product')
    if key not in MAP_FIELDS: return
    if not 0 <= p['opacity'] <= 1 or p['brightness'] < 0 or p['contrast'] < 0 or p['thickness'] < .001:
        raise ValueError('Map appearance values must lie within their GUI ranges.')
    if p.get('scaling') == 'NORMALISED':
        names = ('level',) if key == 'RENZOGRAM' else ('minimum', 'maximum')
        if any(not 0 <= p[n] <= 1 for n in names): raise ValueError('Normalised map values must lie between 0 and 1.')
    if key in ('FLUX_CONTOURS', 'PEAK_CONTOURS', 'ISOSURFACES') and p['minimum'] != p['maximum']:
        descending = key != 'ISOSURFACES' and p['spacing'] == 'MULTIPLY' and p['maximum'] < p['minimum']
        if p['maximum'] < p['minimum'] and not descending: raise ValueError('Maximum must be at least Minimum.')
        if p['spacing'] == 'ADD' and p['step'] <= 0: raise ValueError('Step must be positive.')
        if p['spacing'] == 'MULTIPLY' and (p['minimum'] <= 0 or p['maximum'] <= 0 or
            (not 0 < p['factor'] < 1 if descending else p['factor'] <= 1)):
            raise ValueError('Invalid multiplying map levels.')


def validate(record):
    finite(record)
    if record.get('version') not in (1, VERSION): raise ValueError('Unsupported animation recipe version.')
    a, b = record['start'], record['end']
    if any(type(s['frame']) is not int or s['frame'] < 1 for s in (a, b)) or b['frame'] <= a['frame']:
        raise ValueError('End frame must exceed Start frame, using positive integers.')
    if set(a['volumes']) != set(b['volumes']):
        raise ValueError('Both displays must contain the same volumes.')
    if set(a.get('particles', {})) != set(b.get('particles', {})):
        raise ValueError('Both displays must contain the same loaded particle components.')
    if not b['volumes'] and not b.get('particles'):
        raise ValueError('Load FITS data or particles before setting a display.')
    if not b['volumes'] and b['mode'] != '3D':
        raise ValueError('Particle-only animation uses the 3D display.')
    if a['region'] != b['region']: raise ValueError('Both displays must use the same active region.')
    if a['mode'] != b['mode']: raise ValueError('Both displays must use the same 2D or 3D mode.')
    if b['projection'] not in ('XY','XZ','ZY'): raise ValueError('Unknown FITS projection.')
    image = b['fixed']['image']
    if any(type(image[k]) is not int or not 4 <= image[k] <= 32768 for k in ('width','height')):
        raise ValueError('Image dimensions must be integers from 4 to 32768 pixels.')
    if b['camera'].get('projection') not in ('ORTHO','PERSP'):
        raise ValueError('Camera projection must be ORTHO or PERSP.')
    if type(b['camera'].get('turn_frames')) is not int or b['camera']['turn_frames'] < 0:
        raise ValueError('Frames/turn must be a nonnegative integer.')
    for item in b['volumes'].values():
        if type(item['sparse_factor']) is not int or item['sparse_factor'] < 0:
            raise ValueError('Sparse factor must be a nonnegative integer.')
        if not item['projections'] or set(item['projections'])-{'XY','XZ','ZY'}:
            raise ValueError('Choose at least one valid import projection for every volume.')
        if b['mode']=='2D' and b['projection'] not in item['projections']:
            raise ValueError('The fixed 2D projection must be imported for every volume.')
    if set(record.get('sequences', {}))-set(b['volumes']): raise ValueError('Unknown sequenced volume.')
    for key in record.get('overrides', {}):
        if str(int(key)) != key or not a['frame'] <= int(key) <= b['frame']:
            raise ValueError('Override frame is outside the endpoint interval.')
    for frame in range(a['frame'], b['frame']+1): validate_frame(evaluate(record, frame))
    output_path(record)
    return record


def can_reuse(record, vid, state, *, source_identity=None, indices=None):
    """The original encoding remains distinct from requested export bounds."""
    original = record['start']['volumes'][vid]
    item = state['volumes'][vid]
    manifest = original['manifest']
    if 'export_log' in item and item['export_log'] != manifest['settings']['log']: return False
    if 'storage' in item and item['storage'] != manifest.get('storage', 'PNG16'): return False
    if Path(original['source']).resolve() != Path(item['source']).resolve(): return False
    if source_identity is not None and original.get('identity') != source_identity: return False
    if indices is not None and manifest.get('indices') != indices: return False
    if not set(item['projections']).issubset(manifest['projections']): return False
    varying = original['export'] != record['end']['volumes'][vid]['export'] or any(
        vid in o.get('volumes', {}) and 'export' in o['volumes'][vid] for o in record.get('overrides', {}).values())
    bounds = manifest['settings']
    if not varying:
        return all(item['export'][k] == bounds[k] for k in ('low', 'high'))
    p = item['display']
    names = ('live_low', 'live_high', 'colour_low', 'colour_high') if p.get('independent_colours') else ('live_low', 'live_high')
    return all(bounds['low'] <= p[k] <= bounds['high'] for k in names)


def output_path(record, override=None):
    output = deepcopy(record['output'])
    if override: output.update(override)
    if output.get('format') not in ('PNG','JPEG','MP4'):
        raise ValueError('Animation format must be PNG or JPEG (MP4 selection uses PNG).')
    fmt = 'JPEG' if output.get('format') == 'JPEG' else 'PNG'
    return Path(output['path']).with_suffix('.jpg' if fmt == 'JPEG' else '.png'), fmt


def frame_paths(record, output=None, interval=None):
    path, _ = output_path(record, output)
    start, end = interval or (record['start']['frame'], record['end']['frame'])
    if not record['start']['frame'] <= start <= end <= record['end']['frame']:
        raise ValueError('Recording interval must lie within the original endpoint interval.')
    return [path.with_name(path.stem+f'_{frame:04d}'+path.suffix) for frame in range(start, end+1)]


def relativize(value, root):
    """Only absolute paths owned by this project travel with the package."""
    if isinstance(value, dict): return {relativize(k, root): relativize(v, root) for k, v in value.items()}
    if isinstance(value, list): return [relativize(v, root) for v in value]
    if isinstance(value, str) and Path(value).is_absolute():
        p = Path(value).resolve()
        if p.is_relative_to(root): return '@project/'+p.relative_to(root).as_posix()
    return value


def resolve(value, root):
    if isinstance(value, dict): return {resolve(k, root): resolve(v, root) for k, v in value.items()}
    if isinstance(value, list): return [resolve(v, root) for v in value]
    if isinstance(value, str) and value.startswith('@project/'):
        path = (root/value[9:]).resolve()
        if not path.is_relative_to(root): raise ValueError('Invalid project-relative animation path.')
        return str(path)
    return value


def read(package):
    path = Path(package).resolve()
    if path.is_dir(): path /= 'animation.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    root = (path.parent/raw.get('project_root', '../..')).resolve()
    return validate(resolve(raw, root)), path, root


def summary(record):
    a, b = record['start'], record['end']
    animated, fixed = [], []
    def compare(label, left, right, keys):
        for key in right:
            if left.get(key) != right[key]:
                (animated if key in keys else fixed).append(label+'.'+key)
    for vid in b['volumes']:
        compare('volumes.'+vid+'.display', a['volumes'][vid]['display'], b['volumes'][vid]['display'], VOLUME_FIELDS)
        compare('volumes.'+vid+'.export', a['volumes'][vid]['export'], b['volumes'][vid]['export'], ('low','high'))
        compare('volumes.'+vid, {k:a['volumes'][vid].get(k) for k in ('source','projections','sparse_factor','visible','name')},
                {k:b['volumes'][vid].get(k) for k in ('source','projections','sparse_factor','visible','name')}, ())
    compare('global', a['global'], b['global'], GLOBAL_FIELDS)
    for uid, item in b.get('particles', {}).items():
        compare('particles.'+uid, a.get('particles', {}).get(uid, {}), item, PARTICLE_FIELDS)
    camera_keys = (('distance','fov','perspective_fov') if b['camera'].get('turn_frames') else CAMERA_FIELDS) if record.get('animate_camera') else ()
    camera_props = [k for k in b['camera'] if not record.get('animate_camera') or k not in ('matrix','base_azimuth')]
    compare('camera', {k:a['camera'].get(k) for k in camera_props}, {k:b['camera'][k] for k in camera_props}, camera_keys)
    key = b.get('product')
    compare('map', a.get('maps', {}).get(key, {}), b.get('maps', {}).get(key, {}), MAP_FIELDS.get(key, ()))
    compare('fixed', a.get('fixed', {}), b.get('fixed', {}), ())
    compare('display', {k:a.get(k) for k in ('projection','negative','product')},
            {k:b.get(k) for k in ('projection','negative','product')}, ())
    if a.get('slice') != b.get('slice'): animated.append('slice')
    return dict(frames=b['frame']-a['frame']+1, animated=animated, fixed_differences=fixed,
                sequences=list(record.get('sequences', {})), map=key)
