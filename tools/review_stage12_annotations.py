"""Isolated native panel screenshots, picking and region-delete undo checks."""
import json
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Annotations checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import region_annotations as ann, runtime
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/annotations.blend'), use_scripts=True)
checks = []
state = {'step': 0}

def check(label, condition):
    assert condition, label
    checks.append(label)

def select_owner(scene):
    for ob in list(bpy.context.selected_objects):
        ob.select_set(False)
    ob = scene.objects['RenamedOwner_001']
    ob.hide_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

def step():
    try:
        window = bpy.context.window_manager.windows[0]
        scene = window.scene
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        ui = next(r for r in area.regions if r.type == 'UI')
        view = area.spaces.active
        i = state['step']
        with bpy.context.temp_override(window=window, area=area, region=region):
            if i == 0:
                runtime.setup()
                view.show_region_toolbar = False
                ui.active_panel_category = 'FITS Figures'
                bpy.ops.view3d.view_axis(type='FRONT')
                view.region_3d.view_location = (12,0,-8)
                view.region_3d.view_distance = 42
                select_owner(scene)
                scene.frelled_annotations.kind = 'TEXT'
                check('Panel appears in Figures below Main display options',
                      ann.FRELLED_PT_annotations.bl_category == 'FITS Figures' and ann.FRELLED_PT_annotations.bl_order == 1)
            elif i == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel-text.png'))
                # Real viewport picking, with a point on the arrow shaft.
                ob = next(o for o in ann.objects(scene) if o['frelled_annotation'] == 'ARROW')
                point = ob.matrix_world @ Vector((0,-.2,0))
                coord = location_3d_to_region_2d(region, view.region_3d, point)
                bpy.ops.view3d.select(location=(int(coord.x),int(coord.y)))
                check('Arrow is mouse selectable in the viewport', ob.select_get())
                scene.frelled_annotations.kind = 'BEAM'
            elif i == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel-beam.png'))
                # Text glyph picking at a point inside the capital T.
                ob = next(o for o in ann.objects(scene) if o.type == 'FONT')
                point = ob.matrix_world @ Vector((.3,.65,0))
                coord = location_3d_to_region_2d(region, view.region_3d, point)
                bpy.ops.view3d.select(location=(int(coord.x),int(coord.y)))
                check('Text is mouse selectable in the viewport', ob.select_get())
                select_owner(scene)
                bpy.ops.ed.undo_push(message='Before native region deletion')
                bpy.ops.object.delete()
                bpy.ops.ed.undo_push(message='Native region deletion')
            elif i == 3:
                check('Runtime cleanup removes native-deleted owner annotations', len(ann.objects(scene)) == 1)
                bpy.ops.ed.undo()
            elif i == 4:
                check('Native delete undo restores parent and every annotation',
                      'RenamedOwner_001' in scene.objects and len(ann.objects(scene)) == 11)
                bpy.ops.ed.redo()
            elif i == 5:
                check('Native delete redo removes annotations again', len(ann.objects(scene)) == 1)
                bpy.ops.ed.undo()
            elif i == 6:
                select_owner(scene)
                bpy.ops.frelled.region(action='DELETE')
                bpy.ops.ed.undo_push(message='FRELLED region deletion')
            elif i == 7:
                check('FRELLED region delete removes associated annotations',len(ann.objects(scene)) == 1)
                bpy.ops.ed.undo()
            elif i == 8:
                check('FRELLED region delete undo restores annotations', len(ann.objects(scene)) == 11)
                scene.frelled_annotations.kind = 'TEXT'
                bpy.ops.screen.screenshot(filepath=str(OUT/'panel-restored.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
                return None
        state['step'] += 1
        return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.3)
        return None

bpy.app.timers.register(step, first_interval=3.)
