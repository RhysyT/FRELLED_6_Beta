"""Plain-text instructions for a prepared animation, without Blender imports."""
from datetime import datetime
import json
from pathlib import Path
from uuid import uuid4

from . import recipe

LABELS = dict(live_low='Opacity minimum', live_high='Opacity maximum',
    colour_low='Colour minimum', colour_high='Colour maximum', opacity='Opacity',
    clip_alpha='Clip alpha', base_colour='RGB colour', brightness='Brightness', contrast='Contrast',
    low='Export minimum', high='Export maximum', spectral_stretch='Spectral stretch',
    height_scale='Heightfield scale', background='Background RGB', altitude='Altitude',
    azimuth='Azimuth', target_x='Target X', target_y='Target Y', target_z='Target Z',
    distance='Distance', fov='Orthographic FOV', perspective_fov='Perspective FOV (degrees)',
    minimum='Minimum', maximum='Maximum', step='Step', factor='Factor', thickness='Thickness',
    colour='RGB colour', size='Size', level='Level', slice='2D slice')
MAP_NAMES = dict(FLUX='Integrated flux', PEAK='Peak flux', MOMENT1='Moment 1', MOMENT2='Moment 2',
    FLUX_CONTOURS='Integrated flux contours', PEAK_CONTOURS='Peak flux contours',
    RENZOGRAM='Renzogram', ISOSURFACES='Isosurfaces')


def value_text(value):
    if isinstance(value, (list, tuple)):
        return '['+', '.join(value_text(v) for v in value)+']'
    return format(value, '.6g') if isinstance(value, float) else json.dumps(value, ensure_ascii=False)


def parameter_label(record, path):
    parts = path.split('.')
    field = LABELS.get(parts[-1], parts[-1])
    if parts[0] == 'volumes':
        name = record['end']['volumes'][parts[1]].get('name', parts[1])
        return f'Volume "{name}" / {field}'
    if parts[0] == 'map': return MAP_NAMES.get(record['end'].get('product'), 'Map')+' / '+field
    if parts[0] == 'particles':
        name = record['end']['particles'][parts[1]]['fixed']['name']
        return f'Particle component "{name}" / {field}'
    return ('Camera / ' if parts[0] == 'camera' else '')+field


def parameters(record):
    """Report actual endpoint values, plus time-dependent sources and rotation."""
    a = recipe.evaluate(record, record['start']['frame'])
    b = recipe.evaluate(record, record['end']['frame'])
    result = []
    for path in recipe.summary(record)['animated']:
        left, right = a, b
        for key in path.split('.'):
            left, right = left[key], right[key]
        result.append((parameter_label(record, path), left, right))
    p = record['end']['camera']
    if record.get('animate_camera', True) and p.get('turn_frames'):
        angles = [p['base_azimuth']+(state['frame']-1)*360/p['turn_frames'] for state in (a,b)]
        result.append(('Camera / Turntable azimuth (degrees)', *angles))
    for vid in record.get('sequences', {}):
        name = record['end']['volumes'][vid].get('name', vid)
        result.append((f'Volume "{name}" / FITS file', a['volumes'][vid]['source'], b['volumes'][vid]['source']))
    return result


def powershell_quote(value):
    return "'"+str(value).replace("'", "''")+"'"


def write(record, package, project, *, python, blender, installation, now=None):
    """Keep narrative lines commented so the entire file can be pasted safely."""
    now = now or datetime.now().astimezone()
    package, project = Path(package).resolve(), Path(project).resolve()
    uid = uuid4().hex[:8]
    destination = project/'Animations'/f'RunStandaloneAnimation_{uid}_{now:%Y-%m-%d}.txt'
    lines = []
    def comment(value=''):
        lines.extend('# '+line if line else '#' for line in (str(value).splitlines() or ['']))
    comment(f'Animation file for {now:%Y-%m-%d, %H:%M:%S %z}.')
    comment(f'Animation UID: {uid}')
    comment('Animation JSON: '+str(package))
    comment(f'Frames = [{record["start"]["frame"]}, {record["end"]["frame"]}] (both included)')
    comment()
    comment('Parameters animated:')
    changed = parameters(record)
    for label, a, b in changed:
        comment(f'{label} = [{value_text(a)}, {value_text(b)}]')
    if not changed: comment('No changing endpoint values.')
    p = record['end']['camera']
    if record.get('animate_camera', True) and p.get('turn_frames'):
        comment(f'Camera / Frames per turn = {p["turn_frames"]}')
    if record.get('overrides'):
        comment()
        comment('Additional values specified for individual frames:')
        for frame, values in sorted(record['overrides'].items(), key=lambda item:int(item[0])):
            comment(f'Frame {frame}: '+json.dumps(values, ensure_ascii=False))
    output, fmt = recipe.output_path(record)
    comment()
    comment(f'Output: {fmt} sequence in {output.parent} (filename prefix: {output.stem})')
    comment()
    comment('To render using a single Blender instance, close the preparation viewer first.')
    comment('Open PowerShell and paste the command block below. It loads the prepared scene and renders it.')
    comment('Existing frames are not replaced. Add --overwrite to the end of the Python command to replace them.')
    comment('These paths were recorded when preparing the animation. Update them if you move the project, Blender or FRELLED.')
    comment()
    lines.extend(('Push-Location -LiteralPath '+powershell_quote(Path(installation).resolve()),
        '$env:FRELLED_BLENDER = '+powershell_quote(Path(blender).resolve()),
        '& '+powershell_quote(Path(python).resolve())+' -m frelled_animation run '+powershell_quote(package),
        'Pop-Location'))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write('\n'.join(lines)+'\n')
    return destination
