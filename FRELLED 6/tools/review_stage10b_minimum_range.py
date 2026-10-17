"""Check remembered Min restrictions with a native numeric mouse drag."""
from pathlib import Path
import bpy,sys,json,traceback
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10b/minimum-range-2026-10-13'
CONFIG=ROOT/'work/stage10b/final-2026-10-13/config'
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==CONFIG.resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import geometry,runtime
viewer.register()
state={'step':0};report={}
def check(name,value):
    assert value,name
    report[name]=True
def tick():
    try:
        w=bpy.context.window_manager.windows[0];s=w.scene;p=s.frelled
        area=next(a for a in w.screen.areas if a.type=='VIEW_3D')
        left=next(r for r in area.regions if r.type=='UI')
        step=state['step'];state['step']+=1
        if step==0:
            # Use a separate, empty display-state scene with an explicit 0–100
            # range. Stop the runtime's scientific polling for this UI fixture.
            if bpy.app.timers.is_registered(runtime.tick):bpy.app.timers.unregister(runtime.tick)
            s=bpy.data.scenes.new('Minimum drag check');w.scene=s;p=s.frelled
            s['frelled_viewer']=True;s['frelled_dataset']='drag-test'
            s['frelled_manifest']=json.dumps({'settings':{'low':0.,'high':100.}})
            p['live_low']=0.;p['live_high']=1.;p['colour_low']=0.;p['colour_high']=1.
            p.independent_colours=True;geometry.set_appearance(s)
            p['live_low']=2.;geometry.set_appearance(s)
            return 1
        if step==1:
            info=p.id_properties_ui('live_low').as_dict()
            check('typed_min_restricts_self',(info['soft_min'],info['soft_max'])==(2.,100.))
            info=p.id_properties_ui('live_high').as_dict()
            check('max_full_export_range',(info['soft_min'],info['soft_max'])==(0.,100.))
            # The full-width development template puts these controls at this
            # native row position. Hover and press need separate event passes.
            x=left.x+90;y=area.y+area.height-535
            state['drag']=(x,y)
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
            return .5
        x,y=state['drag']
        if step==2:
            w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y);return .5
        if step in (3,4):
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x+15*(step-2),y=y);return .5
        if step==5:
            w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x+30,y=y);return 1
        check('drag_above_floor',2.<p['live_low']<=100.)
        geometry.set_appearance(s)
        info=p.id_properties_ui('live_low').as_dict()
        check('floor_stays_typed_value',(info['soft_min'],info['soft_max'])==(2.,100.))
        check('max_value_unchanged',p['live_high']==1.)
        info=p.id_properties_ui('live_high').as_dict()
        check('max_range_unchanged',(info['soft_min'],info['soft_max'])==(0.,100.))
        report['minimum_after_drag']=p['live_low']
        with bpy.context.temp_override(window=w,area=area):
            bpy.ops.screen.screenshot(filepath=str(OUT/'minimum-drag.png'))
        (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
        viewer.unregister();bpy.ops.wm.quit_blender()
    except Exception:
        (OUT/'gui-failure.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick,first_interval=3)
