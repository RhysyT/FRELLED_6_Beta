"""M33-only numerical and Eevee checks for export-independent live logs."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import sys,json,copy
import numpy as np
from PIL import Image
from astropy.io import fits
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/live-log-m33');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import geometry,volumes,modes,transfer,fits_data,runtime
viewer.register();check_setup_project();scene=bpy.context.scene;p=scene.frelled
# Only actual M33 voxels, sparsely sampled from one sky plane.
source=check_input('M33.fits')
data=fits.getdata(source,memmap=False)[40,::8,::8].astype(float)
h,w=data.shape;shape=[1,h,w]
for ob in list(scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
cam=bpy.data.cameras.new('M33 check');camera=bpy.data.objects.new('M33 check',cam);scene.collection.objects.link(camera);scene.camera=camera
cam.type='ORTHO';cam.ortho_scale=w;cam.sensor_fit='HORIZONTAL'
camera.location=(w/2,-100,h/2);camera.rotation_mode='QUATERNION'
camera.rotation_quaternion=Matrix(((1,0,0),(0,0,1),(0,-1,0))).transposed().to_quaternion()
runtime.configure_render_defaults(scene);scene.render.engine='BLENDER_EEVEE';scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.render.resolution_x=w*4;scene.render.resolution_y=h*4;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
rows=[]
def ideal(values,low,high,log):
    if low==high:return np.zeros_like(values)
    a,b=sorted((low,high));x=np.clip(values,a,b)
    if log:
        start=a if a>0 else 1e-10
        t=np.log1p((x-a)/start)/np.log1p((b-a)/start)
    else:t=(x-a)/(b-a)
    return 1-t if low>high else t
def run(label,export_low,export_high,stored_log,low,high,log=True,colour=None,opaque=False):
    settings=dict(low=export_low,high=export_high,log=stored_log)
    encoded=fits_data.scale_cube(data[None],export_low,export_high,stored_log)[0]
    path=OUT/(label+'.png');Image.fromarray(np.flipud(encoded)).save(path)
    s=encoded.astype(float)/65535
    if stored_log:
        offset=abs(export_low)+1e-10 if export_low<=0 else 0.
        decoded=np.exp(np.log(export_low+offset)+s*(np.log(export_high+offset)-np.log(export_low+offset)))-offset
    else:decoded=export_low+s*(export_high-export_low)
    expected_t=ideal(decoded,low,high,log)
    np.testing.assert_allclose(transfer.remap(s,settings,low,high,log),expected_t,atol=2e-7)
    token=label;values=modes.snapshot(scene)
    values.update(live_low=low,live_high=high,colour_low=low,colour_high=high,log_scale=log,colour_log=log,
                  independent_colours=False,opacity=.4,scheme='GREY',brightness=0,contrast=1,affect_transparency=True,velocity_enabled=False)
    if colour:
        values.update(independent_colours=True,colour_low=colour[0],colour_high=colour[1],colour_log=colour[2])
    item=dict(id=label,banks={'3D':values},visible=True,manifest=dict(settings=settings,shape=shape))
    from types import SimpleNamespace
    group=geometry.appearance_group(token,SimpleNamespace(**values),opaque=opaque)
    volumes.update_group(group,item,'3D',1,scene=scene)
    mesh=geometry.owned(bpy.data.meshes.new(label),token);mesh.from_pydata(geometry.vertices('XY',0,shape),[],[(0,1,2,3)])
    uv=mesh.uv_layers.new(name='SliceUV')
    for i,pair in enumerate(geometry.UVS):uv.data[i].uv=pair
    ob=geometry.owned(bpy.data.objects.new(label,mesh),token);scene.collection.objects.link(ob)
    mat=geometry.material(str(path),token,group,0);mesh.materials.append(mat)
    scene.render.filepath=str(OUT/(label+'.exr'));bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    actual=np.array(image.pixels[:]).reshape(h*4,w*4,4)[2::4,2::4];bpy.data.images.remove(image)
    a=expected_t*.4*(s>0) if not opaque else np.ones_like(s)
    c=ideal(decoded,*colour) if colour else expected_t
    if opaque:c=c*(s>0)
    expected=np.concatenate([np.repeat((c*a)[...,None],3,axis=2),a[...,None]],axis=2)
    err=float(np.max(abs(actual-expected)))
    difference=abs(expected_t-ideal(data,low,high,log));finite=np.isfinite(data)
    rows.append(dict(label=label,render_error=err,quantization_transfer_error=float(np.max(difference[finite]))))
    (OUT/'renders.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True)
    assert err<.003,label
    geometry.dispose_dataset(token)
    return actual
for stored in (False,True):
    for a in (0.,-1.):run(f'positive_{stored}_{a}',a,100.,stored,.0001,100.)
for a in (-.01,-1.):
    run(f'negative_{a}',a,1.,False,-.001,.1)
    run(f'reversed_{a}',a,1.,True,.1,-.001)
run('linear',-1.,100.,False,.0001,.1,False)
run('small_span',-.01,.1,True,.0005,.0006)
run('equal',-1.,100.,True,.001,.001)
base=run('independent_base',-1.,100.,True,.0001,1.,colour=(.0001,.1,True))
changed=run('independent_colour',-1.,100.,True,.0001,1.,colour=(.1,-.001,True))
assert np.array_equal(base[:,:,3],changed[:,:,3])
run('opaque',-1.,100.,True,.0001,1.,colour=(.0001,.1,True),opaque=True)
# Isolate curve shape from the unavoidable 16-bit storage error using real M33 voxels.
x=data[np.isfinite(data)&(data>=.0001)&(data<=100)]
errors=[]
for a in (0.,-1.):
    for stored in (False,True):
        k=abs(a)+1e-10
        scalar=(np.log(x+k)-np.log(a+k))/(np.log(100+k)-np.log(a+k)) if stored else (x-a)/(100-a)
        actual=transfer.remap(scalar,dict(low=a,high=100.,log=stored),.0001,100.,True)
        errors.append(float(np.max(abs(actual-ideal(x,.0001,100.,True)))))
assert max(errors)<1e-9,errors
(OUT/'unquantized.json').write_text(json.dumps(dict(max_errors=errors)))
print('M33_LIVE_LOG_PASSED',flush=True)
