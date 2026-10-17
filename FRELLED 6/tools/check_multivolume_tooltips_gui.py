"""Check the actual updated panel without loading data or changing saved layouts."""
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/multi-volume-memory-basic'
import viewer
viewer.register()
def open_panel():
    a=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    r=next(r for r in a.regions if r.type=='UI')
    with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
    for value in ('PRESS','RELEASE'):
        bpy.context.window.event_simulate(type='LEFTMOUSE',value=value,x=53,y=659)
    bpy.app.timers.register(capture,first_interval=1)
    return None
def capture():
    bpy.ops.screen.screenshot(filepath=str(OUT/'tooltips-panel.png'))
    bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(open_panel,first_interval=2)
