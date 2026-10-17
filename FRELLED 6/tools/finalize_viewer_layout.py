"""Complete screen joins in a live GUI, where Blender updates area geometry."""
from pathlib import Path
import bpy
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
stage=0

def step():
    global stage
    screen=bpy.context.window.screen
    if stage==0:
        others=[a for a in screen.areas if a.type!='VIEW_3D' and a.width>0 and a.height>0]
        if others:
            with bpy.context.temp_override(area=others[0]):
                bpy.ops.screen.area_close()
            return .5
        stage=1
    if stage==1:
        area=next(a for a in screen.areas if a.type=='VIEW_3D')
        with bpy.context.temp_override(area=area):
            bpy.ops.screen.area_split(direction='HORIZONTAL',factor=.08)
        stage=2
        return .5
    if stage==2:
        bottom=min(screen.areas,key=lambda a:a.y)
        bottom.type='DOPESHEET_EDITOR'
        bottom.ui_type='TIMELINE'
        for area in screen.areas:
            if area.type=='VIEW_3D':
                viewer.runtime.configure_view(area)
        stage=3
        return 1
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'))
    print('LAYOUT_READY',[(a.type,a.width,a.height) for a in screen.areas],flush=True)
    return None

bpy.app.timers.register(step,first_interval=2)
