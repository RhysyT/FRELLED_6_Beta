"""Float64 compositing reference for actual production multi-volume meshes."""
from regression_paths import work as check_work
from pathlib import Path
import sys,json,time
import numpy as np
from PIL import Image
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=check_work('viewer-checks/multi-volume-implementation')
if '--' in sys.argv:OUT=Path(sys.argv[-1])
import viewer
from viewer import volumes,modes,geometry,transfer,palettes,jobs,runtime,spectral
viewer.register();bpy.ops.wm.open_mainfile(filepath=str(OUT/'multiple.blend'),use_scripts=False)
scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene);p.spectral_stretch=1
for ob in list(scene.objects):
    if not ob.get('frelled_owner'):bpy.data.objects.remove(ob,do_unlink=True)
cam=bpy.data.cameras.new('Numerical reference');camera=bpy.data.objects.new('Numerical reference',cam);scene.collection.objects.link(camera);scene.camera=camera
cam.type='ORTHO';cam.sensor_fit='HORIZONTAL';cam.clip_end=1000
runtime.configure_render_defaults(scene);scene.render.engine='BLENDER_EEVEE';scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
def finish():
    while modes.active_build or jobs.active:modes.poll();jobs.poll_job()
def ref(axis,sign):
    items=volumes.entries(scene);mode=modes.current(scene);manifest=items[0]['manifest'];n=len(manifest['indices'][axis])
    sequence=list(range(n)) if mode=='3D' else [scene.frame_current-1]
    if sign<0:sequence.reverse()
    out=None
    for i in sequence:
        for v in reversed(items):
            s=np.flipud(np.asarray(Image.open(v['manifest']['projections'][axis][i]))).astype(float)/65535
            if axis=='ZY':s=s.T
            b=v['banks'][mode];settings=v['manifest']['settings']
            intensity=transfer.remap(s,settings,b['live_low'],b['live_high'],b['log_scale'])
            alpha=np.clip((intensity-.5)*b['contrast']+.5+b['brightness'],0,1) if b['affect_transparency'] else intensity
            alpha*=b['opacity']*(s>0)*v['visible'];alpha*=alpha>=b['clip_alpha']
            prefix='colour' if b['independent_colours'] else 'live';log=b['colour_log'] if b['independent_colours'] else b['log_scale']
            c=np.clip((transfer.remap(s,settings,b[prefix+'_low'],b[prefix+'_high'],log)-.5)*b['contrast']+.5+b['brightness'],0,1)
            rgb=np.repeat(c[...,None],3,axis=2) if b['scheme']=='GREY' else palettes.table(b['scheme'])[np.minimum((c*256).astype(int),255),:3]
            rgb=rgb*np.array(b['base_colour'])
            if out is None:out=np.zeros((*s.shape,4))
            out[:,:,:3]=rgb*alpha[:,:,None]+out[:,:,:3]*(1-alpha[:,:,None]);out[:,:,3]=alpha+out[:,:,3]*(1-alpha)
    if (axis=='XY' and sign>0) or (axis!='XY' and sign<0):out=out[:,::-1]
    return out
rows=[]
def render(label,axis,sign):
    volumes.stash(scene);geometry.set_appearance(scene)
    modes.project(scene,axis,sign<0)
    normal=Vector((0,0,0));normal[geometry.AXES[axis]]=sign;up=Vector((0,1,0)) if axis=='XZ' else Vector((0,0,1));right=up.cross(normal)
    camera.rotation_mode='QUATERNION';camera.rotation_quaternion=Matrix((right,up,normal)).transposed().to_quaternion();camera.location=Vector(spectral.centre(modes.manifest(scene)['shape'],1))+normal*100
    expected=ref(axis,sign);h,w=expected.shape[:2];cam.ortho_scale=w
    scene.render.resolution_x=w*16;scene.render.resolution_y=h*16;scene.render.resolution_percentage=100
    dest=OUT/'renders';dest.mkdir(exist_ok=True);scene.render.filepath=str(dest/(label+'.exr'));bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False);actual=np.array(image.pixels[:]).reshape(h*16,w*16,4)[8::16,8::16];bpy.data.images.remove(image)
    d=abs(actual-expected);row=dict(label=label,max_rgb=float(d[:,:,:3].max()),max_alpha=float(d[:,:,3].max()))
    rows.append(row);(OUT/'renders.json').write_text(json.dumps(rows,indent=2));print(row,flush=True)
    assert d.max()<.007,row
    return actual
for mode in ('3D','2D'):
    modes.request_mode(scene,mode);finish()
    for axis in ('XY','XZ','ZY'):
        for sign in (1,-1):render(mode+'-'+axis+'-'+str(sign),axis,sign)
    base=render(mode+'-base','XY',1)
    p.independent_colours=True;p.scheme='plasma';p['colour_low']=.2;p['colour_high']=.7;p.colour_log=not p.colour_log
    changed=render(mode+'-colour','XY',1);assert np.array_equal(base[:,:,3],changed[:,:,3])
    volumes.visibility(scene,volumes.active(scene)['id'],False);render(mode+'-hidden','XY',1)
    volumes.visibility(scene,volumes.active(scene)['id'],True)
    p['live_low']=.8;p['live_high']=.1;render(mode+'-reverse','XY',1)
print('MULTIVOLUME_RENDER_PASSED',flush=True)
