"""Resize the native sidebar and test its T binding through Blender input events."""
from pathlib import Path
import json
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks'
phase=0
checks={}

def step():
    global phase
    window=bpy.context.window
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='UI')
    y=area.y+area.height-120
    x=region.x+region.width-1
    if phase==0:
        window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
    elif phase==1:
        window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
    elif phase==2:
        window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=510,y=y)
    elif phase==3:
        window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=510,y=y)
    elif phase==4:
        checks['sidebar_width']=region.width
        window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=900,y=y)
    elif phase==5:
        window.event_simulate(type='T',value='PRESS',x=900,y=y)
        window.event_simulate(type='T',value='RELEASE',x=900,y=y)
    elif phase==6:
        checks['t_hides_sidebar']=not area.spaces.active.show_region_ui
        window.event_simulate(type='T',value='PRESS',x=900,y=y)
        window.event_simulate(type='T',value='RELEASE',x=900,y=y)
    elif phase==7:
        checks['t_restores_sidebar']=area.spaces.active.show_region_ui
        checks['toolbar_stays_hidden']=not area.spaces.active.show_region_toolbar
        checks['left']=region.alignment=='LEFT'
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'))
        bpy.ops.screen.screenshot(filepath=str(OUT/'viewer-empty-final.png'))
        (OUT/'ui-checks.json').write_text(json.dumps(checks,indent=2))
        print('UI_CHECKS',checks,flush=True)
        bpy.ops.wm.quit_blender()
        return None
    phase+=1
    return .6

bpy.app.timers.register(step,first_interval=3)
