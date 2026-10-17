"""Inspect actual hover text; use a disposable scene and isolated preferences."""
from pathlib import Path
import sys,json,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/tooltip-titles';OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import ui,modes
viewer.register()
bpy.utils.unregister_class(ui.FRELLED_PT_volumes);ui.FRELLED_PT_volumes.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_volumes)
phase=0
targets=[('add',478,424),('remove',478,450),('up',478,481),('down',478,506),('browser',478,538),('path',220,538)]
def tick():
    global phase
    try:
        if phase==0:
            with bpy.data.libraries.load(str(ROOT/'work/viewer-checks/components/components.blend')) as (src,dst):dst.scenes=[src.scenes[0]]
            bpy.context.window.scene=dst.scenes[0];s=dst.scenes[0];s['frelled_components']=False;modes.reopen(s)
            a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
            a.spaces.active.show_region_ui=True
            r=next(r for r in a.regions if r.type=='UI')
            with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
            phase=1;return 2
        if phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'layout.png'))
        index=(phase-1)//2
        if index>=len(targets):bpy.ops.wm.quit_blender();return None
        name,x,y=targets[index]
        if phase%2:
            bpy.context.window.cursor_warp(x,bpy.context.window.height-y)
            phase+=1;return 2
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        bpy.context.window.cursor_warp(800,200)
        phase+=1;return .8
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
