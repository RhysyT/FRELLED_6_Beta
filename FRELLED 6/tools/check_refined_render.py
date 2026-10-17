"""Render parity and independent reversed transfer checks for live parameters."""
from pathlib import Path
import importlib.util,json,sys
import numpy as np
import bpy
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/display-refinements/renders'
OUT.mkdir(parents=True,exist_ok=True); sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,transfer,palettes
viewer.register(); scene=bpy.context.scene
for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
scene['frelled_dataset']='refined-render'; scene['frelled_manifest']=json.dumps(dict(settings=dict(low=0.,high=1.,log=False)))
p=scene.frelled; geometry.reset_live_range(scene)
p.opacity=.6; p.brightness=0.; p.contrast=1.; p.affect_transparency=True
W,H=512,16
encoded=np.rint((np.arange(W)+.37)/W*65535).astype(np.uint16); encoded[0]=0; encoded[-1]=65535
scalar=encoded.astype(float)/65535
path=OUT/'ramp.png'; Image.fromarray(np.tile(encoded,(H,1))).save(path)
group=geometry.appearance_group('refined-render',p); opaque=geometry.appearance_group('refined-render',p,opaque=True)
mat=geometry.material(str(path),'refined-render',group,0)
im=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
opaque_mat=geometry.material(None,'refined-render',opaque,0,image=im)
bpy.ops.mesh.primitive_plane_add(size=2); plane=bpy.context.object; plane.scale.y=H/W; plane.data.materials.append(mat)
cam=bpy.data.cameras.new('Transfer check'); ob=bpy.data.objects.new('Transfer check',cam); scene.collection.objects.link(ob)
ob.location=(0,0,2); cam.type='ORTHO'; cam.ortho_scale=2; scene.camera=ob
scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=1; scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'
scene.render.resolution_x=W; scene.render.resolution_y=H; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR'; scene.render.image_settings.color_mode='RGBA'; scene.render.image_settings.color_depth='32'

def render(label):
    geometry.set_appearance(scene); scene.render.filepath=str(OUT/(label+'.exr')); bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=np.array(image.pixels[:]).reshape(H,W,4)[H//2]; bpy.data.images.remove(image); return pixels

spec=importlib.util.spec_from_file_location('viewer.pre_refinement_geometry',OUT.parent/'baseline/geometry.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
old_group=old.appearance_group('baseline',p)
node=next(n for n in mat.node_tree.nodes if n.type=='GROUP')
neutral=render('neutral-new'); node.node_tree=old_group; baseline=render('neutral-old')
assert np.array_equal(neutral,baseline),float(np.max(abs(neutral-baseline)))
node.node_tree=group
report={'neutral_pixel_identical':True,'cases':[]}
cases=[(0.,1.,False,False,False,False,.8,.2,.8,.2),
       (.001,1.,False,True,False,False,.8,.01,.8,.01),
       (-.1,1.,True,False,False,False,.8,-.05,.8,-.05),
       (.001,1.,True,True,True,False,.7,.01,.01,.8),
       (0.,1.,False,False,True,False,.2,.8,.8,.2),
       (-.1,1.,True,False,True,True,-.05,.8,.8,-.05),
       (0.,1.,False,False,False,False,.5,.5,.5,.5)]
for case,(a,b,stored,alpha_log,independent,colour_log,low,high,clow,chigh) in enumerate(cases):
    settings=dict(low=a,high=b,log=stored); scene['frelled_manifest']=json.dumps(dict(settings=settings))
    p.log_scale=alpha_log; p.independent_colours=independent; p.colour_log=colour_log
    p['live_low']=low; p['live_high']=high; p['colour_low']=clow; p['colour_high']=chigh
    p.brightness=0 if case<4 else .1; p.contrast=1 if case<4 else 1.3
    p.opacity=.6; p.clip_alpha=.025; p.scheme='GREY'
    actual=render(f'{case}-grey')
    assert p['live_low']==low and p['live_high']==high,(low,high,p['live_low'],p['live_high'])
    alpha=transfer.remap(scalar,settings,low,high,alpha_log)
    alpha=np.clip((alpha-.5)*p.contrast+.5+p.brightness,0,1)*p.opacity*(scalar>0)
    alpha*=alpha>=p.clip_alpha
    effective=(clow,chigh,colour_log) if independent else (low,high,alpha_log)
    colour=transfer.remap(scalar,settings,*effective)
    colour=np.clip((colour-.5)*p.contrast+.5+p.brightness,0,1)
    error=float(np.max(abs(actual[:,:3]-colour[:,None]*alpha[:,None])))
    alpha_error=float(np.max(abs(actual[:,3]-alpha)))
    assert max(error,alpha_error)<.002,(case,error,alpha_error)
    p.scheme='viridis'; p.base_colour=(.3,.6,.9)
    tinted=render(f'{case}-palette-tint')
    assert np.array_equal(actual[:,3],tinted[:,3]),case
    expected=palettes.table('viridis')[np.minimum((colour*256).astype(int),255),:3]*np.array(p.base_colour)
    assert np.max(abs(tinted[:,:3]-expected*alpha[:,None]))<.003
    plane.data.materials[0]=opaque_mat; opaque_pixels=render(f'{case}-opaque')
    expected[0]=palettes.table('viridis')[0,:3]*np.array(p.base_colour)
    assert np.max(abs(opaque_pixels[:,3]-1))<1e-6
    assert np.max(abs(opaque_pixels[:,:3]-expected))<.003
    plane.data.materials[0]=mat; p.base_colour=(1,1,1)
    report['cases'].append(dict(case=case,reversed_opacity=low>high,reversed_colour=effective[0]>effective[1],
        independent=independent,rgb_error=error,alpha_error=alpha_error))
(OUT/'checks.json').write_text(json.dumps(report,indent=2)); print('REFINED_RENDER_PASSED',flush=True)
