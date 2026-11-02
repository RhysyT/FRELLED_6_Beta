"""Human-readable, per-frame display files. Uses only the Python standard library."""
import ast
from copy import deepcopy
import json
from pathlib import Path

from . import recipe

# Public names, internal names and descriptions. Numeric values use the GUI units.
DISPLAY = {
    'OPACITY_MINIMUM': ('live_low', 'Data value at the transparent end of the opacity range.'),
    'OPACITY_MAXIMUM': ('live_high', 'Data value at the opaque end of the opacity range.'),
    'COLOUR_MINIMUM': ('colour_low', 'Data value at the first colour. Used with independent colours.'),
    'COLOUR_MAXIMUM': ('colour_high', 'Data value at the last colour. Used with independent colours.'),
    'OPACITY': ('opacity', 'Overall FITS opacity, from 0 (transparent) to 1 (opaque).'),
    'CLIP_ALPHA': ('clip_alpha', 'Hide samples whose opacity is below this value, from 0 to 1.'),
    'BASE_RGB': ('base_colour', 'FITS base colour as [red, green, blue], each from 0 to 1.'),
    'BRIGHTNESS': ('brightness', 'FITS brightness, from -1 to 1.'),
    'CONTRAST': ('contrast', 'FITS contrast, from 0 to 4.'),
}
EXPORT = {
    'EXPORT_MINIMUM': ('low', 'Lower data value encoded in exported FITS images.'),
    'EXPORT_MAXIMUM': ('high', 'Upper encoded data value. Must exceed "EXPORT_MINIMUM".'),
}
GLOBAL = {
    'SPECTRAL_STRETCH': ('spectral_stretch', 'Spectral-axis display stretch, at least 0.'),
    'HEIGHTFIELD_SCALE': ('height_scale', 'Heightfield scale. Used when heightfield display is enabled.'),
    'BACKGROUND_RGB': ('background', 'Background as [red, green, blue], each from 0 to 1.'),
}
CAMERA = {
    'CAMERA_ALTITUDE': ('altitude', 'Camera altitude in degrees, from -90 to 90.'),
    'CAMERA_AZIMUTH': ('azimuth', 'Camera azimuth in degrees. Values may pass through 360.'),
    **{'CAMERA_TARGET_'+axis.upper(): ('target_'+axis, 'Camera target '+axis.upper()+' in Blender world coordinates.') for axis in 'xyz'},
    'CAMERA_DISTANCE': ('distance', 'Distance from camera to target in Blender world units, greater than 0.'),
    'CAMERA_FOV': ('fov', 'Orthographic field of view in Blender world units. 0 uses the region fit.'),
    'CAMERA_PERSPECTIVE_FOV': ('perspective_fov', 'Perspective field of view in degrees, from 1 to 175.'),
}
MAP = {
    'MAP_MINIMUM': ('minimum', 'Minimum map value or first contour/surface level.'),
    'MAP_MAXIMUM': ('maximum', 'Maximum map value or last contour/surface level.'),
    'MAP_LEVEL': ('level', 'Renzogram level.'),
    'MAP_STEP': ('step', 'Level interval when "Linear" is selected, greater than 0.'),
    'MAP_FACTOR': ('factor', 'Level ratio when "Multiply" is selected.'),
    'MAP_THICKNESS': ('thickness', 'Contour or renzogram line thickness, at least 0.001.'),
    'MAP_RGB': ('colour', 'Map colour as [red, green, blue], each from 0 to 1. Used for a single colour.'),
    'MAP_OPACITY': ('opacity', 'Map opacity, from 0 to 1.'),
    'MAP_BRIGHTNESS': ('brightness', 'Map brightness, at least 0.'),
    'MAP_CONTRAST': ('contrast', 'Map contrast, at least 0.'),
}
PARTICLE = {
    'OPACITY': ('opacity', 'Particle opacity, or its column multiplier.'),
    'RGB': ('colour', 'Custom particle [red, green, blue], each from 0 to 1.'),
    'SIZE': ('size', 'Particle radius, or its column multiplier.'),
}


