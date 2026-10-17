"""Real M33 imports and front-view stack composites for the reported ranges."""
from pathlib import Path
import sys,time,json
import numpy as np
from PIL import Image
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/live-log-m33'
import viewer
from viewer import jobs,modes,geometry,volumes,runtime
viewer.register();s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled;jobs.CACHE_ROOT=OUT/'cache'
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.sparse_factor=4;p.log_scale=True;p.data_max=100
for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,axis=='xy');setattr(p,'import_'+axis,axis=='xy')
cam=bpy.data.cameras.new('M33 front');camera=bpy.data.objects.new('M33 front',cam);s.collection.objects.link(camera);s.camera=camera
cam.type='ORTHO';cam.ortho_scale=300;cam.clip_end=5000;camera.location=(150,-1000,135)
camera.rotation_mode='QUATERNION';camera.rotation_quaternion=Matrix(((1,0,0),(0,0,1),(0,-1,0))).transposed().to_quaternion()
runtime.configure_render_defaults(s);s.render.engine='BLENDER_EEVEE';s.render.film_transparent=True
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.render.resolution_x=300;s.render.resolution_y=270;s.render.resolution_percentage=100
rows=[]
for a,label in [(0.,'standard'),(-1.,'negative_export')]:
    p.data_min=a;jobs.start_job(s,'export')
    limit=time.monotonic()+150
    while jobs.active:
        assert time.monotonic()<limit
        jobs.poll_job();time.sleep(.002)
    assert modes.manifest(s)['settings']['low']==a,p.status
    p['live_low']=.0001;p['live_high']=100.;p.opacity=.1;geometry.set_appearance(s);modes.project(s,'XY',True)
    paths=modes.manifest(s)['projections']['XY'];expected=np.zeros((270,300,4))
    k=abs(a)+1e-10
    for path in reversed(paths):
        scalar=np.flipud(np.array(Image.open(path))).astype(float)/65535
        decoded=np.exp(np.log(a+k)+scalar*(np.log(100+k)-np.log(a+k)))-k
        t=(np.log(np.clip(decoded,.0001,100))-np.log(.0001))/(np.log(100)-np.log(.0001))
        alpha=t*.1*(scalar>0)
        expected[:,:,:3]=t[:,:,None]*alpha[:,:,None]+expected[:,:,:3]*(1-alpha[:,:,None])
        expected[:,:,3]=alpha+expected[:,:,3]*(1-alpha)
    s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='32'
    s.render.filepath=str(OUT/(label+'-stack.exr'));bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(s.render.filepath,check_existing=False);actual=np.array(im.pixels[:]).reshape(270,300,4);bpy.data.images.remove(im)
    error=float(np.max(abs(actual-expected)));assert error<.007,(label,error)
    rows.append(dict(label=label,slices=len(paths),max_error=error))
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='8'
    bpy.data.images['Render Result'].save_render(str(OUT/(label+'-stack.png')),scene=s)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('M33-'+label+'.blend')))
(OUT/'stacks.json').write_text(json.dumps(rows,indent=2));print(rows,flush=True)
