"""Native Windows figure/sparse controls, help sizing and viewport export check."""
import json
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('minor')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import (runtime, figure_export, figure_blackground, panel_help, help_window_geometry,
                    ui, regions)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/minor.blend'), use_scripts=True)
scene = bpy.context.scene
cam = scene.camera
target = cam.get('frelled_camera_region')
checks = []
state = {'step': 0}

def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)


def step():
    try:
        i = state['step']
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            space = area.spaces.active
            sidebar = next(r for r in area.regions if r.type == 'UI')
            if i == 0:
                runtime.setup()
                for ob in bpy.context.selected_objects:
                    ob.select_set(False)
                target.select_set(True)
                bpy.context.view_layer.objects.active = target
                for c in scene.collection.children:
                    if c.get('frelled_axes') or c.get('frelled_region_axes'):
                        for ob in c.objects:
                            ob.hide_set(True)
                sidebar.active_panel_category = 'FITS Figures'
                figure_export.view(bpy.context, cam)
                cam.data.frelled_image.fov = 32
                space.overlay.show_overlays = False
                check('Image edit enters an orthographic figure camera',
                      space.region_3d.view_perspective == 'CAMERA' and cam.data.type == 'ORTHO')
            elif i == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'figure-panel.png'))
                figure_export.capture(bpy.context, cam, str(OUT/'viewport.png'), 'PNG')
                pixels = np.asarray(Image.open(OUT/'viewport.png').convert('RGB'))
                check('Native viewport export shows black backing and white outside',
                      pixels[128,190].max() < 5 and pixels[128,245].min() > 245)
                check('Native viewport export keeps translucent data visible',
                      pixels[128,128,0] > 100 and pixels[128,128,1:].max() < 5)
                state['help'] = panel_help.open_help(bpy.context, 'figures_image')[0].as_pointer()
            elif i == 2:
                help_window = next(w for w in bpy.context.window_manager.windows if w.as_pointer() == state['help'])
                handle = panel_help._native_handles[help_window.as_pointer()]
                monitor, rect = help_window_geometry.dimensions(handle)
                check('Windows help retains one-third screen width and half height',
                      abs((rect.right-rect.left)-(monitor.monitor.right-monitor.monitor.left)//3) <= 2 and
                      abs((rect.bottom-rect.top)-(monitor.monitor.bottom-monitor.monitor.top)//2) <= 2)
                help_area = help_window.screen.areas[0]
                with bpy.context.temp_override(window=help_window, area=help_area):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'help-window.png'))
                    bpy.ops.wm.window_close()
                # Expand only the affected panel for this disposable UI check.
                bpy.utils.unregister_class(ui.FRELLED_PT_advanced)
                ui.FRELLED_PT_advanced.bl_options = set()
                bpy.utils.register_class(ui.FRELLED_PT_advanced)
                sidebar.active_panel_category = 'FITS Display'
                space.region_3d.view_perspective = 'ORTHO'
                figure_blackground.sync(scene)
            elif i == 3:
                bpy.ops.screen.screenshot(filepath=str(OUT/'sparse-panel.png'))
                check('Backing stays hidden outside camera view', all(ob.hide_get() for ob in figure_blackground.objects(scene)))
                (OUT/'gui-checks.json').write_text(json.dumps({'passed':len(checks), 'checks':checks}, indent=2)+'\n')
                print(f'GUI RESULT: {len(checks)} passed', flush=True)
                bpy.ops.wm.quit_blender()
                return None
            state['step'] += 1
        return 2.
    except Exception:
        traceback.print_exc()
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(step, first_interval=3.)
