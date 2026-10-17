"""Visible compact panels, native console, coalesced changes and orbit checks."""
from pathlib import Path
import ctypes,json,sys,time,traceback
from math import pi
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/projection-switch'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,modes,geometry,runtime,ui
viewer.register()
scene=bpy.context.scene; p=scene.frelled; phase=0; report={}; started=time.monotonic()
def view(): return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def check():
    global phase
    try:
        assert time.monotonic()-started<120
        if phase==0:
            ctypes.windll.kernel32.GetConsoleWindow.restype=ctypes.c_void_p
            ctypes.windll.user32.IsWindowVisible.argtypes=[ctypes.c_void_p]
            handle=ctypes.windll.kernel32.GetConsoleWindow()
            report['console_visible']=bool(handle and ctypes.windll.user32.IsWindowVisible(handle))
            assert report['console_visible']
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            p.data_min=.001; p.data_max=1.; p.log_scale=True; p.sparse_factor=2
            for axis in ('xy','xz','zy'):
                setattr(p,'export_'+axis,False); setattr(p,'import_'+axis,True)
            jobs.start_job(scene,'export'); assert jobs.active['process'] is None
            phase=1
        elif phase==1 and jobs.active is None:
            assert modes.ready(scene,'3D'),p.status
            p.independent_colours=True; p.colour_log=False; p.scheme='viridis'
            p['colour_low']=.001; p['colour_high']=.15
            for axis in ('xy','xz','zy'): setattr(p,'export_'+axis,True)
            view().spaces.active.region_3d.view_rotation=Euler((.6,.2,.4)).to_quaternion()
            phase=2; return 3
        elif phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-refined-3D-ui.png'))
            p.show_fits=False
            view().spaces.active.region_3d.view_rotation=Euler((pi/2,0,0)).to_quaternion()
            phase=3
        elif phase==3:
            assert scene['frelled_projection']=='XZ'
            assert all(ob.hide_get() for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset'] for ob in c.objects)
            p.show_fits=True
            p['colour_low']=.15; p['colour_high']=.001
            phase=4; return 1
        elif phase==4:
            group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_mode','3D')=='3D')
            image=bpy.data.images[group['frelled_parameters']]
            assert image.pixels[2]>image.pixels[3]
            report['coalesced_reverse']=True; report['hidden_orbit_switch']=True
            bpy.ops.frelled.mode(target='2D'); phase=5
        elif phase==5 and modes.active_build is None:
            assert modes.ready(scene,'2D')
            view().spaces.active.region_3d.view_rotation=Euler((0,0,0)).to_quaternion()
            phase=6; return 1
        elif phase==6:
            assert scene['frelled_projection']=='XY'
            area=next(a for a in bpy.context.screen.areas if a.type=='DOPESHEET_EDITOR')
            report['first_frame']=scene.frame_current
            with bpy.context.temp_override(area=area): bpy.ops.screen.animation_play()
            phase=7; return .7
        elif phase==7:
            assert bpy.context.screen.is_animation_playing and report['first_frame']!=scene.frame_current
            modes.pause(scene)
            p.independent_colours=True
            bpy.utils.unregister_class(ui.FRELLED_PT_display_advanced)
            class FRELLED_PT_refined_preview(ui.ViewerPanel, bpy.types.Panel):
                bl_label='Advanced display controls'
                bl_order=3
                draw=ui.FRELLED_PT_display_advanced.draw
            bpy.utils.register_class(FRELLED_PT_refined_preview)
            phase=8; return 1
        elif phase==8:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-refined-2D-ui.png'))
            report.update(success=True,playback=True,independent_2d_controls=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender(); return None
        return .25
    except Exception:
        report['error']=traceback.format_exc(); print(report['error'],flush=True)
        (OUT/'gui.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(check,first_interval=3)

