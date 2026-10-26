"""Exercise both startup modes of the actual custom-animation template.

Run with Blender's ordinary Python and the retained tiny log-interpolation
PACKAGE as argv[1]. Outputs and Blender preferences are isolated via work_paths.
"""
from regression_paths import isolated_job
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from frelled_animation import client, recipe, read_display_file, write_display_file

out = isolated_job('s16-template')
print('OUTPUT: '+str(out), flush=True)
checks = []
packages = []


def check(name, condition):
    assert condition, name
    checks.append(name)
    print('PASS: '+name, flush=True)


def reject(name, function, expected):
    try: function()
    except (ValueError, FileExistsError, FileNotFoundError) as exc:
        check(name, expected in str(exc))
    else: raise AssertionError(name+' accepted invalid settings')


def template():
    spec = importlib.util.spec_from_file_location('animation_template', REPO/'FRELLED 6/examples/animate_display.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The editable example may contain a user's explicit output path. Exercise
    # the default-project branch deliberately, inside this fresh test project.
    module.OUTPUT_FILE = None
    return module


def render(module):
    module.ACTION = 'render'
    try: module.main()
    except SystemExit as exc: check('Template render exits successfully', exc.code == 0)
    else: raise AssertionError('Template render did not report completion')
    package = Path(module.CUSTOM_ANIMATION)/'animation.json'
    packages.append(str(package))
    return recipe.read(package)[0]


try:
    from PIL import Image
    import numpy as np
    baseline, original, root = recipe.read(sys.argv[1])
    source = Path(baseline['start']['volumes'][baseline['start']['active_volume']]['source'])
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original_bytes = original.read_bytes()
    check('Template imports with ordinary Python and no Blender', 'bpy' not in sys.modules)

    # First run needs only a FITS file. It generates its own WholeCube/camera.
    module = template()
    module.SETUP_ANIMATION = None
    module.FITS_FILE = str(source)
    module.PROJECT_FOLDER = str(out/'FITSProject')
    module.CUSTOM_ANIMATION = str(out/'FITSProject/Animations/Custom')
    module.DISPLAY_FOLDER = str(out/'FITSProject/Animations/DisplayFiles')
    module.START_FRAME, module.END_FRAME = 5, 7
    module.IMAGE_WIDTH, module.IMAGE_HEIGHT = 320, 240
    module.OUTPUT_FORMAT = 'JPEG'
    module.INITIAL_DISPLAY = dict(scheme='viridis', log_scale=True)
    module.main()
    setup = Path(module.CUSTOM_ANIMATION+'Setup')/'animation.json'
    generated, _, _ = recipe.read(setup)
    setup_bytes = setup.read_bytes()
    check('FITS-only write saves its own setup and scene', setup.is_file() and (setup.parent/'setup.blend').is_file())
    check('Generated setup owns a WholeCube and managed camera', generated['end']['region_name'].startswith('WholeCube')
          and generated['end']['region'] and generated['end']['camera']['distance'] > 0
          and len(generated['end']['camera']['matrix']) == 4)
    check('Frame bounds and image dimensions come from FITS-only settings', generated['start']['frame']==5 and generated['end']['frame']==7
          and generated['end']['fixed']['image']['width']==320 and generated['end']['fixed']['image']['height']==240)
    vid = generated['end']['active_volume']
    check('Initial display choices reach the generated setup', generated['end']['volumes'][vid]['display']['scheme']=='viridis'
          and generated['end']['volumes'][vid]['display']['log_scale'])
    files = sorted(Path(module.DISPLAY_FOLDER).glob('*.txt'))
    values = [read_display_file(p) for p in files]
    check('Actual template writes nonlinear values at non-default frame numbers', [v['FRAME'] for v in values]==[5,6,7]
          and all(abs(v['OPACITY']-expected)<1e-12 for v,expected in zip(values,[.1,.275,.8])))
    check('None assignments retain initial setup values', all(v['OPACITY_MINIMUM']==generated['end']['volumes'][vid]['display']['live_low'] for v in values))
    original_prepare = module.prepare
    def unexpected_prepare(*args, **kwargs): raise AssertionError('An unchanged setup was unnecessarily prepared again')
    module.prepare = unexpected_prepare
    check('Unchanged FITS setup is reused without launching preparation', module.setup_animation()==setup)
    reject('Existing display files are protected before any preparation', module.main, 'already exists')
    module.IMAGE_WIDTH += 1
    reject('Changed startup settings cannot silently reuse the setup', module.setup_animation, 'settings/FITS input have changed')
    module.IMAGE_WIDTH -= 1
    marker = setup.parent/'template_setup.json'
    marker_bytes = marker.read_bytes()
    signature = json.loads(marker_bytes)
    signature['source']['mtime_ns'] -= 1
    recipe.write_json(marker, signature)
    reject('Changed source identity cannot silently reuse the setup', module.setup_animation, 'settings/FITS input have changed')
    marker.write_bytes(marker_bytes)
    module.prepare = original_prepare
    custom = render(module)
    paths = recipe.frame_paths(custom)
    images = [np.asarray(Image.open(p).convert('RGB')).astype(float) for p in paths]
    check('FITS-only rendering produces changing JPEG frames with the default output location', all(p.is_file() and p.suffix=='.jpg' for p in paths)
          and images[0].shape==(240,320,3) and np.abs(images[0]-images[-1]).mean()>.1
          and all(p.parent==Path(module.PROJECT_FOLDER)/'Movies' for p in paths))
    check('Generated setup remains identical after custom preparation/rendering', setup.read_bytes()==setup_bytes)

    # Direct render of independently written JSON files, without any prior write run.
    direct = template()
    direct.SETUP_ANIMATION = None
    direct.FITS_FILE = str(source)
    direct.PROJECT_FOLDER = str(out/'DirectProject')
    direct.CUSTOM_ANIMATION = str(out/'DirectProject/Animations/Custom')
    direct.DISPLAY_FOLDER = str(out/'DirectProject/Animations/OwnFiles')
    direct.START_FRAME, direct.END_FRAME = 1, 2
    direct.VIEW_MODE, direct.SLICE_PROJECTION = '2D', 'XZ'
    direct.IMAGE_WIDTH, direct.IMAGE_HEIGHT = 320, 240
    direct.MAP_TYPE = 'FLUX'
    direct.INITIAL_MAP = dict(minimum=0., maximum=10., image_palette='hot')
    direct.INITIAL_CAMERA = dict(projection='ORTHO', altitude=15., azimuth=20.)
    direct.OUTPUT_FILE = str(out/'direct.png')
    for frame in (1,2):
        write_display_file(Path(direct.DISPLAY_FOLDER)/f'any-name-{frame}.json', dict(FRAME=frame,OPACITY=.15*frame,SLICE=frame))
    record = render(direct)
    check('Direct render bootstraps FITS without a write action', (Path(direct.CUSTOM_ANIMATION+'Setup')/'setup.blend').is_file()
          and all(p.is_file() for p in recipe.frame_paths(record)))
    check('FITS-only setup supports 2D projection and independently supplied slices', record['end']['mode']=='2D' and record['end']['projection']=='XZ'
          and [recipe.evaluate(record,f)['slice'] for f in (1,2)]==[1,2])
    check('Initial map family and fixed map choices reach rendering', record['end']['product']=='FLUX'
          and recipe.evaluate(record,1)['map']['image_palette']=='hot')
    check('Initial camera values retain automatic centring', record['end']['camera']['altitude']==15.
          and record['end']['camera']['azimuth']==20. and any(abs(record['end']['camera']['target_'+a])>0 for a in 'xyz'))
    check('Direct render consumes the supplied numeric values', all(abs(recipe.evaluate(record,f)['volumes'][record['end']['active_volume']]['display']['opacity']-.15*f)<1e-12 for f in (1,2)))

    # Existing prepared-animation route. Work only on a separate project copy.
    copied = out/'PreparedProject'
    shutil.copytree(root, copied)
    copied_package = copied/original.relative_to(root)
    raw = json.loads(copied_package.read_text())
    raw['output']['path'] = '@project/Movies/prepared-template.png'
    recipe.write_json(copied_package, raw)
    saved = template()
    saved.SETUP_ANIMATION = str(copied_package)
    saved.CUSTOM_ANIMATION = str(copied/'Animations/SavedTemplate')
    saved.DISPLAY_FOLDER = str(copied/'Animations/SavedDisplayFiles')
    saved.FITS_FILE = 'unused invalid FITS path'
    saved.PROJECT_FOLDER = 'unused invalid project path'
    saved.OUTPUT_FORMAT = 'unused invalid format'
    saved.prepare = unexpected_prepare
    saved.main()
    record = render(saved)
    check('Prepared-animation route ignores all FITS-only startup settings', all(p.is_file() for p in recipe.frame_paths(record))
          and not Path(saved.CUSTOM_ANIMATION+'Setup').exists())
    check('Original input FITS and source package remain untouched', hashlib.sha256(source.read_bytes()).hexdigest()==source_hash and original.read_bytes()==original_bytes)

    # Failure paths do not need Blender.
    invalid = template()
    invalid.SETUP_ANIMATION = None
    invalid.FITS_FILE = str(source)
    invalid.PROJECT_FOLDER = str(out/'InvalidProject')
    invalid.CUSTOM_ANIMATION = str(out/'OutsideAnimations')
    reject('Automatic setup requires a package inside the chosen project', invalid.setup_animation, 'inside PROJECT_FOLDER/Animations')
    invalid.CUSTOM_ANIMATION = str(out/'InvalidProject/Animations/Custom')
    invalid.INITIAL_MAP = dict(minimum=1.)
    reject('Map parameters require a selected map family', invalid.setup_animation, 'Choose MAP_TYPE')
    invalid.INITIAL_MAP = {}
    invalid.OUTPUT_FORMAT = 'EPS'
    reject('Unsupported output format is rejected before preparation', invalid.setup_animation, 'OUTPUT_FORMAT')
    invalid.OUTPUT_FORMAT = 'PNG'
    foreign = Path(invalid.CUSTOM_ANIMATION+'Setup')
    foreign.mkdir(parents=True)
    reject('An unrelated or incomplete setup folder is protected', invalid.setup_animation, 'incomplete')
    recipe.write_json(out/'results.json', dict(success=True, checks=checks, packages=packages, input_package=str(original)))
except BaseException:
    import traceback
    recipe.write_json(out/'results.json', dict(success=False, checks=checks, error=traceback.format_exc()))
    raise
