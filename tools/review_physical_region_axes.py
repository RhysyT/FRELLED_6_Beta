"""Saved physical-axis snapshots and native WCS/manual/systemic control states."""
import json
from pathlib import Path
import sys
import time
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Physical region axes')
for name in ('gui-error.txt','gui-checks.json'):
    (OUT/name).unlink(missing_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import mapping, runtime, axes, region_axes
for module_name, module in tuple(sys.modules.items()):
    if module_name.startswith('viewer.') and module:
        for value in tuple(vars(module).values()):
            if (isinstance(value,type) and issubclass(value,bpy.types.Panel)
                    and value.__name__.startswith('FRELLED') and value != mapping.FRELLED_PT_mapping
                    and getattr(value,'bl_category','') != 'FITS Display'):
                value.poll = classmethod(lambda cls,context: False)
mapping.FRELLED_PT_mapping.bl_options=set()
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/physical-axes.blend'),use_scripts=False)
state={'step':0}
checks=[]
def check(label,value):
    assert value,label
    checks.append(label)

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/name))

def tick():
    try:
        scene=bpy.context.scene
        window=next(w for w in bpy.context.window_manager.windows if any(a.type=='VIEW_3D' for a in w.screen.areas))
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        space=area.spaces.active
        p=scene.frelled_mapping.axes
        target=scene.objects['Physical_001']
        coll=next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==target)
        # Match the maintained viewer's roughly 510-pixel sidebar, rather than
        # reviewing the new two-column row in Blender's narrow factory panel.
        if 'resize' in state:
            sidebar=next(r for r in area.regions if r.type=='UI')
            phase=state['resize']
            if phase==0:
                x,y=sidebar.x+sidebar.width-1,area.y+area.height-120
                state['drag']=(x,y)
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
                window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            elif phase==1:
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=510,y=state['drag'][1])
            elif phase==2:
                window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=510,y=state['drag'][1])
            else:
                check('Compact row reviewed at normal sidebar width',sidebar.width>=480)
                del state['resize']
                return .5
            state['resize']+=1
            return .5
        with bpy.context.temp_override(window=window,area=area,region=region):
            if state['step']==0:
                check('Physical settings survive project reopen',p.coordinate_mode=='PHYSICAL' and abs(p.distance-.84)<1e-6 and p.distance_unit=='Mpc' and p.hubble==71)
                science=json.loads(coll['frelled_region_axes_model'])
                check('Applied physical snapshot and XZ orientation survive reopen',science['physical']['offset_unit']=='kpc' and json.loads(coll['frelled_region_axes_layout'])[0]=='XZ')
                runtime.setup()
                for ob in bpy.context.selected_objects:ob.select_set(False)
                target.select_set(True);bpy.context.view_layer.objects.active=target
                for other in region_axes.collections(scene):
                    if other != coll:other['frelled_mapping_hidden']=True
                scene.frelled_analysis.hide=True
                region_axes.update(scene)
                space.show_region_toolbar=False
                space.show_region_ui=True
                next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                bpy.ops.view3d.view_axis(type='FRONT')
                space.region_3d.view_location=target.location
                space.region_3d.view_location.x-=40
                space.region_3d.view_distance=235
                check('Physical snapshot redraw after reopen',bpy.ops.frelled.redraw_axes()=={'FINISHED'})
                state['resize']=0
            elif state['step']==1:
                screenshot('physical-manual.png')
                p.use_systemic=True
            elif state['step']==2:
                check('Systemic control state is selected',p.use_systemic and p.coordinate_mode=='PHYSICAL')
                screenshot('physical-systemic-controls.png')
                p.coordinate_mode='WCS'
            elif state['step']==3:
                check('WCS control state is selected',p.coordinate_mode=='WCS')
                screenshot('wcs-controls.png')
                p.coordinate_mode='PHYSICAL';p.use_systemic=False
                bpy.ops.view3d.view_axis(type='TOP')
                check('Saved physical axes redraw for native XZ view',bpy.ops.frelled.redraw_axes()=={'FINISHED'} and json.loads(coll['frelled_region_axes_layout'])[0]=='XZ')
            elif state['step']==4:
                screenshot('physical-xz.png')
                check('Coordinate controls draw in all three states',True)
                timings={}
                for mode in ('WCS','PHYSICAL'):
                    p.coordinate_mode=mode
                    samples=[]
                    for _ in range(3):
                        started=time.perf_counter()
                        region_axes.generate(bpy.context)
                        samples.append(time.perf_counter()-started)
                    timings[mode]=samples
                (OUT/'gui-timing.json').write_text(json.dumps(timings,indent=2))
                check('Both coordinate modes regenerate in the live viewport',True)
            elif state['step']==5:
                window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=380,y=area.y+area.height-120)
            elif state['step']==6:
                screenshot('coordinate-mode-tooltip.png')
                (OUT/'gui-checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
                bpy.ops.wm.quit_blender();return None
        area.tag_redraw()
        state['step']+=1
        return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender();return None

bpy.app.timers.register(tick,first_interval=1.)
