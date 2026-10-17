"""Save a copy of the empty template with a usable native right-panel width."""
from pathlib import Path
import bpy,sys,json,traceback
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10b/final-2026-10-13'
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
state={'step':0}
def tick():
    try:
        w=bpy.context.window_manager.windows[0]
        area=next(a for a in w.screen.areas if a.type=='VIEW_3D')
        tools=next(r for r in area.regions if r.type=='TOOLS')
        step=state['step']; state['step']+=1
        if step==0:
            assert all(not s.get('frelled_dataset') and not len(s.objects) for s in bpy.data.scenes)
            viewer.runtime.configure_view(area)
            return 2
        if step==1:
            x,y=tools.x,tools.y+tools.height//2;state['drag']=(x,y)
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
            w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            return .5
        if step==2:
            x,y=state['drag']
            w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x-330,y=y)
            return .5
        if step==3:
            x,y=state['drag']
            w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x-330,y=y)
            return 2
        assert tools.width>=350 and tools.alignment=='RIGHT'
        with bpy.context.temp_override(window=w,area=area):
            bpy.ops.screen.screenshot(filepath=str(OUT/'template-panels.png'))
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'template-right-panels.blend'))
        (OUT/'template-checks.json').write_text(json.dumps({'empty':True,'right_width':tools.width,'left_width':next(r.width for r in area.regions if r.type=='UI')}))
        viewer.unregister();bpy.ops.wm.quit_blender()
    except Exception:
        (OUT/'template-failure.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick,first_interval=3)
