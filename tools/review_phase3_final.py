"""Native final side-label views and the empty prepared-animation field."""
import json
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT=work_paths.directory('Phase3 final checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==work_paths.root()/'config'
bpy.context.preferences.use_preferences_save=False
for name in ('gui-error.txt','gui-checks.json'):(OUT/name).unlink(missing_ok=True)
import viewer
from viewer import figure_export,display_animation,region_axes,runtime
keep=(figure_export.FRELLED_PT_figure_image,display_animation.FRELLED_PT_display_animation)
for module_name,module in tuple(sys.modules.items()):
    if module_name.startswith('viewer.') and module:
        for cls in tuple(vars(module).values()):
            if (isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and cls.__name__.startswith('FRELLED')
                    and cls not in keep and getattr(cls,'bl_category','')!='FITS Display'):
                cls.poll=classmethod(lambda klass,context:False)
display_animation.FRELLED_PT_display_animation.bl_options=set()
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/final-checks.blend'),use_scripts=False)
state={'step':0};checks=[]
def check(label,value):
    assert value,label
    checks.append(label)

def tick():
    try:
        scene=bpy.context.scene
        window=next(w for w in bpy.context.window_manager.windows if any(a.type=='VIEW_3D' for a in w.screen.areas))
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        sidebar=next(r for r in area.regions if r.type=='UI')
        space=area.spaces.active
        if 'resize' in state:
            phase=state['resize']
            if phase==0:
                x,y=sidebar.x+sidebar.width-1,area.y+area.height-120
                state['drag']=(x,y)
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
                window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            elif phase==1:window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=510,y=state['drag'][1])
            elif phase==2:window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=510,y=state['drag'][1])
            else:
                assert sidebar.width>=480
                del state['resize'];return .5
            state['resize']+=1;return .5
        with bpy.context.temp_override(window=window,area=area,region=region):
            step=state['step']
            if step==0:
                check('Side labels saved and reopened',scene.frelled_image.bottom_left)
                runtime.setup()
                target=scene.objects['Final_001']
                for ob in bpy.context.selected_objects:ob.select_set(False)
                target.select_set(True);window.view_layer.objects.active=target
                scene.objects['Final_002']['frelled_figure_hidden']=True
                for coll in region_axes.collections(scene):
                    if coll.get('frelled_mapping_region')!=target:coll['frelled_mapping_hidden']=True
                scene.frelled_analysis.hide=True;region_axes.update(scene)
                space.show_region_ui=True;space.show_region_toolbar=False
                sidebar.active_panel_category='FITS Figures'
                bpy.ops.view3d.view_axis(type='FRONT')
                space.region_3d.view_location=target.location-(space.region_3d.view_rotation@Vector((40,0,0)))
                space.region_3d.view_distance=235
                check('Native XY redraw finishes',bpy.ops.frelled.redraw_axes()=={'FINISHED'})
                state['resize']=0
            elif step==1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'side-labels-xy.png'))
                check('Placeholder stays out of saved settings after drawing',scene.frelled_display_animation.package=='')
                bpy.ops.view3d.view_axis(type='TOP')
                space.region_3d.view_location=scene.objects['Final_001'].location-(space.region_3d.view_rotation@Vector((40,0,0)))
                check('Native XZ redraw finishes',bpy.ops.frelled.redraw_axes()=={'FINISHED'})
            elif step==2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'side-labels-xz.png'))
                bpy.ops.view3d.view_axis(type='RIGHT')
                space.region_3d.view_location=scene.objects['Final_001'].location-(space.region_3d.view_rotation@Vector((40,0,0)))
                check('Native ZY redraw finishes',bpy.ops.frelled.redraw_axes()=={'FINISHED'})
            elif step==3:
                bpy.ops.screen.screenshot(filepath=str(OUT/'side-labels-zy.png'))
                check('Placeholder stays empty across redraws',scene.frelled_display_animation.package=='')
                (OUT/'gui-checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
                bpy.ops.wm.quit_blender();return None
        area.tag_redraw();state['step']+=1;return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender();return None

bpy.app.timers.register(tick,first_interval=1.)
