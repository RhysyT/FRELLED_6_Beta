"""Isolated native management dialogs, placement choices and save routing."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback
import shutil
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR'])
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import project_management as pm, shared_images, project_folder, jobs, saving, operations

errors, checks, dialogs = [], [], {}
def audit_draw(original, identifier):
    def audited(self, context):
        try:
            original(self, context)
            popup = context.region_popup
            if popup:
                dialogs[identifier] = (popup.x, popup.y, popup.width, popup.height)
        except Exception:
            errors.append(traceback.format_exc())
            raise
    return audited

for cls in (*pm.CLASSES, saving.FRELLED_OT_confirm_overwrite):
    if hasattr(cls, 'draw'):
        # Store numbers only. Popup regions are freed on dismissal.
        cls.draw = audit_draw(cls.draw, getattr(cls, 'bl_idname', cls.__name__))
bpy.ops.wm.open_mainfile(filepath=str(BASE/'Recovered/viewer.blend'), use_scripts=True)
if not viewer._registered:
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
bpy.context.preferences.use_preferences_save = False
RECOVERY_ONLY = bool(os.environ.get('FRELLED_RECOVERY_REVIEW'))
OUT = BASE/('recovery-gui' if RECOVERY_ONLY else 'gui')
OUT.mkdir(exist_ok=True)
for name in ('failure.txt', 'checks.json'):
    (OUT/name).unlink(missing_ok=True)
MASTER = REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'
master_hash = hashlib.sha256(MASTER.read_bytes()).hexdigest()
deadline = time.monotonic()+300

def key(window, name):
    window.event_simulate(type=name, value='PRESS')
    window.event_simulate(type=name, value='RELEASE')

def click_popup(identifier, fraction, row=0):
    x, y, width, height = dialogs[identifier]
    window = bpy.context.window
    if not width or x < 0 or y < 0:
        # Blender measures the Python layout before assigning popup coordinates.
        # These dialogs are anchored at (0, 0) before invocation. Their rendered
        # bounds in the retained 1400x1000 screenshots start at (10, 18).
        x, y = 10, 18
        width = 450*bpy.context.preferences.system.ui_scale + 14
    px, py = round(x+fraction*width), round(y+(20+26*row)*bpy.context.preferences.system.ui_scale)
    print('POPUP_CLICK', identifier, (x, y, width, height), (px, py), flush=True)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=px, y=py)
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=px, y=py)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=px, y=py)

def screenshot(name, window=None):
    if window:
        with bpy.context.temp_override(window=window):
            bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    else:
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def browser():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'FILE_BROWSER':
                return window, area
    return None

def wait_scan(scene):
    while scene.frelled_management.scanning:
        yield .2
    yield .8

def scenario():
    scene, window = bpy.context.scene, bpy.context.window
    bpy.ops.frelled.open_management()
    shared_images.move_to_central(scene)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.context.window_manager.frelled_management_paths.project = str(BASE/'GUI declared project')
    yield 1.
    screenshot('declaration-keeps-central')
    assert 'frelled.declare_project' not in dialogs
    assert all(Path(ref['directory']).parent == pm.repository.root() for ref in shared_images.references(scene).values())
    assert bpy.ops.frelled.manage_images(action='ADOPT', selection=False) == {'FINISHED'}
    yield 1.
    assert project_folder.directory(scene) == BASE/'GUI declared project'
    assert all(Path(ref['directory']).parent == project_folder.directory(scene)/'Assets/Cubes'
               for ref in shared_images.references(scene).values())
    screenshot('management-panel')
    checks.append('Central declaration saves without a placement popup and explicit Move to project remains available')

    ids = {key: False for key in shared_images.references(scene)}
    pm.repository.save_viewer(BASE/'Shared viewer/project.blend', BASE/'Shared viewer', ids)
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='PROJECT')
    yield from wait_scan(scene)
    screenshot('image-browser')
    scene.frelled_management.rows[0].selected = True
    bpy.ops.frelled.delete_images('INVOKE_DEFAULT')
    yield .8
    screenshot('delete-warning')
    checks.append('Deletion matches inspector width and displays packing/regeneration advice')
    key(window, 'ESC')
    yield .5
    key(window, 'ESC')
    yield .5
    bpy.ops.frelled.manage_images('INVOKE_DEFAULT', action='PACK')
    yield .8
    screenshot('packing-confirmation')
    checks.append('Manage exported FITS images matches inspector width with measured wrapping')
    key(window, 'ESC')
    yield .5
    bpy.ops.frelled.storage_warning('INVOKE_DEFAULT', measured='600.0 MB')
    yield .8
    screenshot('storage-warning')
    key(window, 'ESC')
    yield .5

    original = pm.repository.inspect
    def many(parent):
        for index in range(500):
            yield dict(id=str(index), directory=str(BASE/'metadata-only'/str(index)),
                       source=f'fixture-{index}.fits', size=1234, settings=dict(low=0,high=1),
                       projections=['XY'], count=1, users=[])
    try:
        pm.repository.inspect = many
        pm.begin_scan(scene, 'PROJECT', show_browser=False)
        yield from wait_scan(scene)
        assert len(scene.frelled_management.rows) == 500
    finally:
        pm.repository.inspect = original
    pm.begin_scan(scene, 'PROJECT', show_browser=False)
    bpy.ops.frelled.cancel_inspection()
    assert not scene.frelled_management.scanning
    checks.append('Asynchronous inspection handles 500 metadata rows and cancellation')

    bpy.ops.frelled.manage_images(action='MOVE')
    unused = next((key, path) for key, path in pm.repository.locations().items()
                  if key not in shared_images.references(scene) and Path(path).is_dir())
    pm.repository.relocate(unused[1], pm.repository.root())
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='CENTRAL')
    yield from wait_scan(scene)
    for item in scene.frelled_management.rows:
        item.selected = item.identifier == unused[0]
    screenshot('central-image-browser')
    bpy.ops.frelled.manage_images('INVOKE_DEFAULT', action='ADOPT', selection=True)
    yield .8
    screenshot('unused-images-warning')
    checks.append('Central inspector offers selected moves and warns about unused images')
    key(window, 'ESC')
    yield .5
    key(window, 'ESC')
    yield .5

    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.context.window_manager.frelled_management_paths.project = str(BASE/'GUI keep central')
    yield .8
    yield 1.
    assert project_folder.directory(scene) == BASE/'GUI keep central'
    assert all(Path(ref['directory']).parent == pm.repository.root() for ref in shared_images.references(scene).values())
    saved = bpy.data.filepath
    scene['frelled_saved_dataset'] = 'changed dataset'
    assert bpy.ops.frelled.save() == {'FINISHED'}
    yield .8
    assert not browser() and bpy.data.filepath == saved
    assert all(Path(ref['directory']).parent == pm.repository.root() for ref in shared_images.references(scene).values())
    checks.append('Automatic central-image retention survives ordinary Save after dataset identity changes without a browser or overwrite prompt')

    modified = Path(saved).stat().st_mtime_ns
    bpy.ops.frelled.save(save_as=True)
    yield 1.
    target = browser()
    assert target
    bw, ba = target
    screenshot('save-as-browser', bw)
    with bpy.context.temp_override(window=bw, area=ba):
        bpy.ops.file.execute('INVOKE_DEFAULT')
    yield .8
    screenshot('save-as-overwrite')
    assert 'frelled.confirm_overwrite' in dialogs
    assert Path(saved).stat().st_mtime_ns == modified
    key(window, 'ESC')
    yield .5
    if browser():
        bw, ba = browser()
        with bpy.context.temp_override(window=bw, area=ba):
            bpy.ops.file.cancel()
    yield .8
    checks.append('Save As asks before overwriting the existing working file and cancellation preserves it')

    source = BASE/'foreign-KEEP.fits'
    for choice, fraction in [('KEEP', 5/6), ('CENTRAL', 1/6), ('PROJECT', .5)]:
        key_id, location = next((key, path) for key, path in pm.repository.locations().items()
            if Path(path).is_dir() and json.loads((Path(path)/'bundle.json').read_text())['request']['source'] == str(source))
        foreign = BASE/('GUI foreign '+choice)/'Assets/Cubes'
        pm.repository.relocate(location, foreign)
        pm.refresh_availability(scene)
        scene.frelled.filepath = str(source)
        scene.frelled.data_min, scene.frelled.data_max = 0., 1.
        scene.frelled.log_scale = False
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
        yield .2
        jobs.start_job(scene, 'export')
        yield .8
        assert jobs.active and jobs.active.get('waiting_location')
        screenshot('foreign-choice-'+choice.lower())
        click_popup('frelled.reuse_location', fraction)
        yield .5
        while jobs.active:
            yield .2
        expected = foreign if choice == 'KEEP' else pm.repository.root() if choice == 'CENTRAL' else project_folder.directory(scene)/'Assets/Cubes'
        assert Path(pm.repository.locations()[key_id]).parent == expected
        assert not shared_images.resolve(scene)
        bpy.ops.frelled.save()
        assert Path(pm.repository.locations()[key_id]).parent == expected
        checks.append('Native foreign-project '+choice+' choice resumes loading and survives Save')
        yield .8

    saved = bpy.data.filepath
    modified = Path(saved).stat().st_mtime_ns
    bpy.ops.frelled.save(save_as=True)
    yield 1.
    bw, ba = browser()
    with bpy.context.temp_override(window=bw, area=ba):
        bpy.ops.file.execute('INVOKE_DEFAULT')
    yield .8
    key(window, 'RET')
    yield 1.
    assert Path(saved).stat().st_mtime_ns != modified and bpy.data.filepath == saved
    assert Path(pm.repository.locations()[key_id]).parent == expected
    checks.append('Confirming Save As overwrite saves the existing viewer without relocating its images')

    # Load outside the active editor override, with this check timer persistent.
    yield ('load_template', MASTER)
    scene = bpy.context.scene
    assert not scene.frelled.filepath and not scene.frelled_project.directory
    bpy.ops.frelled.save()
    yield 1.
    assert browser() and Path(bpy.data.filepath) == MASTER
    bw, ba = browser()
    screenshot('development-save-guard', bw)
    with bpy.context.temp_override(window=bw, area=ba):
        bpy.ops.file.cancel()
    yield .8
    assert hashlib.sha256(MASTER.read_bytes()).hexdigest() == master_hash
    checks.append('Ordinary Save on the empty development template opens Save As and leaves the template unchanged')
    source = BASE/'casual-foreign-KEEP.fits'
    for choice, fraction in [('KEEP', 5/6), ('CENTRAL', 1/6), ('MOVE', .5)]:
        if choice != 'KEEP':
            yield ('load_template', MASTER)
        scene, window = bpy.context.scene, bpy.context.window
        bpy.ops.frelled.open_management()
        key_id, location = next((key, path) for key, path in pm.repository.locations().items()
            if Path(path).is_dir() and json.loads((Path(path)/'bundle.json').read_text())['request']['source'] == str(source))
        foreign = BASE/('GUI casual owner '+choice)/'Assets/Cubes'
        pm.repository.relocate(location, foreign)
        scene.frelled.filepath = str(source)
        scene.frelled.data_min, scene.frelled.data_max = 0., 1.
        scene.frelled.log_scale = False
        jobs.start_job(scene, 'export')
        while jobs.active:
            assert not jobs.active.get('waiting_location')
            yield .2
        assert not scene.frelled_project.directory
        assert Path(pm.repository.locations()[key_id]).parent == foreign
        checks.append('Casual '+choice+' inspection reuses foreign images without a popup')
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
        yield .2
        declared = BASE/('GUI delayed declaration '+choice)
        bpy.context.window_manager.frelled_management_paths.project = str(declared)
        yield .8
        screenshot('delayed-declaration-'+choice.lower())
        moving_states = []
        original_relocate = pm.repository.relocate
        def probe_move(*args, **kwargs):
            moving_states.append((operations.busy(), operations.message))
            assert operations.busy() and operations.message == pm.MOVING
            screenshot('moving-feedback-'+choice.lower())
            return original_relocate(*args, **kwargs)
        pm.repository.relocate = probe_move
        try:
            click_popup('frelled.declare_project', fraction)
            yield 1.
        finally:
            pm.repository.relocate = original_relocate
        expected = foreign if choice == 'KEEP' else pm.repository.root() if choice == 'CENTRAL' else declared/'Assets/Cubes'
        assert Path(pm.repository.locations()[key_id]).parent == expected
        assert project_folder.directory(scene) == declared
        assert not operations.busy() and not operations.message
        assert not moving_states if choice == 'KEEP' else bool(moving_states)
        bpy.ops.frelled.save()
        assert Path(pm.repository.locations()[key_id]).parent == expected
        screenshot('after-delayed-'+choice.lower())
        checks.append('Delayed declaration '+choice+' applies its choice, clears movement feedback and survives Save')
    yield ('load_template', MASTER)
    scene, window = bpy.context.scene, bpy.context.window
    bpy.ops.frelled.open_management()
    scene.frelled.filepath = str(BASE/'central-casual.fits')
    scene.frelled.data_min, scene.frelled.data_max = 0., 1.
    scene.frelled.log_scale = False
    jobs.start_job(scene, 'export')
    while jobs.active:
        assert not jobs.active.get('waiting_location')
        yield .2
    assert not scene.frelled_project.directory
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.context.window_manager.frelled_management_paths.project = str(BASE/'GUI delayed central')
    yield .8
    screenshot('delayed-central-save')
    yield 1.
    assert project_folder.directory(scene) == BASE/'GUI delayed central'
    assert all(Path(ref['directory']).parent == pm.repository.root() for ref in shared_images.references(scene).values())
    checks.append('Casual central reuse and subsequent declaration both keep images central without a placement popup')
    assert hashlib.sha256(MASTER.read_bytes()).hexdigest() == master_hash
    assert not errors, errors
    (OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=checks, draw_errors=errors), indent=2))
    bpy.ops.wm.quit_blender()

def selection_scenario(scene, window):
    key_id = next(iter(shared_images.references(scene)))
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='CENTRAL')
    yield from wait_scan(scene)
    assert not any(row.selected for row in scene.frelled_management.rows)
    screenshot('central-no-selection')
    dialogs.pop('frelled.delete_images', None)
    dialogs.pop('frelled.manage_images', None)
    click_popup('frelled.inspect_images', .25, row=1)
    yield .3
    click_popup('frelled.inspect_images', .75, row=1)
    yield .3
    assert 'frelled.delete_images' not in dialogs and 'frelled.manage_images' not in dialogs
    rows = [dict(id=row.identifier, directory=row.directory) for row in scene.frelled_management.rows]
    unused = next(row for row in rows if row['id'] != key_id)
    current = next(row for row in rows if row['id'] == key_id)
    key(window, 'ESC')
    yield .4
    shared_images.move_to_project(scene, [current, unused])
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='PROJECT')
    yield from wait_scan(scene)
    screenshot('project-no-selection')
    click_popup('frelled.inspect_images', .25, row=1)
    yield .3
    click_popup('frelled.inspect_images', .75, row=1)
    yield .3
    assert 'frelled.delete_images' not in dialogs and 'frelled.manage_images' not in dialogs
    checks.append('Both inspectors disable Delete and movement with no selected sets')
    key(window, 'ESC')
    yield .4
    for row in scene.frelled_management.rows:
        row.selected = row.identifier == key_id
    # Reopen from the populated selection so a programmatic RNA edit does not
    # rely on the old native popup refreshing its cached layout.
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='PROJECT', ready=True)
    yield .5
    assert [row.identifier for row in scene.frelled_management.rows if row.selected] == [key_id]
    screenshot('project-selected')
    click_popup('frelled.inspect_images', .75, row=1)
    yield .6
    assert 'frelled.manage_images' in dialogs
    screenshot('project-centralise-selection')
    key(window, 'RET')
    yield 1.
    assert Path(pm.repository.locations()[key_id]).parent == pm.repository.root()
    assert Path(pm.repository.locations()[unused['id']]).parent == project_folder.directory(scene)/'Assets/Cubes'
    assert not shared_images.resolve(scene)
    key(window, 'ESC')
    yield .4
    shared_images.move_to_central(scene)
    checks.append('Native Project Inspect Centralise data moves only the checked set')


def recovery_scenario():
    from viewer import image_recovery
    scene, window = bpy.context.scene, bpy.context.window
    bpy.ops.frelled.open_management()
    shared_images.move_loaded(scene, pm.repository.root())
    if os.environ.get('FRELLED_SELECTION_REVIEW'):
        yield from selection_scenario(scene, window)
    scene.frelled_management.status = 'Images recovered. Save the viewer to retain updated references.'
    yield .8
    screenshot('recovered-status')
    key_id = next(iter(shared_images.references(scene)))
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='CENTRAL')
    yield from wait_scan(scene)
    for index, row in enumerate(scene.frelled_management.rows):
        row.selected = row.identifier == key_id
        if row.selected:
            scene.frelled_management.index = index
    key(window, 'ESC')
    yield .4
    bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='CENTRAL', ready=True)
    yield .5
    screenshot('inspect-before-deletion')
    click_popup('frelled.inspect_images', .25, row=1)
    yield .8
    assert 'frelled.delete_images' in dialogs
    screenshot('delete-nested')
    key(window, 'ESC')
    yield .5
    key(window, 'ESC')
    yield .5
    points = bpy.context.preferences.ui_styles[0].widget.points
    larger_font = bool(os.environ.get('FRELLED_RECOVERY_LARGER_FONT'))
    if larger_font:
        bpy.context.preferences.ui_styles[0].widget.points = 14
        pm.redraw()
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
        yield .2
        bpy.ops.frelled.delete_images('INVOKE_DEFAULT')
        yield .8
        screenshot('delete-larger-font')
        key(window, 'ESC')
        yield .5
        bpy.context.preferences.ui_styles[0].widget.points = points
    checks.append('Native nested deletion renders explanatory text at inspector width')

    def hide_current(label):
        key_id, ref = next(iter(shared_images.references(scene).items()))
        source = Path(bpy.path.abspath(ref['directory'])).resolve()
        target = BASE/'Recovery held'/label/source.name
        assert source.is_relative_to(BASE) and target.resolve().is_relative_to(BASE)
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
        assert pm.refresh_availability(scene) == [key_id]
        return key_id, target

    key_id, relocated = hide_current('Located PNG images')
    bpy.ops.frelled.recover_images('INVOKE_DEFAULT', action='LOCATE', directory=str(relocated))
    yield .8
    screenshot('recover-locate')
    key(window, 'ESC')
    yield .5
    assert shared_images.resolve(scene) == [key_id] and not image_recovery.active
    checks.append('Cancel dismisses recovery without starting work or changing missing images')
    bpy.ops.frelled.recover_images('INVOKE_DEFAULT', action='LOCATE', directory=str(relocated))
    yield .8
    key(window, 'RET')
    yield .8
    assert not shared_images.resolve(scene)
    assert scene.frelled_management.status.startswith('Images located.')
    checks.append('Locate uses the images directory and clears the stale missing-image status')

    key_id, held = hide_current('Before regeneration')
    previous = shared_images.references(scene)[key_id]['record']['request']
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.ops.frelled.recover_images('INVOKE_DEFAULT', action='REGENERATE')
    yield .8
    screenshot('recover-regenerate-project-default')
    click_popup('frelled.recover_images', .25, row=1)
    yield .5
    screenshot('recover-regenerate-central')
    key(window, 'RET')
    yield .1
    assert image_recovery.active
    assert operations.busy() and operations.cancellation('frelled.cancel_image_recovery', {})
    yield .3
    assert image_recovery.active
    screenshot('recover-regenerating')
    assert image_recovery.active['destination'] == pm.repository.root()
    assert image_recovery.active['request']['source'] == previous['source']
    for name in ('settings', 'lower', 'upper', 'sparse_factor'):
        assert image_recovery.active['request'][name] == previous[name]
    while image_recovery.active:
        yield .2
    assert not shared_images.resolve(scene)
    assert Path(shared_images.references(scene)[key_id]['directory']).parent == pm.repository.root()
    assert scene.frelled_management.status.startswith('Images recovered.')
    yield .8
    screenshot('recovered-central-status')
    assert not operations.busy()
    checks.append('Regeneration greys FRELLED controls, shows temporary feedback and releases busy state on completion')
    checks.append('Central toggle regenerates from the original FITS source using the previous export settings')

    key_id, held = hide_current('Before replacement regeneration')
    previous = shared_images.references(scene)[key_id]['record']['request']
    replacement = BASE/f'A replacement FITS source for layout checks {time.monotonic_ns()}.fits'
    shutil.copy2(previous['source'], replacement)
    if larger_font:
        bpy.context.preferences.ui_styles[0].widget.points = 14
    pm.redraw()
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
    yield .2
    bpy.ops.frelled.recover_images('INVOKE_DEFAULT', action='REGENERATE', source=str(replacement))
    yield .8
    screenshot('recover-replacement')
    key(window, 'RET')
    yield .1
    assert image_recovery.active and image_recovery.active['changed']
    assert image_recovery.active['destination'] == project_folder.directory(scene)/'Assets/Cubes'
    for name in ('settings', 'lower', 'upper', 'sparse_factor'):
        assert image_recovery.active['request'][name] == previous[name]
    while image_recovery.active:
        yield .2
    assert not shared_images.resolve(scene)
    refs = shared_images.references(scene)
    assert key_id not in refs
    assert all(Path(ref['directory']).parent == project_folder.directory(scene)/'Assets/Cubes' for ref in refs.values())
    assert scene.frelled.filepath == str(replacement)
    yield .8
    screenshot('recovered-project-status')
    bpy.context.preferences.ui_styles[0].widget.points = points
    saving.save_project(bpy.data.filepath)
    checks.append('Project toggle accepts an optional replacement without a checkbox, retains export settings and creates a new identity')
    assert hashlib.sha256(MASTER.read_bytes()).hexdigest() == master_hash
    assert not errors, errors
    (OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=checks, draw_errors=errors), indent=2))
    bpy.ops.wm.quit_blender()

sequence = recovery_scenario() if RECOVERY_ONLY else scenario()
def step():
    try:
        assert time.monotonic() < deadline, checks
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            result = next(sequence)
        if isinstance(result, tuple):
            bpy.ops.wm.open_mainfile(filepath=str(result[1]), use_scripts=True)
            bpy.context.preferences.use_preferences_save = False
            return 2.
        return result
    except StopIteration:
        return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(step, first_interval=2, persistent=True)
