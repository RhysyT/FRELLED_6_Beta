"""Inspect actual M33 heightfield panel and both existing shading modes."""
from pathlib import Path
import sys,traceback
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/heightfields'
import viewer
from viewer import modes,ui,runtime
viewer.register()
bpy.utils.unregister_class(ui.FRELLED_PT_heightfields);ui.FRELLED_PT_heightfields.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_heightfields)
# Omit the already-inspected display panel in this disposable UI to fit all controls.
ui.FRELLED_PT_loading.poll=classmethod(lambda cls,context:False)
phase=0
def tick():
    global phase
    try:
        if phase==0:
            with bpy.data.libraries.load(str(OUT/'M33-heightfield.blend')) as (src,dst): dst.scenes=[src.scenes[0]]
            bpy.context.window.scene=dst.scenes[0];s=dst.scenes[0];modes.reopen(s)
            p=s.frelled;p.height_lock=False;modes.project(s,'XY');s.frame_set(40)
            p.height_lock=True;p.height_function='LOG';p.height_scale=4;p.height_limit=True;p.height_vertices=1000000
            runtime.setup()
            a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
            a.spaces.active.shading.type='SOLID'
            a.spaces.active.region_3d.view_rotation=Euler((1.05,0,.35),'XYZ').to_quaternion()
            a.spaces.active.region_3d.view_location=(150,140,135)
            a.spaces.active.region_3d.view_distance=620
            a.spaces.active.region_3d.view_perspective='ORTHO'
            phase=1;return 12
        if phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-heightfield-solid.png'))
            a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
            a.spaces.active.shading.type='MATERIAL';phase=2;return 15
        bpy.ops.screen.screenshot(filepath=str(OUT/'M33-heightfield-textured.png'))
        bpy.ops.wm.quit_blender();return None
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
