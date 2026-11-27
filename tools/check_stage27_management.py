"""Real-worker and Blender save/reopen integration for shared image management."""
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'tools'))
import viewer
from viewer import jobs, saving, project_folder, shared_images, project_management, image_repository, modes, geometry, image_recovery, operations

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def fresh(path=None):
    bpy.ops.wm.open_mainfile(filepath=str(path or REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
    bpy.context.preferences.use_preferences_save = False
    return bpy.context.scene

def load(scene, source, reuse_location=None):
    scene.frelled.filepath = str(source)
    scene.frelled.data_min, scene.frelled.data_max = 0., 1.
    scene.frelled.log_scale = False
    jobs.start_job(scene, 'export', reuse_location=reuse_location)
    deadline = time.monotonic()+120
    while jobs.active and time.monotonic()<deadline:
        jobs.poll_job()
        time.sleep(.01)
    assert not jobs.active and scene.get('frelled_dataset'), scene.frelled.status
    assert not scene.frelled.status.startswith('Operation failed'), scene.frelled.status

source = BASE/'tiny.fits'
fits.PrimaryHDU(np.linspace(0,1,5*8*11,dtype=np.float32).reshape(5,8,11)).writeto(source)
scene = fresh()
load(scene, source)
refs = shared_images.references(scene)
check('Casual loading leaves project undeclared', not scene.frelled_project.directory)
saving.suggested_path(scene)
check('Opening a save browser does not declare a project or move images', not scene.frelled_project.directory and all(Path(r['directory']).parent == image_repository.root() for r in refs.values()))
check('Casual images live centrally', bool(refs) and all(Path(r['directory']).parent == image_repository.root() for r in refs.values()))
identifier = next(iter(refs))
png_count = len(list(BASE.rglob('*.png')))
project_folder.set_directory(scene, str(BASE/'A'))
shared_images.adopt_central(scene, BASE/'A')
check('Explicit adoption moves central images without duplicates', len(list(BASE.rglob('*.png'))) == png_count and Path(shared_images.references(scene)[identifier]['directory']).parent == BASE/'A/Assets/Cubes')
saving.save_project(str(BASE/'A/a.blend'))
check('Saved dependency is recorded as unpacked', image_repository.users(identifier)[0]['packed'] == 0)
scene = fresh()
project_folder.set_directory(scene, str(BASE/'B'))
load(scene, source)
check('Second project reuses images in first project', len(list(BASE.rglob('*.png'))) == png_count and not list((BASE/'B').rglob('*.png')))
saving.save_project(str(BASE/'B/b.blend'))
check('Both saved viewers registered', len(image_repository.users(identifier)) == 2)
saving.save_project(str(BASE/'C/c.blend'), copy=True)
check('Save Copy shares PNGs and restores live project', len(list(BASE.rglob('*.png'))) == png_count and Path(scene.frelled_project.directory) == BASE/'B')
saving.save_project(str(BASE/'D/d.blend'))
check('Save As shares PNGs and changes live project', len(list(BASE.rglob('*.png'))) == png_count and Path(scene.frelled_project.directory) == BASE/'D')
scene = fresh(BASE/'A/a.blend')
shared_images.move_to_central(scene)
check('Move back centrally retains one PNG set', len(list(BASE.rglob('*.png'))) == png_count and Path(image_repository.locations()[identifier]).parent == image_repository.root())
scene = fresh(BASE/'B/b.blend')
shared_images.resolve(scene)
check('Previously saved viewer follows relocated images', not json.loads(scene['frelled_missing_image_sets']) and all(shared_images.available(p) for m in shared_images.manifests(scene) for paths in m['projections'].values() for p in paths))
directory = Path(image_repository.locations()[identifier])
external = directory.with_name(directory.name + '-externally-moved')
directory.rename(external)
check('External move is reported as missing before locate', shared_images.resolve(scene) == [identifier])
shared_images.locate(scene, identifier, external)
check('Locate validates and repairs an externally moved set', not shared_images.resolve(scene))
shared_images.pack(scene)
count, total = shared_images.packing_state(scene)
check('Packing covers every referenced slice', count == total and total > 0)
saving.save_project(str(BASE/'B/packed.blend'))
check('Packing protection registered only after save', any(u['packed'] and u['path'].endswith('packed.blend') for u in image_repository.users(identifier)))
directory = Path(image_repository.locations()[identifier])
image_repository.delete(directory, directory.parent, image_repository.users(identifier), identifier)
scene = fresh(BASE/'B/packed.blend')
source.rename(BASE/'tiny-held.fits')
check('Packed viewer resolves without external PNGs or original FITS', not shared_images.resolve(scene))
for manifest in shared_images.manifests(scene):
    for paths in manifest['projections'].values():
        for path in paths:
            image = geometry.dataset_image(scene['frelled_dataset'], path)
            assert image.packed_file and image.size[0] > 0
check('On-demand slice access uses packed data', True)
for target in ('2D', '3D'):
    modes.request_mode(scene, target)
    while modes.active_build:
        modes.poll()
    assert modes.current(scene) == target, scene.frelled.status
    if target == '2D':
        for projection in ('XY', 'XZ', 'ZY'):
            modes.project(scene, projection, False)
            for frame in (1, 3, 5):
                scene.frame_set(frame)
                modes.sync_slice(scene)
                assert not scene.get('frelled_slice_error'), scene.get('frelled_slice_error')
check('Packed viewer switches display modes and projection frames without PNGs', True)
old_users = image_repository.users(identifier)
try:
    with patch.object(saving, 'prepare_images', side_effect=OSError('Simulated save failure')):
        saving.save_project(str(BASE/'FailedSave/fail.blend'))
except OSError:
    pass
else:
    raise AssertionError('Save failure was not propagated')
check('Failed save does not register packed protection for destination', image_repository.users(identifier) == old_users)
check('Failed save restores the live project', Path(scene.frelled_project.directory) == BASE/'B')
(BASE/'tiny-held.fits').rename(source)
scene = fresh(BASE/'D/d.blend')
missing = shared_images.resolve(scene)
check('Unpacked viewer reports deleted image set', missing == [identifier])
image_recovery.start(scene, identifier, '', central=True)
check('Regeneration disables FRELLED controls but retains its cancel action', operations.busy() and operations.cancellation('frelled.cancel_image_recovery', {}))
image_recovery.cancel()
check('Cancelling regeneration releases the interface busy state', not operations.busy())
check('Cancelled recovery retains missing state and source data', shared_images.resolve(scene) == [identifier] and source.exists())
image_recovery.start(scene, identifier, '', central=True)
deadline = time.monotonic()+120
while image_recovery.active and image_recovery.active['process'].poll() is None and time.monotonic()<deadline:
    time.sleep(.01)
with patch.object(image_recovery, 'finish', side_effect=ValueError('Simulated recovery failure')):
    image_recovery.poll()
check('Failed regeneration releases busy state and retains missing references', not operations.busy() and shared_images.resolve(scene) == [identifier] and scene.frelled_management.status == 'Recovery failed: Simulated recovery failure')
image_recovery.start(scene, identifier, '', central=True)
deadline = time.monotonic()+120
while image_recovery.active and time.monotonic()<deadline:
    image_recovery.poll()
    time.sleep(.01)
check('Confirmed recovery regenerates missing set', not shared_images.resolve(scene))
check('Completed regeneration releases the interface busy state', not operations.busy())
check('Recovery retains FITS source', source.exists())
with image_repository.database() as con:
    con.execute('DELETE FROM bundles')
check('Registry loss repaired from valid saved location', not shared_images.resolve(scene) and identifier in image_repository.locations())
directory = Path(image_repository.locations()[identifier])
image_repository.delete(directory, directory.parent, image_repository.users(identifier), identifier)
shared_images.resolve(scene)
with fits.open(source, mode='update') as hdus:
    hdus[0].data *= .5
# Windows memory-mapped writes need not advance the directory timestamp immediately.
stat = source.stat()
os.utime(source, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
try:
    image_recovery.start(scene, identifier, '', central=True)
except ValueError:
    check('Changed FITS source requires explicit confirmation', True)
else:
    raise AssertionError('Changed source accepted silently')
image_recovery.start(scene, identifier, '', central=True, accept_changed=True)
deadline = time.monotonic()+120
while image_recovery.active and time.monotonic()<deadline:
    image_recovery.poll()
    time.sleep(.01)
check('Confirmed changed source gets a new export identity', not shared_images.resolve(scene) and identifier not in shared_images.references(scene))
identifier = next(iter(shared_images.references(scene)))
saving.save_project(str(BASE/'Recovered/viewer.blend'))
check('Management tab and panel registered', viewer.project_management.FRELLED_PT_project_management.bl_category == 'FITS Management')
bpy.ops.frelled.storage_warning('EXEC_DEFAULT', suppress=True)
check('Warning suppression shares state with safety Apply', not scene.frelled_management.warning_enabled)
scene.frelled_management.warning_enabled = True
scene.frelled_management.warning_mb = 700
check('Warning re-enabling and threshold are global', image_repository.settings()['enabled'] and image_repository.settings()['limit_mb'] == 700)
scene.frelled_management.warning_mb = 500
check('Background execution does not count as an interactive opening', image_repository.settings()['openings'] == 0)
from regression_paths import input_fits
m33 = input_fits('AGESM33_Smaller.fits')
scene = fresh()
scene.frelled.sparse_factor = 10
load(scene, m33)
check('Supplied M33 loads through shared storage with sparse coverage', bool(scene.get('frelled_dataset')) and not scene.frelled_project.directory)
shared_images.pack(scene)
check('M33 referenced slices can be packed', shared_images.packing_state(scene)[0] == shared_images.packing_state(scene)[1])

# Refinement: both conventional directory fields perform the real operation.
scene = fresh()
paths = bpy.context.window_manager.frelled_management_paths
paths.project = str(BASE/'Blank project')
project_management.apply_path_changes()
blank_saved = Path(bpy.data.filepath)
check('Project path field saves an empty viewer in the selected folder', blank_saved.parent == BASE/'Blank project' and blank_saved.is_file())
scene = fresh()
definition_source = BASE/'definition.fits'
fits.PrimaryHDU(np.linspace(0,1,5*8*11,dtype=np.float32).reshape(5,8,11)).writeto(definition_source)
load(scene, definition_source)
identifier = next(iter(shared_images.references(scene)))
paths.project = str(BASE/'Defined project')
project_management.apply_path_changes()
saved = Path(bpy.data.filepath)
check('Project field saves a populated viewer without implicitly moving central images', saved.is_file() and saved.parent == BASE/'Defined project' and Path(shared_images.references(scene)[identifier]['directory']).parent == image_repository.root())
bpy.ops.frelled.manage_images(action='ADOPT')
check('Automatic save records the saved viewer dependency', any(Path(u['path']) == saved for u in image_repository.users(identifier)))
scene = fresh(saved)
check('Automatically saved viewer reopens with available images and folder', project_folder.directory(scene) == saved.parent and not shared_images.resolve(scene))
collision = BASE/'Collision'/saved.name
collision.parent.mkdir()
collision.write_bytes(b'existing unrelated viewer')
created = project_folder.define_and_save(scene, str(collision.parent))
check('Defining a folder preserves an existing viewer on filename collision', collision.read_bytes() == b'existing unrelated viewer' and created != collision and created.is_file())
old_root = project_folder.directory(scene)
try:
    with patch.object(saving, 'prepare_images', side_effect=OSError('Simulated automatic save failure')):
        project_folder.define_and_save(scene, str(BASE/'Failed definition'))
except OSError:
    pass
else:
    raise AssertionError('Automatic save failure was not propagated')
check('Failed automatic save restores the previous project and image availability', project_folder.directory(scene) == old_root and not shared_images.resolve(scene))
old_repository = image_repository.root()
locations = image_repository.locations()
availability = {p: Path(p).is_dir() for p in locations.values()}
users = image_repository.users(identifier)
paths.central = str(BASE/'Alternative repository')
project_management.apply_path_changes()
check('Central field selects and persists a new repository', image_repository.root() == BASE/'Alternative repository' and image_repository.settings()['repository'] == str(BASE/'Alternative repository'))
check('Repository selection retains shared locations and dependency records without moving PNGs', image_repository.locations() == locations and image_repository.users(identifier) == users and all(Path(p).is_dir() == exists for p, exists in availability.items()))
relocated = image_repository.relocate(Path(locations[identifier]), image_repository.root())
paths.central = str(old_repository)
project_management.apply_path_changes()
check('Switching back to a previously used repository retains newer image locations', Path(image_repository.locations()[identifier]) == relocated and not shared_images.resolve(scene))
check('Warning slider soft maximum is ten decimal GB', scene.frelled_management.bl_rna.properties['warning_mb'].soft_max == 10_000)
original_inspect = image_repository.inspect
try:
    image_repository.inspect = lambda parent: iter([{'error': 'Deliberate inspection failure'}])
    project_management.begin_scan(scene, 'CENTRAL', show_browser=False)
    while scene.frelled_management.scanning:
        project_management.scan_tick()
        time.sleep(.01)
    check('Inspection errors remain visible after scanning completes', scene.frelled_management.status == 'Deliberate inspection failure')
    image_repository.inspect = lambda parent: iter([])
    project_management.begin_scan(scene, 'CENTRAL', show_browser=False)
    while scene.frelled_management.scanning:
        project_management.scan_tick()
        time.sleep(.01)
    check('Successful inspection omits routine set and error counts', not scene.frelled_management.status)
finally:
    image_repository.inspect = original_inspect

# Explicit two-way movement after defining a folder before loading a reused set.
move_source = BASE/'management-moves.fits'
fits.PrimaryHDU(np.linspace(0,1,5*8*11,dtype=np.float32).reshape(5,8,11)).writeto(move_source)
scene = fresh()
load(scene, move_source)
move_id = next(iter(shared_images.references(scene)))
scene = fresh()
project_folder.define_and_save(scene, str(BASE/'Move controls'))
load(scene, move_source)
check('Reusing central images after declaring a project offers Move to project', project_management.main_move_action(scene) == 'ADOPT' and Path(shared_images.references(scene)[move_id]['directory']).parent == image_repository.root())
png_count = len(list(BASE.rglob('*.png')))
check('Main Move to project completes', bpy.ops.frelled.manage_images(action='ADOPT') == {'FINISHED'})
check('Main move adopts required images without duplication and toggles its action', Path(shared_images.references(scene)[move_id]['directory']).parent == project_folder.directory(scene)/'Assets/Cubes' and len(list(BASE.rglob('*.png'))) == png_count and project_management.main_move_action(scene) == 'MOVE')
saving.save_project(bpy.data.filepath)
bpy.ops.frelled.manage_images(action='MOVE')
check('Centralising toggles the main button back to Move to project', project_management.main_move_action(scene) == 'ADOPT' and not shared_images.resolve(scene))

def inspect_sync(location):
    project_management.begin_scan(scene, location, show_browser=False)
    deadline = time.monotonic()+30
    while scene.frelled_management.scanning and time.monotonic() < deadline:
        project_management.scan_tick()
        time.sleep(.01)
    assert not scene.frelled_management.scanning

inspect_sync('CENTRAL')
p = scene.frelled_management
unused = next(row for row in p.rows if row.identifier != move_id)
unused_id, unused_directory = unused.identifier, unused.directory
for row in p.rows:
    row.selected = row.identifier == move_id
bpy.ops.frelled.manage_images(action='ADOPT', selection=True)
check('Central inspector moves only checked sets and preserves other central sets', Path(shared_images.references(scene)[move_id]['directory']).parent == project_folder.directory(scene)/'Assets/Cubes' and Path(unused_directory).is_dir())
inspect_sync('CENTRAL')
for row in p.rows:
    row.selected = row.identifier == unused_id
from types import SimpleNamespace
dialog = SimpleNamespace(action='ADOPT', selection=True, report=lambda *args: None)
dialog_context = SimpleNamespace(scene=scene, window_manager=SimpleNamespace(invoke_props_dialog=lambda *args, **kwargs: {'RUNNING_MODAL'}))
result = project_management.FRELLED_OT_manage_images.invoke(dialog, dialog_context, None)
check('Selecting unused central images raises a confirmation warning before mutation', result == {'RUNNING_MODAL'} and bool(dialog.unrelated) and Path(unused_directory).is_dir() and json.loads(dialog.payload)[0]['id'] == unused_id)
check('Confirmed unused sets can be moved into the project', project_management.FRELLED_OT_manage_images.execute(dialog, bpy.context) == {'FINISHED'} and Path(image_repository.locations()[unused_id]).parent == project_folder.directory(scene)/'Assets/Cubes')
inspect_sync('PROJECT')
for row in p.rows:
    row.selected = False
try:
    bpy.ops.frelled.manage_images(action='MOVE', selection=True)
except RuntimeError:
    pass
check('Project inspector refuses a move without checked sets', Path(image_repository.locations()[unused_id]).parent == project_folder.directory(scene)/'Assets/Cubes' and Path(image_repository.locations()[move_id]).parent == project_folder.directory(scene)/'Assets/Cubes')
for row in p.rows:
    row.selected = row.identifier == unused_id
central_dialog = SimpleNamespace(action='MOVE', selection=True, report=lambda *args: None)
result = project_management.FRELLED_OT_manage_images.invoke(central_dialog, dialog_context, None)
check('Project inspector confirmation captures only checked sets', result == {'RUNNING_MODAL'} and [row['id'] for row in json.loads(central_dialog.payload)] == [unused_id])
for row in p.rows:
    row.selected = row.identifier == move_id
check('Project inspector moves the confirmed selection and retains unchecked local images', project_management.FRELLED_OT_manage_images.execute(central_dialog, bpy.context) == {'FINISHED'} and Path(image_repository.locations()[unused_id]).parent == image_repository.root() and Path(image_repository.locations()[move_id]).parent == project_folder.directory(scene)/'Assets/Cubes' and not shared_images.resolve(scene))
try:
    shared_images.move_to_central(scene, [dict(id='changed identity', directory=image_repository.locations()[move_id])])
except ValueError:
    check('Selected centralisation refuses a changed image-set identity', Path(image_repository.locations()[move_id]).parent == project_folder.directory(scene)/'Assets/Cubes')
else:
    raise AssertionError('Changed centralisation identity accepted')
bpy.ops.frelled.manage_images(action='MOVE')
check('Main Centralise data moves remaining local sets regardless of inspector selection', Path(image_repository.locations()[unused_id]).parent == image_repository.root() and Path(image_repository.locations()[move_id]).parent == image_repository.root() and not shared_images.resolve(scene))
move_directory = image_repository.locations()[move_id]
try:
    shared_images.move_to_project(scene, [dict(id='changed identity', directory=move_directory)])
except ValueError:
    check('Move refuses a changed set identity and preserves its files', Path(move_directory).is_dir())
else:
    raise AssertionError('Changed set identity accepted')
original_relocate = image_repository.relocate
def fail_second(directory, destination):
    if Path(directory) == Path(image_repository.locations()[unused_id]):
        raise OSError('Simulated second-set move failure')
    return original_relocate(directory, destination)
try:
    with patch.object(image_repository, 'relocate', side_effect=fail_second):
        shared_images.move_to_project(scene, [dict(id=move_id, directory=move_directory),
                                            dict(id=unused_id, directory=image_repository.locations()[unused_id])])
except OSError:
    check('Partial move failure retains completed moves and usable viewer references', not shared_images.resolve(scene) and Path(shared_images.references(scene)[move_id]['directory']).parent == project_folder.directory(scene)/'Assets/Cubes' and Path(image_repository.locations()[unused_id]).parent == image_repository.root())
else:
    raise AssertionError('Simulated move failure was not propagated')

shared_images.move_to_project(scene, [dict(id=unused_id, directory=image_repository.locations()[unused_id])])
try:
    with patch.object(image_repository, 'relocate', side_effect=fail_second):
        shared_images.move_to_central(scene, [dict(id=move_id, directory=image_repository.locations()[move_id]),
                                           dict(id=unused_id, directory=image_repository.locations()[unused_id])])
except OSError:
    check('Partial centralisation failure retains completed moves and usable viewer references', not shared_images.resolve(scene) and Path(shared_images.references(scene)[move_id]['directory']).parent == image_repository.root() and Path(image_repository.locations()[unused_id]).parent == project_folder.directory(scene)/'Assets/Cubes')
else:
    raise AssertionError('Simulated centralisation failure was not propagated')

# Save must preserve explicit locations, including after reload changes identity.
bpy.ops.frelled.manage_images(action='MOVE')
before = image_repository.locations()[move_id]
scene['frelled_saved_dataset'] = 'identity changed since the preceding save'
working_file = bpy.data.filepath
check('Ordinary Save after a dataset change writes the same working file', bpy.ops.frelled.save() == {'FINISHED'} and bpy.data.filepath == working_file)
check('Ordinary Save never overrides Centralise data', image_repository.locations()[move_id] == before and Path(before).parent == image_repository.root())
saving.save_project(str(BASE/'Location Save Copy/copy.blend'), copy=True)
saving.save_project(str(BASE/'Location Save As/renamed.blend'))
check('Save As and Save Copy preserve central image placement', image_repository.locations()[move_id] == before)
bpy.ops.frelled.manage_images(action='ADOPT')
before = image_repository.locations()[move_id]
saving.save_project(bpy.data.filepath)
saving.save_project(str(BASE/'Second Location Save As/renamed.blend'))
check('Saving after Move to project preserves the chosen image folder', image_repository.locations()[move_id] == before and Path(before).parent.name == 'Cubes')

for decision in ('KEEP', 'MOVE'):
    data = BASE/('declare-'+decision+'.fits')
    fits.PrimaryHDU(np.ones((3,4,5), dtype=np.float32)).writeto(data)
    scene = fresh()
    load(scene, data)
    key = next(iter(shared_images.references(scene)))
    root = BASE/('Declaration '+decision)
    project_folder.define_and_save(scene, str(root), image_action=decision)
    expected = image_repository.root() if decision == 'KEEP' else root/'Assets/Cubes'
    check('Declaration '+decision+' places existing images only as chosen and saves a viewer', Path(image_repository.locations()[key]).parent == expected and Path(bpy.data.filepath).parent == root)
    saving.save_project(bpy.data.filepath)
    check('A later save preserves declaration choice '+decision, Path(image_repository.locations()[key]).parent == expected)

scene = fresh()
root = BASE/'Project before generation'
project_folder.define_and_save(scene, str(root))
data = BASE/'new-after-declaration.fits'
fits.PrimaryHDU(np.ones((3,4,5), dtype=np.float32)).writeto(data)
load(scene, data)
check('Images generated after declaring a project are published in that project', all(Path(ref['directory']).parent == root/'Assets/Cubes' for ref in shared_images.references(scene).values()))

for choice in ('KEEP', 'CENTRAL', 'PROJECT'):
    data = BASE/('foreign-'+choice+'.fits')
    fits.PrimaryHDU(np.ones((3,4,5), dtype=np.float32)).writeto(data)
    owner = BASE/('Owner '+choice)
    borrower = BASE/('Borrower '+choice)
    scene = fresh()
    project_folder.set_directory(scene, str(owner))
    load(scene, data)
    key = next(iter(shared_images.references(scene)))
    owner_file = owner/'owner.blend'
    saving.save_project(str(owner_file))
    png_count = len(list(BASE.rglob('*.png')))
    scene = fresh()
    project_folder.define_and_save(scene, str(borrower))
    load(scene, data, reuse_location=choice)
    expected = owner/'Assets/Cubes' if choice == 'KEEP' else image_repository.root() if choice == 'CENTRAL' else borrower/'Assets/Cubes'
    check('Foreign-project '+choice+' choice reuses images at the chosen location without duplication', Path(image_repository.locations()[key]).parent == expected and len(list(BASE.rglob('*.png'))) == png_count)
    saving.save_project(bpy.data.filepath)
    check('Saving preserves foreign-project choice '+choice, Path(image_repository.locations()[key]).parent == expected)
    scene = fresh(owner_file)
    check('Original saved project still resolves images after foreign-project choice '+choice, not shared_images.resolve(scene) and all(shared_images.available(p) for m in shared_images.manifests(scene) for paths in m['projections'].values() for p in paths))
data = BASE/'foreign-KEEP.fits'
scene = fresh()
scene.frelled.filepath = str(data)
scene.frelled.data_min, scene.frelled.data_max = 0., 1.
scene.frelled.log_scale = False
project_folder.set_directory(scene, str(BASE/'Pending reuse'))
before_locations = image_repository.locations()
with patch.object(jobs, 'finish_reuse_location'):
    jobs.start_job(scene, 'export')
check('Foreign reuse pauses before import or relocation while a choice is pending', jobs.active.get('waiting_location') and not scene.get('frelled_dataset') and image_repository.locations() == before_locations)
jobs.cancel_job()
check('Cancelling a pending reuse choice preserves image locations and the previous viewer', not jobs.active and image_repository.locations() == before_locations and not scene.get('frelled_dataset'))
with patch.object(jobs, 'finish_reuse_location'):
    jobs.start_job(scene, 'export')
stat = data.stat()
os.utime(data, ns=(stat.st_atime_ns, stat.st_mtime_ns+1_000_000_000))
try:
    jobs.finish_reuse_location(jobs.active, 'CENTRAL')
except ValueError:
    check('Changed FITS source is rejected before moving paused reuse images', image_repository.locations() == before_locations)
else:
    raise AssertionError('Changed FITS source accepted after placement choice')
finally:
    jobs.cancel_job()
    os.utime(data, ns=(stat.st_atime_ns, stat.st_mtime_ns))
for decision in ('KEEP', 'CENTRAL', 'MOVE'):
    data = BASE/('casual-foreign-'+decision+'.fits')
    fits.PrimaryHDU(np.ones((3,4,5), dtype=np.float32)).writeto(data)
    owner = BASE/('Casual owner '+decision)
    declared = BASE/('Casual declaration '+decision)
    scene = fresh()
    project_folder.set_directory(scene, str(owner))
    load(scene, data)
    key = next(iter(shared_images.references(scene)))
    owner_file = owner/'owner.blend'
    saving.save_project(str(owner_file))
    original_location = image_repository.locations()[key]
    scene = fresh()
    with patch.object(jobs, 'finish_reuse_location', wraps=jobs.finish_reuse_location) as answer:
        load(scene, data)
    check('Casual foreign reuse '+decision+' loads without prompting, declaring a folder or moving files', not answer.called and not scene.frelled_project.directory and image_repository.locations()[key] == original_location)
    foreign, central = project_management.declaration_storage(scene, str(declared))
    check('Declaring after casual reuse '+decision+' identifies the borrowed image directory', foreign == [original_location] and not central)
    from viewer import operations
    moving_states = []
    original_relocate = image_repository.relocate
    def checked_move(*args, **kwargs):
        moving_states.append((operations.busy(), operations.message))
        return original_relocate(*args, **kwargs)
    with patch.object(image_repository, 'relocate', side_effect=checked_move):
        result = bpy.ops.frelled.finish_declaration(directory=str(declared), action=decision, foreign=True)
    expected = owner/'Assets/Cubes' if decision == 'KEEP' else image_repository.root() if decision == 'CENTRAL' else declared/'Assets/Cubes'
    check('Delayed foreign declaration '+decision+' saves at the requested location', result == {'FINISHED'} and Path(image_repository.locations()[key]).parent == expected and Path(bpy.data.filepath).parent == declared)
    check('Movement busy state is active only during '+decision, not operations.busy() and not operations.message and (not moving_states if decision == 'KEEP' else all(state == (True, project_management.MOVING) for state in moving_states) and bool(moving_states)))
    with patch.object(shared_images, 'capture', wraps=shared_images.capture) as capture:
        saving.save_project(bpy.data.filepath)
    check('Save uses one reference scan and preserves delayed choice '+decision, capture.call_count == 1 and Path(image_repository.locations()[key]).parent == expected)
    scene = fresh(owner_file)
    check('Original owner resolves images after delayed choice '+decision, not shared_images.resolve(scene))

data = BASE/'central-casual.fits'
fits.PrimaryHDU(np.ones((3,4,5), dtype=np.float32)).writeto(data)
scene = fresh()
load(scene, data)
key = next(iter(shared_images.references(scene)))
scene = fresh()
with patch.object(jobs, 'finish_reuse_location', wraps=jobs.finish_reuse_location) as answer:
    load(scene, data)
check('Casual central reuse loads without a placement decision or project', not answer.called and not scene.frelled_project.directory and Path(image_repository.locations()[key]).parent == image_repository.root())
foreign, central = project_management.declaration_storage(scene, str(BASE/'Central declaration'))
check('Declaring after central reuse identifies central images without foreign sets', central and not foreign)
with patch.object(image_repository, 'relocate', side_effect=OSError('Simulated moving failure')):
    try:
        bpy.ops.frelled.finish_declaration(directory=str(BASE/'Failed busy move'), action='MOVE')
    except RuntimeError:
        pass
check('A failed move clears busy state and retains the casual viewer and its images', not operations.busy() and not operations.message and not scene.frelled_project.directory and not shared_images.resolve(scene))
report = dict(success=True, count=len(checks), checks=checks, directory=str(BASE))
(BASE/'checks.json').write_text(json.dumps(report, indent=2))
print('STAGE27_MANAGEMENT_OK', len(checks), BASE, flush=True)
