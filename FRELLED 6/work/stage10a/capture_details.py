"""Capture the affected folded panels and Close tooltip only."""
from pathlib import Path
import sys,traceback,json
import bpy
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.context.preferences.view.show_tooltips=True
sys.path.insert(0,str(ROOT))
import viewer
from viewer import ui,runtime,catalogue_queries as q
ui.FRELLED_PT_velocity.bl_options=set()
ui.FRELLED_PT_heightfields.bl_options=set()
viewer.register()
bpy.context.scene['frelled_viewer']=True
phase=0
def click(x,y):
    window=bpy.context.window
    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
    window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
def capture(name): bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
def step():
    global phase
    try:
        window=bpy.context.window; scene=window.scene
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        sidebar=next(r for r in area.regions if r.type=='UI')
        if phase==0:
            runtime.setup(); sidebar.active_panel_category='FITS Display'
            scene['frelled_mode']='2D'
        elif phase==1:
            click(60,window.height-356)  # Fold Display controls to expose heightfield rows.
        elif phase==2:
            capture('heightfield-rows')
            click(60,window.height-323)  # Expand Multi-volume display.
        elif phase==3:
            capture('load-selected-file')
            with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
        elif phase==4:
            capture('query-final')
            r=next(iter(q._DIALOG_REGIONS.values()))
            # Popup includes margins. Footer sits about 25 pixels above its bottom edge.
            point=dict(x=r.x+r.width-140,y=r.y+42)
            (OUT/'tooltip-point.json').write_text(json.dumps(point))
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',**point)
        elif phase==5:
            point=json.loads((OUT/'tooltip-point.json').read_text()); point['x']+=1
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',**point)
            phase+=1; return 5
        elif phase==6:
            capture('close-tooltip-final')
            print('DETAIL_CAPTURES_OK',flush=True)
            bpy.ops.wm.quit_blender(); return None
        phase+=1
        return 1
    except Exception:
        print(traceback.format_exc(),flush=True)
        bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(step,first_interval=2)
