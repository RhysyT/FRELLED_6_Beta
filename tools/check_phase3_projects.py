"""Actual worker, project ownership, Save As and cache-deletion integration checks.

Run inside Blender with an existing isolated BLENDER_USER_CONFIG and
FRELLED_CHECK_DIR outside the checkout. Only that new named run is modified.
"""
from regression_paths import input_fits as check_input
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import bpy
import numpy as np
from astropy.io import fits
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
ROOT = REPO/'FRELLED 6'
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
BASE.mkdir(parents=True, exist_ok=True)
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(ROOT))
import viewer
from viewer import asset_store, cache, project_folder, project_assets, saving, jobs, modes, volumes

checks = []
launches = []
original_launch = jobs.launch
def launch(job, request, phase):
    launches.append(phase)
    return original_launch(job, request, phase)
jobs.launch = launch


def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)


def fresh():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'), use_scripts=False)
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
    bpy.context.preferences.use_preferences_save = False
    return bpy.context.scene


def load(scene, source, *, action='reload', maximum=1., sparse=0):
    if action != 'add':
        scene.frelled.filepath = str(source)
    scene.frelled.data_min = 0
    scene.frelled.data_max = maximum
    scene.frelled.log_scale = False
    scene.frelled.sparse_factor = sparse
    jobs.start_job(scene, 'export', volume_action=action, source=str(source))
    deadline = time.monotonic()+120
    while jobs.active and time.monotonic()<deadline:
        jobs.poll_job()
        time.sleep(.005)
    assert not jobs.active, 'Worker timed out'
    assert scene.get('frelled_dataset') and not scene.frelled.status.startswith(('Operation failed','Cancelled')), scene.frelled.status


def image_hashes(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob('*.png')}


def remove(path):
    path = Path(path).resolve()
    assert path.is_relative_to(BASE) and path != BASE
    if path.exists():
        shutil.rmtree(path)


inputs = BASE/'Inputs'
inputs.mkdir(exist_ok=True)
data = np.linspace(0, 1, 5*8*11, dtype=np.float32).reshape(5,8,11)
first, second = inputs/'first.fits', inputs/'second.fits'
fits.PrimaryHDU(data).writeto(first)
fits.PrimaryHDU(data[::-1].copy()).writeto(second)
scene = fresh()
try:
    project_folder.set_directory(scene,str(REPO/'not-a-project'))
except ValueError:
    pass
else:
    raise AssertionError('Project accepted inside the maintained checkout')
check('Choosing a project cannot generate assets inside the checkout',not (REPO/'not-a-project').exists())
load(scene, first)
a = project_folder.directory(scene)
check('Loading without a selected folder creates an external disposable project', a.is_relative_to(BASE/'Scratch/Projects'))
manifest = modes.manifest(scene)
check('A completed export publishes project-owned assets', all(Path(p).is_relative_to(a/'Assets') for paths in manifest['projections'].values() for p in paths))
from viewer.fits_data import scale_cube
encoded = scale_cube(data, 0, 1, False)
for axis, paths in manifest['projections'].items():
    for index, path in zip(manifest['indices'][axis], paths):
        plane = {'XY': lambda: encoded[index,:,:], 'XZ': lambda: encoded[:,index,:], 'ZY': lambda: encoded[:,:,index]}[axis]()
        with Image.open(path) as image:
            assert np.array_equal(np.asarray(image), np.flipud(plane))
check('Real exporter PNG values retain the expected scientific encoding', True)
original_hashes = image_hashes(a)

