"""Check readable display files and optionally render them in an isolated worker.

Usage: Blender's ordinary Python -B tools/check_stage16_display_files.py PACKAGE [--render]
PACKAGE is the retained, read-only, tiny Stage 16 log-interpolation fixture
(three frames, no selected map). All new outputs use work_paths.
"""
from regression_paths import isolated_job
from copy import deepcopy
import importlib.util
import json
import math
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from frelled_animation import client, recipe
from frelled_animation import display_files as displays

out = isolated_job('s16-files')
print('OUTPUT: '+str(out), flush=True)
checks = []


def check(name, value):
    assert value, name
    checks.append(name)
    print('PASS: '+name, flush=True)


def reject(name, function, message):
    try: function()
    except (ValueError, FileExistsError) as exc: check(name, message in str(exc))
    else: raise AssertionError('Accepted invalid input: '+name)


def save_set(record, directory, change=None, format='txt'):
    directory.mkdir()
    for frame in range(record['start']['frame'], record['end']['frame']+1):
        values = displays.parameters(record, frame)
        if change: change(values, frame)
        displays.write_display_file(directory/f'display_{frame:04d}.{format}', values)


def completed(job):
    result = job.wait(timeout=240)
    if not result.get('success'):
        print((job.directory/'worker.log').read_text(encoding='utf-8', errors='replace')[-3500:])
        raise AssertionError(result)
    return result


