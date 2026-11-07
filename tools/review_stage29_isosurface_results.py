"""Actual WholeCube/M33 0.01 isosurface results, Save results and safety panel."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from regression_paths import input_fits
import viewer
from viewer import flux_sum as flux, isosurfaces, project_folder, regions, runtime, work_paths

OUT = work_paths.directory('Stage29 isosurface results')
BASELINE = os.environ.get('FRELLED_REPRO_BASELINE') == '1'
checks, snapshots, bounds, saves = [], [], [], []
original_invoke = flux.FRELLED_OT_flux_results.invoke
def record_invoke(self, context, event):
    result = original_invoke(self, context, event)
    snapshots.append(json.loads(self.snapshot))
    return result
flux.FRELLED_OT_flux_results.invoke = record_invoke
original_draw = flux.FRELLED_OT_flux_results.draw
def record_draw(self, context):
    original_draw(self, context)
    if context.region_popup:
        r = context.region_popup
        bounds.append((r.x, r.y, r.width, r.height))
flux.FRELLED_OT_flux_results.draw = record_draw
original_save = flux.FRELLED_OT_flux_results_save.invoke
def record_save(self, context, event):
    saves.append(json.loads(self.snapshot))
    return original_save(self, context, event)
flux.FRELLED_OT_flux_results_save.invoke = record_save
# Show the actual safety-panel layout at a readable sidebar-equivalent width.
viewer.safety_limits.FRELLED_PT_safety_limits.bl_ui_units_x = 34

bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
viewer.register()

def check(label, value):
    assert value, label
    checks.append(label)

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def scenario():
    yield 2.
    scene, window = bpy.context.scene, bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
    scene.frelled_analysis.filepath = str(input_fits('AGESM33_Smaller.fits'))
    scene.frelled_regions.shape = 'WHOLE_CUBE'
    owner = regions.add(bpy.context)
    p = scene.frelled_mapping.isosurfaces
    p.scaling = 'ACTUAL'
    p.minimum = p.maximum = .01
    isosurfaces.generate(bpy.context)
    surface = next(ob for ob in scene.objects if 'frelled_isosurface_level' in ob)
    for ob in bpy.context.selected_objects: ob.select_set(False)
    surface.hide_set(False)
    surface.select_set(True)
    bpy.context.view_layer.objects.active = surface
    area.spaces.active.region_3d.view_location = Vector(owner.location)
    area.spaces.active.region_3d.view_distance = 350
    window.cursor_warp(800, 450)
    yield .5
    with bpy.context.temp_override(window=window, area=area):
        check('M33 WholeCube Arbitrary calculation finishes', bpy.ops.frelled.mapping_placeholder(action='ARBITRARY') == {'FINISHED'})
    yield 1.
    result = json.loads(surface['frelled_flux_result'])
    check('M33 threshold sum selects 162706 finite voxels', result['voxel_count'] == 162706)
    check('Isosurface and parent both retain the calculated result', json.loads(owner['frelled_flux_result']) == result)
    screenshot('baseline-empty-popup' if BASELINE else 'm33-isosurface-results')
    (OUT/'popup-bounds.json').write_text(json.dumps(bounds))
    if BASELINE:
        (OUT/'baseline.json').write_text(json.dumps(dict(result=result, popup=snapshots[-1]), indent=2))
        check('Reproduced empty popup despite a completed sum', not snapshots[-1]['results'])
        (OUT/'baseline-checks.json').write_text(json.dumps(checks, indent=2))
        bpy.ops.wm.quit_blender()
        return
    check('Automatic popup contains the selected isosurface result', len(snapshots[-1]['results']) == 1 and snapshots[-1]['results'][0]['result'] == result)
    # Native popup bounds are zero during its Python draw callback. Coordinates
    # established from the inspected 1600 x 982 capture put Save at (840, 944).
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=840, y=window.height-944)
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=840, y=window.height-944)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=840, y=window.height-944)
    yield 1.
    browsers = [(w, a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'FILE_BROWSER']
    check('Native Save results opens the file browser with the displayed snapshot', len(browsers) == 1 and saves[-1] == snapshots[-1])
    w, a = browsers[0]
    a.spaces.active.params.directory = str(OUT).encode()
    a.spaces.active.params.filename = 'M33_isosurface_flux.txt'
    with bpy.context.temp_override(window=w, area=a):
        screenshot('m33-save-results')
        bpy.ops.file.execute()
    yield 1.
    target = OUT/'M33_isosurface_flux.txt'
    check('Native export writes exactly the displayed isosurface result', target.read_text(encoding='ascii') == flux.results_text(snapshots[-1]))
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')
    yield .3
    window.cursor_warp(800, 450)
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.wm.call_panel(name='FRELLED_PT_safety_limits', keep_open=True)
    yield 1.
    screenshot('point-cloud-safety-limit')
    check('Point cloud voxel control has its own default and soft maximum', scene.frelled_safety.point_cloud_voxels == 1_000_000 and scene.frelled_safety.bl_rna.properties['point_cloud_voxels'].soft_max == 10_000_000)
    (OUT/'checks.json').write_text(json.dumps(checks, indent=2))
    print('ISOSURFACE_RESULTS_GUI_PASSED', len(checks), flush=True)
    bpy.ops.wm.quit_blender()

steps = scenario()
def advance():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(advance, first_interval=1.)