scene = fresh()
b = BASE/'Scratch/Project B'
project_folder.set_directory(scene, str(b))
count = len(launches)
load(scene, first)
check('Another project reuses the export without running the exporter', len(launches)==count)
check('Reused images belong to the receiving project', all(Path(p).is_relative_to(b/'Assets') for paths in modes.manifest(scene)['projections'].values() for p in paths))
check('Copied export PNGs are byte-identical', sorted(image_hashes(a).values())==sorted(image_hashes(b).values()))
remove(a)
remove(BASE/'Scratch/Export index')
count = len(launches)
load(scene, first)
check('Current project reuse survives deletion of source project and index', len(launches)==count)
check('Local assets rebuild the expendable index', bool(list((BASE/'Scratch/Export index').glob('*.json'))))
load(scene, first, maximum=2.)
check('Changed export settings create a new immutable bundle', len(list((b/'Assets/Cubes').glob('*/bundle.json')))==2)
check('Earlier exports remain unchanged', all(hashlib.sha256((b/path).read_bytes()).hexdigest()==digest for path,digest in original_hashes.items()))
load(scene, second, action='add', maximum=2.)
check('Multi-volume data retains project-owned exports', len(volumes.entries(scene))==2)

# Permanent scientific products and catalogue session dependencies travel too.
(b/'Regions').mkdir()
(b/'Regions/history.json').write_text('{"retained": true}\n')
(b/'Mbspect/region/Results').mkdir(parents=True)
(b/'Mbspect/region/Results/spectrum.txt').write_text('1 2 3\n')
scene.frelled_spectrum.directory = str(b/'Mbspect/region')
Image.fromarray(np.zeros((8,8),dtype=np.uint8)).save(b/'standalone-spectrum.png')
row=scene.frelled_spectrum.results.add()
row.name='Retained spectrum'; row.status='complete'
row.details=json.dumps(dict(directory=str(b/'Mbspect/region'),plot=str(b/'standalone-spectrum.png')))
request_file = BASE/'spectrum-request.json'
real = check_input('AGESM33_Smaller.fits')
request_file.write_text(json.dumps(dict(source=str(real),position=[30.,30.],widths=[1,1],measure=True)))
python = Path(bpy.app.binary_path).parent/f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
result = subprocess.run([str(python),str(ROOT/'viewer/spectrum_worker.py'),'--request',str(request_file),
                         '--output',str(b/'Mbspect/actual'),'--save-mode','quick','--name','Actual M33'],capture_output=True,text=True,timeout=60)
(BASE/'spectrum-worker.log').write_text(result.stdout+result.stderr)
spectrum_relative = Path('Mbspect/actual/Mbspect/Actual M33_mbspect.txt')
check('A real Quick Mbspect worker writes inside the selected project', result.returncode==0 and (b/spectrum_relative).is_file())
external_table = BASE/'Scratch/Old catalogue'
external_table.mkdir()
(external_table/'manifest.json').write_text('{"provider":"VIZIER","table":"test","columns":[]}')
(external_table/'table.vot').write_text('<VOTABLE/>')
session = scene.frelled_catalogues.sessions.add()
session.manifest = str(external_table/'manifest.json')
session.result_id = 'storage-fixture'
keep = BASE/'Kept project'
saved = keep/'viewer.blend'
result = bpy.ops.frelled.save_project_as('EXEC_DEFAULT', filepath=str(saved))
check('Project Save As completes through the user-facing operator', result=={'FINISHED'} and saved.is_file())
check('Save As copies region history and spectral products', (keep/'Regions/history.json').read_text()=='{"retained": true}\n' and (keep/'Mbspect/region/Results/spectrum.txt').is_file())
check('Real Mbspect output is retained byte-for-byte by Save As', (keep/spectrum_relative).read_bytes()==(b/spectrum_relative).read_bytes())
check('Saved query session files are project-owned', Path(scene.frelled_catalogues.sessions[0].manifest).is_relative_to(keep/'Assets') and Path(scene.frelled_catalogues.sessions[0].manifest).with_name('table.vot').is_file())
check('Trusted reopen launcher accompanies the saved viewer', (keep/'Open_viewer.cmd').is_file())
check('Source project is preserved by Save As', bool(list((b/'Assets/Cubes').glob('*/bundle.json'))))

# Save Copy must not switch ownership or paths in the live source viewer.
source_path = bpy.data.filepath
source_project = project_folder.directory(scene)
copy_path = BASE/'Saved copy/copy.blend'
result = bpy.ops.frelled.save_project_as('EXEC_DEFAULT', filepath=str(copy_path), copy=True)
check('Save Copy preserves the live project and filename', result=={'FINISHED'} and bpy.data.filepath==source_path and project_folder.directory(scene)==source_project)
check('Save Copy creates independent assets', bool(list((copy_path.parent/'Assets/Cubes').glob('*/bundle.json'))))

