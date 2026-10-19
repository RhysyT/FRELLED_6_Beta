"""Isolated Stage 13 panel and persistent visibility Undo/Redo review."""
import json
from pathlib import Path
import sys
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Region figures checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import region_figures as management, regions, axes, runtime
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/region-figures.blend'),use_scripts=True)
checks = []
state = {'step':0}

def check(label,condition):
    assert condition,label
    checks.append(label)

def select(scene,*names):
    for ob in list(bpy.context.selected_objects):
        ob.select_set(False)
    for name in names:
        scene.objects[name].select_set(True)
    bpy.context.view_layer.objects.active = scene.objects[names[0]] if names else None

def capture(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def step():
    try:
        scene = bpy.context.scene
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        ui = next(r for r in area.regions if r.type == 'UI')
        view = area.spaces.active
        first,second,third = [scene.objects[f'Figures_{i:03}'] for i in range(1,4)]
        i = state['step']
        with bpy.context.temp_override(window=window,area=area,region=region):
            if i == 0:
                runtime.setup()
                management.action(bpy.context,'REVEAL')
                view.show_region_toolbar = False
                ui.active_panel_category = 'FITS Figures'
                bpy.ops.view3d.view_axis(type='FRONT')
                nz,ny,nx = axes.model(scene)['shape']
                view.region_3d.view_location = (nx*.5,nz*.5,ny*.5)
                view.region_3d.view_distance = nx*.8
                select(scene,'Figures_001')
                bpy.ops.ed.undo_push(message='Before Focus')
                check('Stage 13 panel is below Region annotations in Figures', management.FRELLED_PT_region_figures.bl_order == 2 and
                      management.FRELLED_PT_region_figures.bl_category == 'FITS Figures')
            elif i == 1:
                capture('panel')
                bpy.ops.frelled.region_figures(action='FOCUS')
                bpy.ops.ed.undo_push(message='Focus')
            elif i == 2:
                parts,_ = management.components(scene,{second,third})
                check('Focus persists through GUI runtime updates', not first.hide_render and second.hide_render and third.hide_render and
                      all(ob.hide_render and ob.hide_get() for ob in parts))
                capture('focus')
                bpy.ops.ed.undo()
            elif i == 3:
                check('Focus Undo restores other region components', all(not ob.hide_render for ob in (first,second,third)))
                select(scene,'Figures_001','Figures_003')
                bpy.ops.frelled.region_figures(action='HIDE')
                bpy.ops.ed.undo_push(message='Hide selected')
            elif i == 4:
                check('Hide this one handles multiple regions in the GUI', first.hide_render and third.hide_render and not second.hide_render)
                capture('hide-selected')
                bpy.ops.ed.undo()
            elif i == 5:
                check('Hide Undo restores selected region components', all(not ob.hide_render for ob in (first,second,third)))
                select(scene,'Figures_001','Figures_002','Figures_003')
                bpy.ops.frelled.region_figures(action='HIDE')
                bpy.ops.ed.undo_push(message='Hide all selected')
            elif i == 6:
                select(scene)
                bpy.ops.frelled.region_figures(action='REVEAL')
                bpy.ops.ed.undo_push(message='Reveal everything')
            elif i == 7:
                check('Reveal works with no selection and persists through GUI runtime',all(not ob.hide_render for ob in (first,second,third)))
                capture('reveal')
                bpy.ops.ed.undo()
            elif i == 8:
                check('Reveal Undo restores hidden regions',all(ob.hide_render for ob in (first,second,third)))
                bpy.ops.ed.redo()
            elif i == 9:
                check('Reveal Redo restores visible regions',all(not ob.hide_render for ob in (first,second,third)))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
                return None
        state['step'] += 1
        return 1.2
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=3)