def schema(record):
    """Only the selected map family and existing volume IDs are valid."""
    result = {'SLICE': (('slice',), '2D slice number, starting at 1. Animation time is "FRAME".')}
    for group, table in (('global', GLOBAL), ('camera', CAMERA)):
        result.update({name: ((group, key), text) for name, (key, text) in table.items()})
    for vid, item in record['end']['volumes'].items():
        prefix = '' if vid == record['end']['active_volume'] else 'VOLUME.'+vid+'.'
        label = 'Volume "'+item.get('name', vid)+'": '
        for section, table in (('display', DISPLAY), ('export', EXPORT)):
            result.update({prefix+name: (('volumes', vid, section, key), label+text)
                           for name, (key, text) in table.items()})
        result[prefix+'FITS_FILE'] = (('source', vid), label+'FITS filename. Relative paths start beside this display file.')
    keys = recipe.MAP_FIELDS.get(record['end'].get('product'), ())
    result.update({name: (('map', key), text+' Units/scaling follow the prepared map settings.')
                   for name, (key, text) in MAP.items() if key in keys})
    active = record['end'].get('active_particle')
    for uid, item in record['end'].get('particles', {}).items():
        prefix = 'PARTICLE_' if uid == active else 'PARTICLE.'+uid+'.'
        result.update({prefix+name: (('particles', uid, key), 'Component "'+item['fixed']['name']+'": '+text)
                       for name, (key, text) in PARTICLE.items()})
    return result


def camera_values(record, frame):
    camera = recipe.evaluate(record, frame)['camera']
    values = {key: deepcopy(camera[key]) for key in recipe.CAMERA_FIELDS}
    if record.get('animate_camera', True) and camera.get('turn_frames'):
        values['azimuth'] = camera['base_azimuth']+(frame-1)*360/camera['turn_frames']
    return values


def parameters(record, frame):
    state = recipe.evaluate(record, frame)
    camera = camera_values(record, frame)
    result = {'FRAME': frame}
    for name, (path, _) in schema(record).items():
        if path[0] == 'camera' and not record.get('animate_camera', True):
            continue  # Preserve a fixed, possibly manually positioned camera unless explicitly requested.
        value = state
        if path[0] == 'source': value = state['volumes'][path[1]]['source']
        elif path[0] == 'camera': value = camera[path[1]]
        else:
            for key in path: value = value[key]
        result[name] = deepcopy(value)
    return result


def display_parameters(package, frame):
    """Return a flat dictionary of the prepared animation's values at this frame."""
    record, _, _ = recipe.read(package)
    return parameters(record, frame)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result: raise ValueError('Repeated parameter: '+key)
        result[key] = value
    return result


def read_display_file(path):
    """Read data only. Text accepts literals, never expressions or Python execution."""
    path = Path(path)
    try:
        text = path.read_text(encoding='utf-8-sig')
        if path.suffix.lower() == '.json':
            values = json.loads(text, object_pairs_hook=unique_pairs)
        elif path.suffix.lower() == '.txt':
            pairs = []
            for number, line in enumerate(text.splitlines(), 1):
                if not line.strip() or line.lstrip().startswith('#'): continue
                name, separator, value = line.partition('=')
                if not separator: raise ValueError(f'Line {number} needs PARAMETER = VALUE.')
                try: parsed = ast.literal_eval(value.strip())
                except (ValueError, SyntaxError):
                    raise ValueError(f'Line {number} needs a number, a list, or a quoted filename.') from None
                pairs.append((name.strip(), parsed))
            values = unique_pairs(pairs)
        else: raise ValueError('Use a .txt or .json display file.')
        if not isinstance(values, dict): raise ValueError('A display file must contain named parameters.')
        if type(values.get('FRAME')) is not int or values['FRAME'] < 1:
            raise ValueError('FRAME must be a positive integer.')
        recipe.finite(values)
        return values
    except (ValueError, TypeError) as exc:
        raise ValueError(str(path)+': '+str(exc)) from exc


def write_display_file(path, values, *, descriptions=None, overwrite=False):
    """Write one .txt or .json file. Refuse replacement unless explicitly requested."""
    path = Path(path)
    if path.suffix.lower() not in ('.txt', '.json'): raise ValueError('Use .txt or .json.')
    if type(values.get('FRAME')) is not int or values['FRAME'] < 1: raise ValueError('FRAME must be a positive integer.')
    recipe.finite(values)
    if path.suffix.lower() == '.json': text = json.dumps(values, indent=2, allow_nan=False)+'\n'
    else:
        lines = ['# FRELLED 6 display values for one frame.', '# Numbers use the GUI units. RGB lists use values from 0 to 1.']
        for name, value in values.items():
            if descriptions and name in descriptions: lines.append('# '+descriptions[name][1])
            lines.append(name+' = '+json.dumps(value, allow_nan=False, ensure_ascii=False))
        text = '\n'.join(lines)+'\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w' if overwrite else 'x', encoding='utf-8') as stream: stream.write(text)
    return path