# Remove the entire disposable working tree, then open the kept viewer afresh.
fresh()
remove(BASE/'Scratch')
bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
scene = bpy.context.scene
check('Kept project reopens after deleting the whole disposable directory', len(volumes.entries(scene))==2)
check('Reopened image files resolve inside the kept project', all(Path(image.filepath).is_file() and Path(image.filepath).is_relative_to(keep/'Assets') for image in project_assets.owned_images() if not image.packed_file))
check('Reopened manifests point to retained files', all(Path(path).is_file() for item in volumes.entries(scene) for paths in item['manifest']['projections'].values() for path in paths))
for image in project_assets.owned_images():
    if not image.packed_file:
        assert len(image.pixels)>0
        image.buffers_free()
check('Reopened scalar textures decode after cache deletion', True)

# Move the entire project while the previous location is no longer available.
fresh()
moved = BASE/'Moved project'
for attempt in range(50):
    try:
        keep.rename(moved)
        break
    except PermissionError:
        if attempt == 49:
            raise
        time.sleep(.1) # Allow Windows image/virus-scanner handles to be released.
bpy.ops.wm.open_mainfile(filepath=str(moved/'viewer.blend'), use_scripts=False)
scene = bpy.context.scene
check('Moving a project rebases its saved asset references', project_folder.directory(scene)==moved and all(Path(path).is_relative_to(moved) and Path(path).is_file() for item in volumes.entries(scene) for paths in item['manifest']['projections'].values() for path in paths))
check('Moved catalogue and spectral paths follow the project', Path(scene.frelled_catalogues.sessions[0].manifest).is_relative_to(moved) and Path(scene.frelled_spectrum.directory).is_relative_to(moved))
saved_result=json.loads(scene.frelled_spectrum.results[0].details)
check('Nested saved spectral records and standalone plots follow project moves', Path(saved_result['directory']).is_relative_to(moved) and Path(saved_result['plot']).is_relative_to(moved) and Path(saved_result['plot']).is_file())
count = len(launches)
load(scene, first, maximum=2.)
check('Moved project discovers its own bundles without the old index', len(launches)==count)

collision = BASE/'Collision'
(collision/'Regions').mkdir(parents=True)
(collision/'Regions/history.json').write_text('Do not replace this file.')
original_project=project_folder.directory(scene)
original_filename=bpy.data.filepath
try:
    saving.save_project(str(collision/'viewer.blend'))
except ValueError:
    pass
else:
    raise AssertionError('Conflicting project files were overwritten')
check('Save failure preserves the original live project and filename', project_folder.directory(scene)==original_project and bpy.data.filepath==original_filename)
check('Save failure preserves conflicting user files', (collision/'Regions/history.json').read_text()=='Do not replace this file.')
assert saving.save_project(bpy.data.filepath)=={'FINISHED'}
before_increment=bpy.data.filepath
result=bpy.ops.frelled.save('EXEC_DEFAULT',incremental=True)
check('Native incremental saving keeps project assets available', result=={'FINISHED'} and bpy.data.filepath!=before_increment and Path(bpy.data.filepath).parent==original_project and all(Path(path).is_file() for item in volumes.entries(scene) for paths in item['manifest']['projections'].values() for path in paths))
check('Incremental viewers receive trusted reopen launchers', Path(bpy.data.filepath).with_name('Open_'+Path(bpy.data.filepath).stem+'.cmd').is_file())

# A real supplied cube exercises independent dimensions and sparse coverage.
scene = fresh()
load(scene, real, maximum=.1, sparse=3)
check('Supplied M33 cube loads into an external project with sparse coverage', scene.get('frelled_dataset') is not None)

report = dict(success=True, checks=checks, count=len(checks), launched_phases=launches,
              retained_viewer=str(moved/'viewer.blend'), limits='Background storage/worker checks. GUI reviewed separately.')
(BASE/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print('PHASE3_PROJECT_CHECKS_OK: '+str(len(checks)), flush=True)
