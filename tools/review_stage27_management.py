"""Isolated actual management panel/dialog rendering and interaction."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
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
from viewer import project_management as pm, shared_images
errors = []
for cls in pm.CLASSES:
    if hasattr(cls, 'draw'):
        original = cls.draw
        def audited(self, context, original=original):
            try:
                original(self, context)
            except Exception:
                errors.append(traceback.format_exc())
                raise
        cls.draw = audited
bpy.ops.wm.open_mainfile(filepath=str(BASE/'Recovered/viewer.blend'), use_scripts=True)
if not viewer._registered:
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
bpy.context.preferences.use_preferences_save = False
OUT = BASE/'gui'
OUT.mkdir(exist_ok=True)
state = dict(phase=0, deadline=time.monotonic()+90)
checks = []

def key(window, value):
    window.event_simulate(type=value, value='PRESS')
    window.event_simulate(type=value, value='RELEASE')

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def step():
    try:
        assert time.monotonic() < state['deadline'], state
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        scene = window.scene
        with bpy.context.temp_override(window=window, area=area, region=region):
            phase = state['phase']
            if phase == 0:
                bpy.ops.frelled.open_management()
                shared_images.move_to_central(scene)
                bpy.context.window_manager.frelled_management_paths.project = str(BASE/'GUI declared project')
            elif phase == 1:
                from viewer import project_folder
                assert project_folder.directory(scene) == BASE/'GUI declared project'
                assert Path(bpy.data.filepath).parent == BASE/'GUI declared project'
                screenshot('management-panel')
                checks.append('New project folder and enabled Inspect rendered after deferred save without mouse movement')
                ids = {key: False for key in shared_images.references(scene)}
                pm.repository.save_viewer(BASE/'Shared viewer/project.blend', BASE/'Shared viewer', ids)
                bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='PROJECT')
            elif phase == 2:
                if scene.frelled_management.scanning:
                    return .2
                assert scene.frelled_management.rows
                if not state.get('scan_painted'):
                    state['scan_painted'] = True
                    area.tag_redraw()
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=500, y=200)
                    return 1.
                screenshot('image-browser')
                checks.append('Image browser completed asynchronous inspection')
                scene.frelled_management.rows[0].selected = True
                bpy.ops.frelled.delete_images('INVOKE_DEFAULT')
            elif phase == 3:
                screenshot('delete-warning')
                checks.append('Deletion confirmation rendered with project dependencies')
                key(window, 'ESC')
            elif phase == 4:
                key(window, 'ESC')
            elif phase == 5:
                bpy.ops.frelled.manage_images('INVOKE_DEFAULT', action='PACK')
            elif phase == 6:
                screenshot('packing-confirmation')
                key(window, 'ESC')
                checks.append('Packing estimate and save instruction rendered')
            elif phase == 7:
                bpy.ops.frelled.storage_warning('INVOKE_DEFAULT', measured='600.0 MB')
            elif phase == 8:
                screenshot('storage-warning')
                key(window, 'ESC')
                checks.append('Periodic warning dialog rendered')
            elif phase == 9:
                state['inspect_original'] = pm.repository.inspect
                def many(parent):
                    for index in range(500):
                        yield dict(id=str(index), directory=str(BASE/'metadata-only'/str(index)), source=f'fixture-{index}.fits', size=1234, settings=dict(low=0,high=1), projections=['XY'], count=1, users=[])
                pm.repository.inspect = many
                pm.begin_scan(scene, 'PROJECT', show_browser=False)
                state['scan_ticks'] = 0
            elif phase == 10:
                state['scan_ticks'] += 1
                if scene.frelled_management.scanning:
                    return .1
                assert len(scene.frelled_management.rows) == 500
                checks.append('Asynchronous browser handles 500 metadata rows')
                pm.repository.inspect = state['inspect_original']
                pm.begin_scan(scene, 'PROJECT', show_browser=False)
                bpy.ops.frelled.cancel_inspection()
                assert not scene.frelled_management.scanning
                checks.append('Inspection cancellation returns control')
            elif phase == 11:
                pm.begin_scan(scene, 'PROJECT', show_browser=False)
                bpy.context.window_manager.frelled_management_paths.central = str(BASE/'GUI alternative repository')
                pm.apply_path_changes()
                assert not scene.frelled_management.scanning
                assert scene.frelled_management.central_size == 'Not checked'
                checks.append('Changing repository cancels inspection and clears the previous measurement')
                for current in area.regions:
                    if current.type == 'UI':
                        current.active_panel_category = 'FITS Analysis'
                area.tag_redraw()
            elif phase == 12:
                screenshot('analysis-files')
                checks.append('Analysis Files panel rendered without project setup controls')
                assert not errors, errors
                assert all(Path(ref['directory']).is_dir() for ref in shared_images.references(scene).values())
                checks.append('Cancelled dialogs preserve original image sets')
                bpy.ops.frelled.open_management()
            elif phase == 13:
                bpy.ops.frelled.manage_images(action='MOVE')
                refs = shared_images.references(scene)
                unused = next((key, path) for key, path in pm.repository.locations().items()
                              if key not in refs and Path(path).is_dir())
                state['unused_id'] = unused[0]
                pm.repository.relocate(unused[1], pm.repository.root())
                bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location='CENTRAL')
            elif phase == 14:
                if scene.frelled_management.scanning:
                    return .2
                if not state.get('central_painted'):
                    state['central_painted'] = True
                    return .8
                for item in scene.frelled_management.rows:
                    item.selected = item.identifier == state['unused_id']
                screenshot('central-image-browser')
                checks.append('Central inspector rendered Delete and Move to project side by side')
                bpy.ops.frelled.manage_images('INVOKE_DEFAULT', action='ADOPT', selection=True)
            elif phase == 15:
                screenshot('unused-images-warning')
                checks.append('Unused selected image sets display a move confirmation warning')
                key(window, 'ESC')
            elif phase == 16:
                key(window, 'ESC')
            elif phase == 17:
                assert pm.main_move_action(scene) == 'ADOPT'
                bpy.ops.frelled.manage_images('INVOKE_DEFAULT', action='ADOPT')
            elif phase == 18:
                screenshot('move-to-project-confirmation')
                key(window, 'RET')
            elif phase == 19:
                from viewer import project_folder
                assert all(Path(ref['directory']).parent == project_folder.directory(scene)/'Assets/Cubes'
                           for ref in shared_images.references(scene).values())
                assert pm.main_move_action(scene) == 'MOVE'
                assert Path(pm.repository.locations()[state['unused_id']]).parent == pm.repository.root()
                checks.append('Confirmed main move adopts required images, preserves unused central sets and toggles the action')
                screenshot('panel-after-move')
                assert not errors, errors
                (OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=checks, draw_errors=errors), indent=2))
                bpy.ops.wm.quit_blender()
                return None
            state['phase'] += 1
        return .8
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(step, first_interval=2)
