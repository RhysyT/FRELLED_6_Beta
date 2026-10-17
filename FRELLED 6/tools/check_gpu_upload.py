"""Fresh viewer comparison of eager image upload and first projection draws."""
from pathlib import Path
import bpy,gpu,sys,json,time,traceback
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/gpu-preparation'
sys.path.insert(0,str(ROOT)); import viewer
from viewer import geometry,jobs,modes,runtime
viewer.register(); kind=sys.argv[sys.argv.index('--')+1]; report={'kind':kind}
def run():
    try:
        for callback in (runtime.setup,runtime.tick):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        scene=bpy.context.scene; scene['frelled_viewer']=True; p=scene.frelled
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D'); region=next(r for r in area.regions if r.type=='WINDOW')
        runtime.configure_render_defaults(scene)
        for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
        p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'); p.data_min=.001; p.data_max=1.; p.log_scale=True; p.sparse_factor=2
        for axis in ('xy','xz','zy'): setattr(p,'export_'+axis,False); setattr(p,'import_'+axis,True)
        jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
        jobs.start_job(scene,'export')
        while jobs.active: jobs.poll_job()
        assert modes.ready(scene,'3D'),p.status
        images=[im for im in bpy.data.images if im.get('frelled_owner')==scene['frelled_dataset']]
        report['images']=len(images)
        with bpy.context.temp_override(area=area,region=region):
            start=time.perf_counter()
            if kind in ('upload','offscreen','cycle'):
                for im in images:
                    tex=gpu.texture.from_image(im); assert tex.width==im.size[0] and tex.height==im.size[1]
            if kind=='offscreen':
                saved=scene.get('frelled_projection','XY')
                target=gpu.types.GPUOffScreen(64,64)
                try:
                    for axis in ('XY','XZ','ZY'):
                        geometry.apply_projection(scene,axis,False)
                        direction=Vector((0,0,0)); direction[geometry.AXES[axis]]=1
                        view=(Matrix.Translation(direction*8)@direction.to_track_quat('Z','Y').to_matrix().to_4x4()).inverted()
                        projection=Matrix(((.5,0,0,0),(0,.5,0,0),(0,0,-.020002,-1.0002),(0,0,0,1)))
                        target.draw_view3d(scene,bpy.context.view_layer,area.spaces.active,region,view,projection,draw_background=False)
                finally:
                    target.free(); geometry.apply_projection(scene,saved,False)
            if kind=='cycle':
                saved=scene.get('frelled_projection','XY'); rotation=area.spaces.active.region_3d.view_rotation.copy()
                try:
                    for cycle in range(2):
                        for axis in ('XY','XZ','ZY'):
                            geometry.apply_projection(scene,axis,False)
                            direction=Vector((0,0,0)); direction[geometry.AXES[axis]]=1
                            area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                            area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                finally:
                    area.spaces.active.region_3d.view_rotation=rotation; geometry.apply_projection(scene,saved,False)
            report['upload_ms']=(time.perf_counter()-start)*1000
            report['draws']=[]
            for cycle in range(2):
                for axis in ('XY','XZ','ZY'):
                    direction=Vector((0,0,0)); direction[geometry.AXES[axis]]=1
                    area.spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                    start=time.perf_counter(); geometry.apply_projection(scene,axis,False)
                    area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                    report['draws'].append(dict(cycle=cycle,projection=axis,ms=(time.perf_counter()-start)*1000))
        report['success']=True
    except Exception: report['error']=traceback.format_exc()
    (OUT/(kind+'.json')).write_text(json.dumps(report,indent=2)); print(report,flush=True)
    bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(run,first_interval=2)
