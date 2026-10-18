"""Isolated native Figures panel, viewport and browser review."""
import json
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Figures checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import axes, figures, region_axes, regions, runtime
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/figures.blend'), use_scripts=True)
exec((REPO/'FRELLED 6/viewer/launch_keymap.py').read_text(), {})
checks = []
state = {'step': 0}

def check(label, condition):
    assert condition, label
    checks.append(label)

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def browser():
    return next(( (w,a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'FILE_BROWSER'), None)

def step():
    try:
        window = bpy.context.window_manager.windows[0]
        scene = window.scene
        p = scene.frelled_figures
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'UI')
        view = area.spaces.active
        stage = state['step']
        if stage == 0:
            runtime.setup()
            view.show_region_toolbar = False
            region.active_panel_category = 'FITS Figures'
            model = axes.model(scene)
            nz,ny,nx = model['shape']
            with bpy.context.temp_override(window=window, area=area,
                    region=next(r for r in area.regions if r.type == 'WINDOW')):
                bpy.ops.view3d.view_axis(type='FRONT')
            view.region_3d.view_location = (nx*.25, nz/2, ny/2)
            view.region_3d.view_distance = max(nx,ny)*1.6
            for ob in scene.objects:
                if ob.get('frelled_region'):
                    ob.scale = (12, 12, 12)
                    regions.display(ob, 'WIRE')
            for ob in list(bpy.context.selected_objects):
                ob.select_set(False)
            owner = next(ob for ob in scene.objects if ob.get('frelled_region'))
            owner.select_set(True)
            scene.view_layers[0].objects.active = owner
            bpy.context.view_layer.update()
            region_axes.generate(bpy.context)
            owner.select_set(False)
            p.preset = 'SCREEN'
            p.show_grid = False
            axes.capture_view(scene)
            axes.update(scene, force=True, reorient=True)
            check('Figures tab is on the left beneath Analysis', region.alignment == 'LEFT' and
                  region.active_panel_category == 'FITS Figures' and
                  viewer.figures.CLASSES[-1].bl_category == 'FITS Figures')
        elif stage == 1:
            screenshot('screen-panel')
            p.preset = 'PRINT'
        elif stage == 2:
            screenshot('print-panel')
            p.preset = 'CUSTOM'
            p.grid_colour = (.55,.55,.55)
            p.show_grid = True
        elif stage == 3:
            screenshot('custom-grid-panel')
            check('Runtime polling preserves selected preset, colours and grid', p.preset == 'CUSTOM' and view.overlay.show_floor)
            check('Font remains packed with independent region axes colours', p.font.packed_file and
                  region_axes.collections(scene)[0]['frelled_axes_appearance'][2:] != list(p.axes_colour))
            result = bpy.ops.frelled.figure_file('INVOKE_DEFAULT', filepath=str(OUT/'display.txt'))
            check('Display settings browser opens', result == {'RUNNING_MODAL'})
        elif stage == 4:
            w,a = browser()
            check('Display browser has the intended operator', a.spaces.active.active_operator.bl_idname == 'FRELLED_OT_figure_file')
            with bpy.context.temp_override(window=w, area=a):
                screenshot('settings-browser')
                bpy.ops.file.execute()
        elif stage == 5:
            check('Choosing a settings file updates the panel path', Path(p.settings_path) == OUT/'display.txt')
            result = bpy.ops.frelled.figure_font('INVOKE_DEFAULT', filepath='C:/Windows/Fonts/times.ttf')
            check('Font browser opens', result == {'RUNNING_MODAL'})
        elif stage == 6:
            w,a = browser()
            check('Font browser has the intended operator', a.spaces.active.active_operator.bl_idname == 'FRELLED_OT_figure_font')
            with bpy.context.temp_override(window=w, area=a):
                screenshot('font-browser')
                bpy.ops.file.execute()
        elif stage == 7:
            check('Native font browser applies the selected font to all text',
                  p.font and p.font.name.startswith('Times') and
                  all(ob.data.font == p.font for ob in scene.objects if ob.type == 'FONT'))
            p.preset = 'PRINT'
            p.show_grid = False
        elif stage == 8:
            screenshot('chosen-font-panel')
            check('Selectable defaults off after browser operations', not p.selectable)
            (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
            bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
            return None
        state['step'] += 1
        return 1.2
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
        return None

bpy.app.timers.register(step, first_interval=3.)