try:
    record, package, root = recipe.read(sys.argv[1])
    original_bytes = package.read_bytes()
    check('Public API imports without Blender', 'bpy' not in sys.modules)
    schema = displays.schema(record)
    active_fields = {path[-1] for path, _ in schema.values() if path[:3] == ('volumes', record['end']['active_volume'], 'display')}
    check('Readable names cover every animated FITS display value', active_fields == set(recipe.VOLUME_FIELDS))
    check('Readable names cover global and camera registries', {p[-1] for p, _ in schema.values() if p[0]=='global'} == set(recipe.GLOBAL_FIELDS)
          and {p[-1] for p, _ in schema.values() if p[0]=='camera'} == set(recipe.CAMERA_FIELDS))
    for fmt in ('txt', 'json'):
        folder = displays.export_display_files(package, out/f'roundtrip-{fmt}', format=fmt)
        compiled, _ = displays.compile_files(record, folder)
        check(fmt+' preserves every evaluated numeric value', all(
            displays.parameters(record, f) == displays.parameters(compiled, f)
            for f in range(record['start']['frame'], record['end']['frame']+1)))
    reject('Export refuses an existing folder', lambda: displays.export_display_files(package, folder), 'exists')
    for product in recipe.MAP_FIELDS:
        changed = deepcopy(record)
        for end in ('start', 'end'): changed[end]['product'] = product
        folder = out/product
        save_set(changed, folder)
        compiled, _ = displays.compile_files(changed, folder)
        check(product+' supports its complete numeric map settings',
              {p[-1] for p, _ in displays.schema(changed).values() if p[0]=='map'} == set(recipe.MAP_FIELDS[product]) and
              recipe.evaluate(changed, changed['start']['frame'])['map'] == recipe.evaluate(compiled, changed['start']['frame'])['map'])
    changed = deepcopy(record)
    for end in ('start', 'end'):
        changed[end]['volumes']['second'] = deepcopy(next(iter(changed[end]['volumes'].values())))
        changed[end]['volumes']['second']['name'] = 'Second volume'
    folder = out/'multi-volume'
    save_set(changed, folder, lambda v, f: v.update({'VOLUME.second.OPACITY': .123}))
    compiled, _ = displays.compile_files(changed, folder)
    check('Stable volume IDs independently control a second volume', all(recipe.evaluate(compiled, f)['volumes']['second']['display']['opacity']==.123
          for f in range(record['start']['frame'], record['end']['frame']+1)))
    changed = deepcopy(record)
    changed['end']['camera'].update(turn_frames=10, base_azimuth=7.)
    folder = out/'turntable'
    save_set(changed, folder)
    compiled, _ = displays.compile_files(changed, folder)
    check('Exported turntable poses are baked once', compiled['end']['camera']['turn_frames']==0 and all(
        math.isclose(recipe.evaluate(compiled, f)['camera']['azimuth'], 7+(f-1)*36)
        for f in range(record['start']['frame'], record['end']['frame']+1)))
    changed['animate_camera'] = False
    folder = out/'fixed-camera'
    save_set(changed, folder)
    compiled, _ = displays.compile_files(changed, folder)
    check('Fixed camera matrix is retained without camera assignments', not compiled['animate_camera'] and
          recipe.evaluate(compiled, record['start']['frame'])['camera'] == changed['end']['camera'])
    for path in folder.glob('*.txt'):
        values = displays.read_display_file(path)
        values['CAMERA_AZIMUTH'] = 123.
        displays.write_display_file(path, values, overwrite=True)
    compiled, _ = displays.compile_files(changed, folder)
    check('Explicit camera assignment enables managed poses', compiled['animate_camera'] and
          recipe.evaluate(compiled, record['start']['frame'])['camera']['azimuth']==123.)

    # Sparse files retain prepared values and support arbitrary filenames/order.
    folder = out/'sparse'; folder.mkdir()
    first, last = record['start']['frame'], record['end']['frame']
    for f in range(first, last+1):
        displays.write_display_file(folder/f'arbitrary-{last-f}.txt', {'FRAME':f, 'OPACITY':.1+.7*((f-first)/(last-first))**2})
    compiled, _ = displays.compile_files(record, folder)
    check('Sparse files give explicit nonlinear opacity at each frame', all(math.isclose(recipe.evaluate(compiled, f)['volumes'][compiled['end']['active_volume']]['display']['opacity'],
          .1+.7*((f-first)/(last-first))**2) for f in range(first, last+1)))
    file = next(folder.glob('*.txt'))
    values = displays.read_display_file(file)
    displays.write_display_file(file, dict(values, FITS_FILE='../../source.fits'), overwrite=True)
    compiled, _ = displays.compile_files(record, folder)
    vid = compiled['end']['active_volume']
    check('Relative FITS filenames start beside their display file', recipe.source_for(compiled, vid, values['FRAME']) == str((folder/'../../source.fits').resolve()))
    displays.write_display_file(file, values, overwrite=True)
    displays.write_display_file(folder/'duplicate.json', values)
    reject('Repeated frames identify the offending file', lambda: displays.compile_files(record, folder), 'repeated FRAME')
    (folder/'duplicate.json').unlink()
    file.rename(file.with_suffix('.disabled'))
    reject('Missing frames are rejected', lambda: displays.compile_files(record, folder), 'Missing:')
    file.with_suffix('.disabled').rename(file)
    for label, extra, expected in (
        ('Unknown names', {'OPACITTY': .3}, 'OPACITTY'),
        ('Unavailable map fields', {'MAP_LEVEL': .3}, 'MAP_LEVEL'),
        ('Non-numeric values', {'OPACITY': True}, 'needs a number'),
        ('Wrong RGB shape', {'BASE_RGB': [1,1]}, 'Unsupported numeric override'),
        ('Invalid opacity', {'OPACITY': 1.1}, 'between 0 and 1'),
        ('Invalid export bounds', {'EXPORT_MINIMUM': 5, 'EXPORT_MAXIMUM': 4}, 'invalid export range'),
        ('Out of range frame', {'FRAME': last+1}, 'Outside interval'),
    ):
        displays.write_display_file(file, dict(values, **extra), overwrite=True)
        reject(label+' are rejected', lambda: displays.compile_files(record, folder), expected)
    displays.write_display_file(file, values, overwrite=True)
    invalid = out/'invalid.txt'
    for label, content, expected in (
        ('Duplicate assignments', 'FRAME = 1\nOPACITY = 0.2\nOPACITY = 0.3\n', 'Repeated parameter'),
        ('Nonfinite values', 'FRAME = 1\nOPACITY = 1e999\n', 'finite'),
        ('Expressions', 'FRAME = 1\nOPACITY = __import__("os").getcwd()\n', 'needs a number'),
    ):
        invalid.write_text(content, encoding='utf-8')
        reject(label+' are rejected', lambda: displays.read_display_file(invalid), expected)
    invalid = out/'invalid.json'
    invalid.write_text('{"FRAME": 1, "OPACITY": 0.2, "OPACITY": 0.3}', encoding='utf-8')
    reject('Duplicate JSON keys are rejected', lambda: displays.read_display_file(invalid), 'Repeated parameter')
    escaped = out/'escaped.txt'
    escaped_values = {'FRAME': 1, 'FITS_FILE': 'C:\\some # folder\\cube=001.fits', 'OPACITY': .12345678901234567}
    displays.write_display_file(escaped, escaped_values)
    check('Quoted paths, hashes, equals and full float precision survive text', displays.read_display_file(escaped)==escaped_values)
    reject('Writer refuses existing files', lambda: displays.write_display_file(escaped, escaped_values), 'exists')

    spec = importlib.util.spec_from_file_location('custom_template', REPO/'FRELLED 6/examples/animate_display.py')
    template = importlib.util.module_from_spec(spec); spec.loader.exec_module(template)
    template.SETUP_ANIMATION = str(package)
    template.DISPLAY_FOLDER = str(out/'template-files')
    template.main()
    compiled, _ = displays.compile_files(record, template.DISPLAY_FOLDER)
    check('Actual template writes usable nonlinear values', all(math.isclose(recipe.evaluate(compiled, f)['volumes'][vid]['display']['opacity'],
          .1+.7*((f-first)/(last-first))**2) for f in range(first, last+1)))
    check('Original GUI recipe bytes and interpolation remain unchanged', package.read_bytes()==original_bytes and
          recipe.read(package)[0]==record)

    custom_package = None
    if '--render' in sys.argv:
        import numpy as np
        from PIL import Image
        project = out/'Project'
        source = record['end']['volumes'][vid]['source']
        config = dict(fits=source, project=str(project), product='ISOSURFACES', image=dict(width=240,height=180),
            start=dict(frame=1, display=dict(opacity=.15), map=dict(minimum=1.,maximum=1.)),
            end=dict(frame=3, display=dict(opacity=.8), map=dict(minimum=1.,maximum=1.)),
            output=dict(path=str(project/'Movies/custom.png'),format='PNG'))
        base = client.prepare(config, project/'Animations/Base')
        baseline_bytes = base.read_bytes()
        baseline, _, _ = recipe.read(base)
        display_folder = displays.export_display_files(base, project/'Animations/InputDisplays')
        for path in display_folder.glob('*.txt'):
            v = displays.read_display_file(path)
            v.update(OPACITY=.1+.7*((v['FRAME']-1)/2)**2,
                     MAP_MINIMUM=float(v['FRAME']+1), MAP_MAXIMUM=float(v['FRAME']+1))
            displays.write_display_file(path, v, overwrite=True)
        custom_package = displays.prepare_display_files(base, display_folder, project/'Animations/Custom')
        custom, _, _ = recipe.read(custom_package)
        check('Display-file preparation retains the GUI package', base.read_bytes()==baseline_bytes)
        check('Prepared package retains readable input snapshots', len(list((custom_package.parent/'DisplayFiles').glob('*.txt')))==3)
        check('Compiled opacity and surface levels equal the input files', all(
            recipe.evaluate(custom, f)['map']['minimum']==f+1 and
            math.isclose(recipe.evaluate(custom, f)['volumes'][custom['end']['active_volume']]['display']['opacity'], .1+.7*((f-1)/2)**2)
            for f in range(1,4)))
        rendered = completed(client.run(custom_package))
        paths = recipe.frame_paths(custom)
        images = [np.asarray(Image.open(p).convert('RGB')).astype(float) for p in paths]
        check('Custom display files render three changing real frames', rendered['frames']==3 and images[0].shape==(180,240,3)
              and np.abs(images[0]-images[-1]).mean()>.1)
        check('Scientific surfaces regenerate for the explicit levels', rendered['regenerations']==3)
        reject('Rendered output still refuses accidental replacement', lambda: client.run(custom_package), 'already exists')
        moved = out/'MovedProject'
        shutil.copytree(project, moved)
        moved_package = moved/'Animations/Custom/animation.json'
        # Editing the external inputs after Prepare cannot change the saved animation.
        first_input = next(display_folder.glob('*.txt'))
        first_input.write_text('intentionally invalid after preparation', encoding='utf-8')
        result = completed(client.run(moved_package, output=dict(path=str(out/'moved.png')), interval=(2,2)))
        check('Copied package renders without rereading the edited input folder', result['frames']==1 and (out/'moved_0002.png').is_file())
        check('Original asset files still exist after import/render/copy', all(Path(p).is_file() for item in baseline['start']['volumes'].values()
              for paths in item['manifest']['projections'].values() for p in paths))
    recipe.write_json(out/'results.json', dict(success=True, checks=checks, input_package=str(package), custom_package=str(custom_package) if custom_package else None))
except BaseException:
    import traceback
    recipe.write_json(out/'results.json', dict(success=False, checks=checks, error=traceback.format_exc()))
    raise
