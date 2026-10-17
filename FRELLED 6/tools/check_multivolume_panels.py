"""Inspect the actual FRELLED panels in the development master's layout."""
from pathlib import Path
import sys,time,json,traceback
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/multi-volume-implementation'
import viewer
from viewer import jobs,modes,volumes,geometry,ui
viewer.register()
bpy.utils.unregister_class(ui.FRELLED_PT_volumes);ui.FRELLED_PT_volumes.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_volumes)
phase=0;started=time.monotonic()
def tick():
    global phase
    try:
        assert time.monotonic()-started<150
        s=bpy.context.scene;p=s.frelled
        if jobs.active or modes.active_build:return .15
        a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        r=next(r for r in a.regions if r.type=='UI')
        with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
        if phase==0:
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.data_min=.001;p.data_max=1;p.log_scale=True;p.sparse_factor=2
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,True)
            jobs.start_job(s,'export');phase=1
        elif phase==1:
            p.scheme='hot';bpy.ops.frelled.add_volume(filepath=p.filepath);bpy.ops.frelled.load_volume();phase=2
        elif phase==2:
            assert len(volumes.entries(s))==2
            p.volume_items[0].name='M33 bright';p.volume_items[1].name='M33 faint'
            p.scheme='cold';p['live_high']=.12;p.opacity=.05;p.spectral_stretch=3.75
            a.spaces.active.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y');phase=3;return .6
        elif phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-volume-panels-3D.png'))
            modes.request_mode(s,'2D');phase=4
        elif phase==4:
            p.volume_index=0;p.opacity=.65;p['live_high']=.2;phase=5;return .6
        elif phase==5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-volume-panels-2D.png'))
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-multi-review.blend'))
            (OUT/'panels.json').write_text(json.dumps(dict(success=True,category=r.active_panel_category,rows=len(p.volume_items),names=[v['name'] for v in volumes.entries(s)])))
            bpy.ops.wm.quit_blender();return None
        return .15
    except Exception:
        (OUT/'panels.json').write_text(json.dumps(dict(error=traceback.format_exc())));print(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
