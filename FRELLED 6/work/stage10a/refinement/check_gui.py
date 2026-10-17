"""Check the reviewed alignments and timeline on the saved viewer layout."""
from pathlib import Path
import sys,json,traceback
import bpy
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(ROOT))
import viewer
from viewer import ui,runtime
ui.FRELLED_PT_velocity.bl_options=set()
ui.FRELLED_PT_heightfields.bl_options=set()
for module in (viewer.navigation,viewer.regions,viewer.mapping,viewer.surveys,
               viewer.queries,viewer.query_import,viewer.fits_export,viewer.spectrum_ui):
    for cls in module.CLASSES:
        if issubclass(cls,bpy.types.Panel): cls.bl_options={'DEFAULT_CLOSED'}
viewer.register()
if bpy.app.timers.is_registered(runtime.setup): bpy.app.timers.unregister(runtime.setup)
scene=bpy.context.scene
scene['frelled_viewer']=True
phase=0
report={}
def timeline(): return next(a for a in bpy.context.screen.areas if a.ui_type=='TIMELINE')
def size():
    area=timeline()
    return dict(area=area.height,header=next(r.height for r in area.regions if r.type=='HEADER'),
                body=next(r.height for r in area.regions if r.type=='WINDOW'))
def capture(name): bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
def click(x,y):
    window=bpy.context.window
    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
    window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
def step():
    global phase
    try:
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        sidebar=next(r for r in area.regions if r.type=='UI')
        if phase==0:
            report['before']=size()
            report['ui_scale']=bpy.context.preferences.system.ui_scale
            capture('timeline-before')
            runtime.setup()
            phase=2; return 1
        elif phase==2:
            report['after']=size()
            assert report['after']['body']>=round(1.8*report['after']['header'])
            assert report['after']['body']>report['before']['body']
            # Exercise editor-boundary operations during startup, before pointer
            # interaction populates Blender's active screen-region state.
            t=timeline()
            with bpy.context.temp_override(window=window,area=t,region=next(r for r in t.regions if r.type=='WINDOW')):
                bpy.ops.screen.area_move(x=t.x+t.width//2,y=t.y+t.height,delta=30)
            phase=21; return 1
        elif phase==21:
            report['larger_before']=size()
            runtime.configure_timeline(window,timeline())
            phase=22; return 1
        elif phase==22:
            report['larger_after']=size()
            assert report['larger_after']==report['larger_before']
            t=timeline()
            with bpy.context.temp_override(window=window,area=t,region=next(r for r in t.regions if r.type=='WINDOW')):
                bpy.ops.screen.area_move(x=t.x+t.width//2,y=t.y+t.height,delta=-30)
            phase=23; return 1
        elif phase==23:
            sidebar.active_panel_category='FITS Display'
            scene['frelled_mode']='2D'
            phase=3; return 1
        elif phase==3:
            click(60,window.height-356)  # Fold the tall Display controls panel.
        elif phase==4:
            capture('display-alignments')
            sidebar.active_panel_category='FITS Analysis'
        elif phase==5:
            capture('analysis-alignments')
            runtime.configure_timeline(window,timeline())
        elif phase==6:
            report['repeat']=size()
            assert report['repeat']==report['after'],'Already-enlarged timeline changed again'
            report['passed']=True
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            print('REFINEMENT_GUI_OK',report,flush=True)
            bpy.ops.wm.quit_blender(); return None
        phase+=1; return 1
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        print(report['failure'],flush=True)
        bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(step,first_interval=2)
