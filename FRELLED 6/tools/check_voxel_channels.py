"""Channel-labelled sparse cube, original UV orientation and both viewing sides."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import sys,json,uuid
import bpy,numpy as np
from PIL import Image
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];OUT=check_work('viewer-checks/voxel-coordinates/channels');OUT.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,modes,sampling,palettes,spectral
viewer.register();check_setup_project();scene=bpy.context.scene
for ob in list(scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
shape=[6,8,10];nz,ny,nx=shape
cube=np.broadcast_to(np.rint((np.arange(nz)+1)/8*65535).astype(np.uint16)[:,None,None],shape)
ix=sampling.indices(shape,2);paths={}
for axis,indices in ix.items():
    paths[axis]=[]
    for i in indices:
        data={'XY':lambda:cube[i,:,:],'XZ':lambda:cube[:,i,:],'ZY':lambda:cube[:,:,i]}[axis]()
        path=OUT/f'{axis}_{i:05d}.png';Image.fromarray(np.flipud(data).copy()).save(path);paths[axis].append(str(path))
m=dict(version=2,success=True,shape=shape,indices=ix,projections=paths,encoding=sampling.ENCODING,settings=dict(low=0.,high=1.,log=False))
token=uuid.uuid4().hex;scene['frelled_viewer']=True;scene['frelled_dataset']=token;scene['frelled_manifest']=json.dumps(m)
p=scene.frelled;p.velocity_enabled=True;p.velocity_scheme='jet';p.opacity=1;p.affect_transparency=False
geometry.reset_live_range(scene)
for mode in ('3D','2D'):list(geometry.build_cube(scene,m,token,mode))
cam=bpy.data.cameras.new('Channel reference');ob=bpy.data.objects.new('Channel reference',cam);scene.collection.objects.link(ob);cam.type='ORTHO';scene.camera=ob
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=1;scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
report=[]
for mode in ('3D','2D'):
    scene['frelled_mode']=mode;p['live_high']=.01 if mode=='3D' else 1.
    for axis in ('XY','XZ','ZY'):
        frames=(1,len(ix['XY'])) if mode=='2D' and axis=='XY' else (1,)
        for frame in frames:
            for stretch in (1.,2.5):
                p.spectral_stretch=stretch
                for sign in (1,-1):
                    modes.project(scene,axis,sign<0)
                    if mode=='2D':scene.frame_set(frame)
                    geometry.set_appearance(scene)
                    normal=Vector((0,0,0));normal[geometry.AXES[axis]]=sign
                    up=Vector((0,0,1)) if axis in ('XY','ZY') else Vector((0,1,0));right=up.cross(normal)
                    ob.matrix_world=Matrix((right,up,normal)).transposed().to_4x4();ob.location=Vector(spectral.centre(shape,stretch))+normal*100
                    width=nx if axis!='ZY' else nz*stretch;height=ny if axis in ('XY','ZY') else nz*stretch
                    W,H=int(width*8),int(height*8);scene.render.resolution_x=W;scene.render.resolution_y=H;cam.ortho_scale=max(width,height)
                    label=f'{mode}-{axis}-{frame}-{stretch}-{sign}';scene.render.filepath=str(OUT/(label+'.exr'));bpy.ops.render.render(write_still=True)
                    image=bpy.data.images.load(scene.render.filepath,check_existing=False);pixels=np.array(image.pixels[:]).reshape(H,W,4);bpy.data.images.remove(image)
                    channels=([ix['XY'][frame-1]] if mode=='2D' else [ix['XY'][-1 if sign>0 else 0]]) if axis=='XY' else list(range(nz))
                    for k in channels:
                        point=Vector((nx/2,(k if axis=='XY' else k+.5)*stretch,ny/2));uv=world_to_camera_view(scene,ob,point)
                        x,y=int(uv.x*W),int(uv.y*H);actual=pixels[y,x]
                        expected=palettes.table('jet')[int(k/nz*256),:3].copy()
                        if mode=='2D':expected*=float(cube[k,0,0])/65535
                        error=float(np.max(abs(actual[:3]-expected)));assert error<.002 and abs(actual[3]-1)<1e-6,(label,k,actual,expected,error)
                    report.append(dict(view=label,channels=channels))
(OUT/'checks.json').write_text(json.dumps(dict(cases=report,voxel_centres_agree=True),indent=2));print('SPECTRAL_CHANNELS_PASSED',flush=True)
