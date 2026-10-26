"""Independent numerical reference for paired production Eevee stacks."""
from regression_paths import work as check_work
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=check_work('viewer-checks/components')
import viewer
from viewer import volumes,modes,geometry,transfer,palettes,jobs,runtime,spectral,components
viewer.register();bpy.ops.wm.open_mainfile(filepath=str(OUT/'components.blend'),use_scripts=False)
scene=bpy.context.scene;p=scene.frelled;modes.reopen(scene);p.spectral_stretch=1
for ob in list(scene.objects):
    if not ob.get('frelled_owner'):bpy.data.objects.remove(ob,do_unlink=True)
cam=bpy.data.cameras.new('Reference');camera=bpy.data.objects.new('Reference',cam);scene.collection.objects.link(camera);scene.camera=camera
cam.type='ORTHO';cam.sensor_fit='HORIZONTAL';cam.clip_end=1000
runtime.configure_render_defaults(scene);scene.render.engine='BLENDER_EEVEE';scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
def finish():
    while modes.active_build or jobs.active:modes.poll();jobs.poll_job()
def scalar(v,axis,i):
    s=np.flipud(np.asarray(Image.open(v['manifest']['projections'][axis][i]))).astype(float)/65535
    return s.T if axis=='ZY' else s
def rgb(v,s):
    b=v['banks']['3D'];prefix='colour' if b['independent_colours'] else 'live';log=b['colour_log'] if b['independent_colours'] else b['log_scale']
    c=np.clip((transfer.remap(s,v['manifest']['settings'],b[prefix+'_low'],b[prefix+'_high'],log)-.5)*b['contrast']+.5+b['brightness'],0,1)
    colour=np.repeat(c[...,None],3,axis=2) if b['scheme']=='GREY' else palettes.table(b['scheme'])[np.minimum((c*256).astype(int),255),:3]
    return colour*np.array(b['base_colour'])
def ref(axis,sign):
    items=volumes.entries(scene);main=components.main(scene,items);other=next((v for v in items if v['id']!=main['id'] and v['visible']),main)
    manifest=main['manifest'];sequence=list(range(len(manifest['indices'][axis])))
    if sign<0:sequence.reverse()
    out=None
    for i in sequence:
        s=scalar(main,axis,i);b=main['banks']['3D']
        intensity=transfer.remap(s,main['manifest']['settings'],b['live_low'],b['live_high'],b['log_scale'])
        alpha=np.clip((intensity-.5)*b['contrast']+.5+b['brightness'],0,1) if b['affect_transparency'] else intensity
        alpha*=b['opacity']*(s>0)*main['visible'];alpha*=alpha>=b['clip_alpha']
        colour=rgb(other,scalar(other,axis,i))
        if out is None:out=np.zeros((*s.shape,4))
        out[:,:,:3]=colour*alpha[:,:,None]+out[:,:,:3]*(1-alpha[:,:,None]);out[:,:,3]=alpha+out[:,:,3]*(1-alpha)
    if (axis=='XY' and sign>0) or (axis!='XY' and sign<0):out=out[:,::-1]
    return out
rows=[]
def render(label,axis='XY',sign=1):
    geometry.set_appearance(scene);volumes.stash(scene);volumes.update_all(scene);modes.project(scene,axis,sign<0)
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
main=components.main(scene,volumes.entries(scene));primary=main['id'];secondary=next(v['id'] for v in volumes.entries(scene) if v['id']!=primary)
def select(identity):volumes.select(scene,next(i for i,v in enumerate(volumes.entries(scene)) if v['id']==identity))
for axis in ('XY','XZ','ZY'):
    for sign in (1,-1):render(axis+'-'+str(sign),axis,sign)
select(secondary);base=render('base')
p.scheme='plasma';p.base_colour=(.5,.8,.9);p['colour_low']=.8;p['colour_high']=.1;p.colour_log=False
changed=render('colour_reversed');assert np.array_equal(base[:,:,3],changed[:,:,3])
p.opacity=0;p.clip_alpha=1;p.affect_transparency=True
unused=render('companion_opacity_ignored');assert np.array_equal(changed,unused)
volumes.visibility(scene,secondary,False);fallback=render('companion_disabled');assert np.array_equal(base[:,:,3],fallback[:,:,3])
volumes.visibility(scene,secondary,True)
select(primary);p['live_low']=.8;p['live_high']=.1;p.brightness=.12;p.contrast=1.4;p.clip_alpha=.1
render('main_reversed_adjusted')
volumes.visibility(scene,primary,False);hidden=render('main_hidden');assert not hidden.any()
volumes.visibility(scene,primary,True)
# Mode transitions must retain the exact 3D result.
before=render('before_2D');modes.request_mode(scene,'2D');finish();modes.request_mode(scene,'3D');finish()
after=render('after_2D');assert np.array_equal(before,after)
print('COMPONENT_RENDER_PASSED',flush=True)