def export_display_files(package, directory, *, format='txt'):
    """Export complete evaluated values. The destination must be a new folder."""
    if format not in ('txt', 'json'): raise ValueError('Display format must be txt or json.')
    record, _, _ = recipe.read(package)
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=False)
    for frame in range(record['start']['frame'], record['end']['frame']+1):
        write_display_file(directory/f'display_{frame:04d}.{format}', parameters(record, frame), descriptions=schema(record))
    return directory


def compile_files(record, directory):
    """Translate every input frame to existing overrides and FITS sequences."""
    directory = Path(directory).resolve()
    files = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in ('.txt', '.json'))
    descriptions = schema(record)
    frames = {}
    for path in files:
        values = read_display_file(path)
        frame = values['FRAME']
        if frame in frames: raise ValueError(f'{path}: repeated FRAME {frame}.')
        unknown = set(values)-set(descriptions)-{'FRAME'}
        if unknown: raise ValueError(str(path)+': unknown or unavailable parameter: '+', '.join(sorted(unknown)))
        frames[frame] = (path, values)
    expected = set(range(record['start']['frame'], record['end']['frame']+1))
    if set(frames) != expected:
        missing, extra = sorted(expected-set(frames)), sorted(set(frames)-expected)
        raise ValueError(f'Supply one display file for every prepared frame. Missing: {missing}. Outside interval: {extra}.')
    result = deepcopy(record)
    custom_camera = any(name in CAMERA for _, values in frames.values() for name in values)
    if custom_camera:
        result['animate_camera'] = True
        for end in ('start', 'end'): result[end]['camera']['turn_frames'] = 0
    # Expand existing sequences only when a file explicitly changes a source.
    source_volumes = {descriptions[name][0][1] for _, values in frames.values() for name in values
                      if name in descriptions and descriptions[name][0][0] == 'source'}
    for vid in source_volumes:
        result.setdefault('sequences', {})[vid] = {str(f): recipe.source_for(record, vid, f) for f in sorted(expected)}
    snapshots = []
    for frame, (path, values) in sorted(frames.items()):
        override = result.setdefault('overrides', {}).setdefault(str(frame), {})
        if custom_camera: override['camera'] = camera_values(record, frame)
        saved_values = deepcopy(values)
        for name, value in values.items():
            if name == 'FRAME': continue
            keys = descriptions[name][0]
            if keys[0] == 'source':
                if not isinstance(value, str) or not value.strip(): raise ValueError(str(path)+': '+name+' needs a FITS filename.')
                source = Path(value).expanduser()
                source = source if source.is_absolute() else path.parent/source
                result['sequences'][keys[1]][str(frame)] = saved_values[name] = str(source.resolve())
            else:
                if name == 'MAP_RGB' and (not isinstance(value, (list, tuple)) or len(value) != 3 or
                        any(not recipe.numeric(v) or isinstance(v, (list, tuple)) or not 0 <= v <= 1 for v in value)):
                    raise ValueError(str(path)+': MAP_RGB needs three numbers between 0 and 1.')
                target = override
                for key in keys[:-1]: target = target.setdefault(key, {})
                target[keys[-1]] = deepcopy(value)
        try: recipe.validate_frame(recipe.evaluate(result, frame))
        except (ValueError, TypeError, KeyError) as exc: raise ValueError(str(path)+': '+str(exc)) from exc
        snapshots.append(saved_values)
    # The worker refreshes these from the actual input headers during preparation.
    result.pop('source_records', None)
    result.pop('summary', None)
    return recipe.validate(result), snapshots


def prepare_display_files(package, directory, destination):
    """Prepare a new package from display files, retaining the original GUI package."""
    from .client import Job
    record, package, _ = recipe.read(package)
    compiled, snapshots = compile_files(record, directory)
    job = Job(dict(operation='prepare_displays', package=str(package), record=compiled,
                   displays=snapshots, destination=str(Path(destination).resolve())))
    result = job.wait()
    if not result.get('success'):
        raise RuntimeError(result.get('error', 'Display-file preparation failed.')+f' Log: {job.directory / "worker.log"}')
    return Path(result['package'])
