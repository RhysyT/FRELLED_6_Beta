"""Small native UI check: first-write setup, cancellation and both folder choices."""
from pathlib import Path
import json
import shutil
import sys
import traceback
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'FRELLED 6/work/project-folder/gui'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    sys.path.insert(0, str(ROOT/'FRELLED 6'))
    import viewer
    from viewer import project_folder as project, regions
    for cls in viewer.ui.CLASSES:
        if issubclass(cls, bpy.types.Panel):
            cls.poll = classmethod(lambda cls, context: False)
    viewer.register()
    if bpy.app.timers.is_registered(viewer.runtime.setup):
        bpy.app.timers.unregister(viewer.runtime.setup)
    scene = bpy.context.scene
    scene['frelled_viewer'] = True
    fits_dir = OUT/'fits'
    fits_dir.mkdir(exist_ok=True)
    source = fits_dir/'M33.fits'
    shutil.copyfile(ROOT/'AGESM33_Smaller.fits', source)
    scene.frelled.filepath = str(source)
    scene.frelled_analysis.filepath = str(source)
    scene.frelled_project.directory = ''
    for ob in scene.objects:
        ob.select_set(False)
    owner = regions.create(bpy.context, 'ProjectGUI_001', 'CUBOID', np.array([20.,20.,20.]), np.diag([1.,1.,1.]))
    owner.select_set(True); bpy.context.view_layer.objects.active = owner
    window = bpy.context.window
    state = {'step': 0}
    checks = []
    def check(value, message):
        assert value, message
        checks.append(message)
    def escape():
        window.event_simulate(type='ESC', value='PRESS')
        window.event_simulate(type='ESC', value='RELEASE')
    def click_file(name, target=None):
        path = OUT/(name+'.json')
        if not path.exists():
            return False
        point = json.loads(path.read_text())
        target = target or window
        target.event_simulate(type='MOUSEMOVE', value='NOTHING', **point)
        target.event_simulate(type='LEFTMOUSE', value='PRESS', **point)
        target.event_simulate(type='LEFTMOUSE', value='RELEASE', **point)
        path.unlink()
        return True
    def tick():
        try:
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                step = state['step']
                if step == 0:
                    area.spaces.active.show_region_ui = True
                    window.cursor_warp(area.x+area.width//2, area.y+area.height//2)
                    check(not project._pending, 'Viewing FITS and creating a region caused no project prompt')
                    bpy.ops.frelled.mapping_placeholder(action='CUBES')
                    state['step'] = 1
                elif step == 1:
                    check(len(project._pending) == 1 and 'frelled_flux_result' not in owner, 'First-write prompt appears before calculation or output')
                    escape(); state['step'] = 2
                elif step == 2:
                    check(not project._pending and not scene.frelled_project.directory, 'Cancelling setup cancels the pending operation')
                    bpy.ops.frelled.mapping_placeholder(action='CUBES')
                    state['step'] = 3
                elif step == 3:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'setup.png'))
                    state['step'] = 4
                elif step == 4:
                    if click_file('click-fits'):
                        state['step'] = 5
                elif step == 5:
                    check(project.directory(scene) == fits_dir, 'Use FITS file location chooses the data folder with one click')
                    check('frelled_flux_result' in owner and not project._pending, 'The original calculation resumes automatically')
                    check((fits_dir/'Regions/ProjectGUI_001_maps.json').is_file(), 'Resumed calculation saves history in the chosen project')
                    escape(); state['step'] = 6
                elif step == 6:
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=1050, y=638)
                    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=1050, y=638)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=1050, y=638)
                    state['step'] = 61
                elif step == 61:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'files-panel.png'))
                    scene.frelled_project.directory = ''
                    bpy.ops.frelled.region_export('INVOKE_DEFAULT')
                    state['step'] = 7
                elif step == 7:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'choose-setup.png'))
                    state['step'] = 8
                elif step == 8:
                    if click_file('click-choose'):
                        state['step'] = 9
                elif step == 9:
                    browser = next((a for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'FILE_BROWSER'), None)
                    check(browser is not None, 'Choose / create folder opens the native directory browser')
                    chosen = OUT/'Chosen project'
                    chosen.mkdir(exist_ok=True)
                    browser.spaces.active.params.directory = str(chosen).encode()
                    state['step'] = 10
                elif step == 10:
                    target = next(w for w in bpy.context.window_manager.windows if any(a.type == 'FILE_BROWSER' for a in w.screen.areas))
                    with bpy.context.temp_override(window=target):
                        bpy.ops.screen.screenshot(filepath=str(OUT/'folder-browser.png'))
                    if click_file('click-browser', target):
                        state['step'] = 11
                elif step == 11:
                    check(project.directory(scene) == OUT/'Chosen project', 'Chosen project folder is retained')
                    check(not project._pending, 'Folder chooser consumes the pending operation once')
                    browser = next((a for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'FILE_BROWSER'), None)
                    check(browser is not None, 'The original region export resumes into its file browser')
                    check(Path(bpy.path.abspath(browser.spaces.active.params.directory.decode())) == OUT/'Chosen project/Regions', 'Resumed region export defaults to the new project Regions folder')
                    (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks), checks=checks), indent=2))
                    print('PROJECT GUI CHECKS PASSED:', len(checks), flush=True)
                    bpy.ops.wm.quit_blender(); return None
                (OUT/'state.json').write_text(json.dumps(state))
            return 1
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            print(traceback.format_exc(), flush=True)
            bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick, first_interval=3)
