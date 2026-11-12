"""Run the actual standalone template with one optional particle component."""
import importlib.util
import hashlib
import json
from pathlib import Path
import sys
import traceback

import numpy as np
from astropy.io import fits
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from regression_paths import work_paths
from frelled_animation import client, recipe, display_files

OUT = work_paths.directory('particle-template')
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: ' + label, flush=True)


def template(name):
    spec = importlib.util.spec_from_file_location(name, REPO / 'FRELLED 6/examples/animate_display.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.SETUP_ANIMATION = None
    module.PROJECT_FOLDER = str(OUT / name)
    module.CUSTOM_ANIMATION = str(OUT / name / 'Animations/Custom')
    module.DISPLAY_FOLDER = str(OUT / name / 'display-files')
    module.OUTPUT_FILE = str(OUT / name / 'Movies/frame.png')
    module.START_FRAME, module.END_FRAME = 1, 2
    module.IMAGE_WIDTH, module.IMAGE_HEIGHT = 160, 120
    module.FITS_FILE = None
    return module


def write(module):
    module.main()
    package = module.setup_animation()
    record, _, _ = recipe.read(package)
    compiled, _ = display_files.compile_files(record, module.DISPLAY_FOLDER)
    return package, record, compiled


def render(module, interval=None):
    package = display_files.prepare_display_files(module.setup_animation(), module.DISPLAY_FOLDER,
                                                  module.CUSTOM_ANIMATION)
    job = client.run(package, interval=interval)
    result = job.wait()
    check(Path(module.PROJECT_FOLDER).name + ' renders through the standalone worker', result.get('success'))
    paths = recipe.frame_paths(recipe.read(package)[0], interval=interval)
    for path in paths:
        rgb = np.array(Image.open(path).convert('RGB'))
        check(path.parent.parent.name + '/' + path.name + ' contains visible display pixels',
              np.count_nonzero(rgb.max(axis=2) - rgb.min(axis=2) > 20) > 10)
    return paths


try:
    first = OUT / 'particles_001.txt'
    second = OUT / 'particles_002.txt'
    np.savetxt(first, [[0, 0, 0, -24], [2, 0, 0, -18]], header='x y z MagB')
    np.savetxt(second, [[0, 0, 1, -23], [2, 0, 1, -17], [1, 0, 0, -20]], header='x y z MagB')
    fits_path = OUT / 'particles.fits'
    fits.BinTableHDU.from_columns([fits.Column(name=n, format='D', array=a) for n, a in zip(
        ['x', 'y', 'z', 'SmoothingLength', 'mass', 'temperature'],
        [[0, 2, 0, 2], [0, 0, 0, 0], [0, 0, 1, 1], [.2] * 4, [1, 3, 5, 7], [10, 20, 30, 40]])]
    ).writeto(fits_path, overwrite=True)
    cube = OUT / 'cube.fits'
    fits.PrimaryHDU(np.arange(60, dtype=float).reshape(3, 4, 5)).writeto(cube, overwrite=True)

    plain = template('FITS-only')
    check('Particles remain disabled in the supplied example', plain.PARTICLE_FILE is None and
          not any(k.startswith('PARTICLE_') for k in plain.custom_values(1, 0)))
    plain.FITS_FILE = str(cube)
    package, record, compiled = write(plain)
    check('FITS-only startup creates one volume and no particle component', len(record['end']['volumes']) == 1
          and not record['end']['particles'])
    vid = record['end']['active_volume']
    check('Existing nonlinear FITS opacity example still works', np.isclose(
        recipe.evaluate(compiled, 2)['volumes'][vid]['display']['opacity'], .8))
    original_images = {Path(path).resolve():hashlib.sha256(Path(path).read_bytes()).hexdigest()
                       for paths in record['end']['volumes'][vid]['manifest']['projections'].values()
                       for path in paths}
    check('FITS-only image fixture belongs to its original project', original_images and
          all(path.is_relative_to(Path(plain.PROJECT_FOLDER).resolve()) for path in original_images))

    cloud = template('GPU-sequence')
    cloud.PARTICLE_FILE = str(first)
    cloud.PARTICLE_SETTINGS.update(animation_source='SEQUENCE', opacity=.5, size=.25,
                                   colour=[1, 0, 0], enable_display_controls=True,
                                   opacity_range=[-24, -17], opacity_source='COLUMN_4', opacity_log=True)
    original = cloud.custom_values
    def custom(frame, t, has_fits=True):
        return dict(original(frame, t, has_fits), PARTICLE_OPACITY=.2 + .6 * t,
                    PARTICLE_RGB=[1 - t, 0, t], PARTICLE_SIZE=.2 + .2 * t)
    cloud.custom_values = custom
    package, record, compiled = write(cloud)
    uid = record['end']['active_particle']
    particle = record['end']['particles'][uid]
    check('Particle-only startup creates one component, region and camera without FITS',
          not record['end']['volumes'] and len(record['end']['particles']) == 1 and record['end']['region'])
    check('One-time reader, column and range choices reach the prepared package',
          particle['fixed']['animation_source'] == 'SEQUENCE' and particle['fixed']['opacity_source'] == 'COLUMN_4'
          and particle['fixed']['opacity_log'] and particle['cuts']['display_live_low'] == -24
          and len(particle['sources']) == 2)
    check('Opacity, RGB and size formulas compile for the active particle',
          recipe.evaluate(compiled, 2)['particles'][uid]['colour'] == [0, 0, 1] and
          np.isclose(recipe.evaluate(compiled, 2)['particles'][uid]['opacity'], .8) and
          np.isclose(recipe.evaluate(compiled, 2)['particles'][uid]['size'], .4))
    check('Particle-only defaults do not emit unavailable FITS opacity parameters',
          'OPACITY' not in display_files.read_display_file(Path(cloud.DISPLAY_FOLDER) / 'display_0001.txt'))
    paths = render(cloud)
    check('Animated particle output actually changes between frames',
          not np.array_equal(np.asarray(Image.open(paths[0])), np.asarray(Image.open(paths[1]))))
    marker = Path(package).parent / 'template_setup.json'
    before = marker.read_bytes()
    check('Unchanged setup is reused without replacing its marker', cloud.setup_animation() == package and marker.read_bytes() == before)
    cloud.PARTICLE_SETTINGS['size'] = .7
    try:
        cloud.setup_animation()
    except FileExistsError:
        check('Changed particle settings require a new setup folder', True)
    else:
        raise AssertionError('Changed particle setup was silently reused')

    native = template('Native-single')
    native.PARTICLE_FILE = str(fits_path)
    native.PARTICLE_SETTINGS.update(display_method='NATIVE', particles_per_frame=2,
                                    start_frame=1, end_frame=2, size_source='COLUMN_4', size=2.,
                                    colour=[0, 1, 0])
    _, record, _ = write(native)
    item = next(iter(record['end']['particles'].values()))
    check('Native single-file reader and column radius multiplier are retained',
          item['fixed']['display_method'] == 'NATIVE' and item['fixed']['particles_per_frame'] == 2
          and item['fixed']['end_frame'] == 2 and item['size'] == 2.)
    render(native, (1, 1))

    mixed = template('FITS-SPH')
    mixed.FITS_FILE, mixed.PARTICLE_FILE = str(cube), str(fits_path)
    mixed.PARTICLE_SETTINGS.update(mode='SPH', size_source='COLUMN_4', size=1.,
                                   colour_source='COLUMN_5', colour_scheme='jet', colour_log=True,
                                   enable_display_controls=True, colour_range=[1, 7])
    _, record, _ = write(mixed)
    reused_images = {Path(path).resolve() for volume in record['end']['volumes'].values()
                     for paths in volume['manifest']['projections'].values() for path in paths}
    check('Unattended mixed setup shares original PNG paths without relocating them',
          reused_images == set(original_images))
    check('Borrowed PNG files retain their original contents',
          all(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest
              for path,digest in original_images.items()))
    item = next(iter(record['end']['particles'].values()))
    check('Combined setup retains one FITS volume and one SPH component with column colours',
          len(record['end']['volumes']) == len(record['end']['particles']) == 1
          and item['fixed']['mode'] == 'SPH' and item['fixed']['colour_source'] == 'COLUMN_5'
          and item['fixed']['colour_log'] and item['cuts']['display_colour_high'] == 7)
    render(mixed, (1, 1))

    missing = template('Missing')
    try:
        missing.setup_animation()
    except ValueError as exc:
        check('No direct inputs give an actionable error', 'PARTICLE_FILE' in str(exc))
    else:
        raise AssertionError('Missing sources accepted')
    result = dict(success=True, checks=checks)
except Exception:
    result = dict(success=False, checks=checks, error=traceback.format_exc())
    raise
finally:
    (OUT / 'checks.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
