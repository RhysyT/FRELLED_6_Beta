"""Bounded Eevee reference checks for the v5 spectral branch."""
from pathlib import Path
import importlib.util,json,sys
import numpy as np
import bpy
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'work/viewer-checks/spectral-display/renders';OUT.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,transfer,palettes,modes,sampling
viewer.register();scene=bpy.context.scene
for ob in list(scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
token='spectral-render';scene['frelled_dataset']=token
W,H,NZ=128,16,8
encoded=np.rint((np.arange(W)+.37)/W*65535).astype(np.uint16);encoded[0]=0;encoded[-1]=65535
scalar=encoded.astype(float)/65535
path=OUT/'ramp.png';Image.fromarray(np.tile(encoded,(H,1))).save(path)
manifest=dict(version=2,success=True,shape=[NZ,H,W],projections={'XY':[str(path)]},indices={'XY':[0]},encoding=sampling.ENCODING,settings=dict(low=0.,high=1.,log=False))
scene['frelled_manifest']=json.dumps(manifest);p=scene.frelled;geometry.reset_live_range(scene)
p.opacity=.6;p.brightness=.1;p.contrast=1.2;p.scheme='viridis';p.base_colour=(.3,.6,.9)
groups={};mats={}
for mode in ('3D','2D'):
    groups[mode]=geometry.appearance_group(token,p,opaque=mode=='2D');groups[mode]['frelled_mode']=mode
    mats[mode]=geometry.material(str(path),token,groups[mode],0)
bpy.ops.mesh.primitive_plane_add(size=2);plane=bpy.context.object;plane.scale.y=H/W;plane.data.uv_layers.active.name='SliceUV'
uv=plane.data.uv_layers.new(name='FrelledSpectral')
for v,scalar_uv in zip(uv.data,plane.data.uv_layers['SliceUV'].data):v.uv=scalar_uv.uv
plane.data.materials.append(mats['3D'])
cam=bpy.data.cameras.new('Reference');ob=bpy.data.objects.new('Reference',cam);scene.collection.objects.link(ob);ob.location=(0,0,2);cam.type='ORTHO';cam.ortho_scale=2;scene.camera=ob
scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=1;scene.render.film_transparent=True
scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
scene.render.resolution_x=W;scene.render.resolution_y=H;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_mode='RGBA';scene.render.image_settings.color_depth='32'
def render(label,mode):
    scene['frelled_mode']=mode;plane.data.materials[0]=mats[mode];geometry.set_appearance(scene)
    scene.render.filepath=str(OUT/(label+'.exr'));bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False);pixels=np.array(image.pixels[:]).reshape(H,W,4)[H//2];bpy.data.images.remove(image);return pixels
spec=importlib.util.spec_from_file_location('viewer.pre_spectral_geometry',OUT.parent/'baseline/geometry.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
report={'neutral_pixel_identical':{},'cases':[]}
for mode in ('3D','2D'):
    normal=render('disabled-'+mode,mode)
    node=next(n for n in mats[mode].node_tree.nodes if n.type=='GROUP');node.node_tree=old.appearance_group('baseline-'+mode,p,opaque=mode=='2D')
    baseline=render('baseline-'+mode,mode);assert np.array_equal(normal,baseline),float(np.max(abs(normal-baseline)))
    report['neutral_pixel_identical'][mode]=True;node.node_tree=groups[mode]
    # Reconnecting a group restores its extra spectral input connection.
    sep=mats[mode].node_tree.nodes['Spectral coordinate X'];mats[mode].node_tree.links.new(sep.outputs[0],node.inputs['Spectral'])
cases=[(0,1,False,False,False,False,.05,.9,.2,.7,True),(-.1,1,True,False,True,True,-.05,.8,.7,.02,False),(.001,1,False,True,True,False,.02,.8,.8,.1,True),(.001,1,True,True,True,True,.8,.02,.01,.9,True)]
for ci,(a,b,stored,alog,ind,clog,low,high,clow,chigh,affect) in enumerate(cases):
    settings=dict(low=a,high=b,log=stored);manifest['settings']=settings;scene['frelled_manifest']=json.dumps(manifest);modes.forget(token)
    p.log_scale=alog;p.independent_colours=ind;p.colour_log=clog;p.affect_transparency=affect
    p['live_low']=low;p['live_high']=high;p['colour_low']=clow;p['colour_high']=chigh;p.clip_alpha=.025
    alpha=transfer.remap(scalar,settings,low,high,alog)
    if affect:alpha=np.clip((alpha-.5)*p.contrast+.5+p.brightness,0,1)
    alpha=alpha*p.opacity*(scalar>0);alpha*=alpha>=p.clip_alpha
    effective=(clow,chigh,clog) if ind else (low,high,alog)
    intensity=np.clip((transfer.remap(scalar,settings,*effective)-.5)*p.contrast+.5+p.brightness,0,1)*(scalar>0)
    p.velocity_enabled=False;off=render(f'{ci}-disabled','3D');p.velocity_enabled=True
    for scheme in ('jet','hot'):
        p.velocity_scheme=scheme
        channels=np.floor((np.arange(W)+.5)/W*NZ).astype(int)
        colour=palettes.table(scheme)[np.floor(channels/NZ*256).astype(int),:3]
        three=render(f'{ci}-{scheme}-3D','3D');two=render(f'{ci}-{scheme}-2D','2D')
        assert np.array_equal(three[:,3],off[:,3])
        error3=float(np.max(abs(three[:,:3]-colour*alpha[:,None])))
        error2=float(np.max(abs(two[:,:3]-colour*intensity[:,None])))
        assert error3<.002 and error2<.002,(ci,scheme,error3,error2)
        assert np.max(abs(three[:,3]-alpha))<.002 and np.all(two[:,3]==1)
        report['cases'].append(dict(case=ci,palette=scheme,rgb_3d=error3,rgb_2d=error2,alpha_identical=True))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('SPECTRAL_RENDER_PASSED',flush=True)
