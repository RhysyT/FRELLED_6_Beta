"""Disposable actual-panel screenshots with tiny component data."""
from pathlib import Path
import sys,time,json,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/components'
import viewer
from viewer import jobs,modes,volumes,geometry,ui,runtime
viewer.register()
bpy.utils.unregister_class(ui.FRELLED_PT_volumes);ui.FRELLED_PT_volumes.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_volumes)
phase=0;started=time.monotonic()
def tick():
    global phase
    try:
        assert time.monotonic()-started<150
        s=bpy.context.scene;p=s.frelled
        if jobs.active or modes.active_build:return .2
        a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        a.spaces.active.show_region_ui=True
        r=next(r for r in a.regions if r.type=='UI')
        with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
        if phase==0:
            # Append only the tested data scene, retaining the master's screen layout.
            with bpy.data.libraries.load(str(OUT/'components.blend')) as (src,dst):dst.scenes=[src.scenes[0]]
            bpy.context.window.scene=dst.scenes[0];s=dst.scenes[0];modes.reopen(s)
            for ob in list(s.objects):
                if not ob.get('frelled_owner'):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.frame_cube(s,modes.manifest(s)['shape'],first_import=True);phase=1;return 5
        if phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'panel-3D.png'))
            modes.request_mode(s,'2D');phase=2;return 2
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'panel-2D.png'))
            (OUT/'gui.json').write_text(json.dumps(dict(success=True,rows=len(p.volume_items))))
            bpy.ops.wm.quit_blender();return None
    except Exception:
        (OUT/'gui.json').write_text(json.dumps(dict(error=traceback.format_exc())));print(traceback.format_exc());bpy.ops.wm.quit_blender();return None
    return .2
bpy.app.timers.register(tick,first_interval=2)
