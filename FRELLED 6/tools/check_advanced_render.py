"""Actual Eevee transfer/alpha checks and opaque companion comparisons."""
from pathlib import Path
import importlib.util
import json
import sys
import numpy as np
import bpy
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/advanced/renders'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry,transfer,palettes
viewer.register()
scene=bpy.context.scene
for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
scene['frelled_dataset']='advanced-render'
settings=dict(low=.001,high=1.,log=False)
scene['frelled_manifest']=json.dumps(dict(settings=settings))
p=scene.frelled
geometry.reset_live_range(scene)
p.opacity=.6; p.affect_transparency=True
W,H=512,16
encoded=np.rint((np.arange(W)+.37)/W*65535).astype(np.uint16)
encoded[0]=0; encoded[-1]=65535
scalar=encoded.astype(float)/65535
path=OUT/'ramp.png'; Image.fromarray(np.tile(encoded,(H,1))).save(path)
group=geometry.appearance_group('advanced-render',p)
opaque=geometry.appearance_group('advanced-render',p,opaque=True)
mat=geometry.material(str(path),'advanced-render',group,0)
im=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
opaque_mat=geometry.material(None,'advanced-render',opaque,0,image=im)
bpy.ops.mesh.primitive_plane_add(size=2)
plane=bpy.context.object; plane.scale.y=H/W; plane.data.materials.append(mat)
cam=bpy.data.cameras.new('Transfer check'); ob=bpy.data.objects.new('Transfer check',cam); scene.collection.objects.link(ob)
ob.location=(0,0,2); cam.type='ORTHO'; cam.ortho_scale=2; scene.camera=ob
scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=1
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'
scene.render.resolution_x=W; scene.render.resolution_y=H; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR'; scene.render.image_settings.color_mode='RGBA'; scene.render.image_settings.color_depth='32'

def render(label):
    geometry.set_appearance(scene)
    scene.render.filepath=str(OUT/(label+'.exr'))
    bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(scene.render.filepath,check_existing=False)
    result=np.array(image.pixels[:]).reshape(H,W,4)[H//2]
    bpy.data.images.remove(image)
    return result

spec=importlib.util.spec_from_file_location('viewer.advanced_baseline_geometry',OUT.parent/'baseline/geometry.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
old_group=old.appearance_group('baseline',p)
node=next(n for n in mat.node_tree.nodes if n.type=='GROUP')
neutral=render('neutral-new')
node.node_tree=old_group
baseline=render('neutral-baseline')
assert np.array_equal(neutral,baseline),float(np.max(abs(neutral-baseline)))
node.node_tree=group
report={'neutral_pixel_identical':True,'cases':[]}
for case,(a,b,stored,target) in enumerate(((.001,1.,False,True),(.001,1.,True,False),
        (-.1,1.,False,True),(-.1,1.,True,False),(1.,1.0001,True,False),(1.,1.0001,False,True))):
    settings=dict(low=a,high=b,log=stored)
    scene['frelled_manifest']=json.dumps(dict(settings=settings))
    p.log_scale=target; p.independent_colours=False
    p['live_low']=a+.11*(b-a); p['live_high']=a+.9*(b-a)
    p.brightness=.07; p.contrast=1.2; p.opacity=.6; p.clip_alpha=.025
    p.scheme='GREY'
    pixels=render(f'case-{case}-linked')
    val=transfer.remap(scalar,settings,p['live_low'],p['live_high'],p.log_scale)
    adjusted=np.clip((val-.5)*p.contrast+.5+p.brightness,0,1)
    alpha=adjusted*p.opacity*(scalar>0); alpha*=alpha>=p.clip_alpha
    err=float(np.max(abs(pixels[:,3]-alpha)))
    rgb_err=float(np.max(abs(pixels[:,:3]-adjusted[:,None]*alpha[:,None])))
    assert err<.002 and rgb_err<.002,(case,err,rgb_err)
    p.independent_colours=True; p.colour_log=stored
    p['colour_low']=a+.03*(b-a); p['colour_high']=a+.7*(b-a); p.scheme='viridis'
    separate=render(f'case-{case}-separate')
    assert np.array_equal(pixels[:,3],separate[:,3]),case
    colour=transfer.remap(scalar,settings,p['colour_low'],p['colour_high'],p.colour_log)
    colour=np.clip((colour-.5)*p.contrast+.5+p.brightness,0,1)
    expected_rgb=palettes.table('viridis')[np.minimum((colour*256).astype(int),255),:3]
    err_separate=float(np.max(abs(separate[:,:3]-expected_rgb*alpha[:,None])))
    assert err_separate<.003,(case,err_separate)
    plane.data.materials[0]=opaque_mat
    actual=render(f'case-{case}-opaque')
    assert np.max(abs(actual[:,3]-1))<1e-6
    recipe=dict(low=p['colour_low'],high=p['colour_high'],log=p.colour_log,scheme=p.scheme,
                brightness=p.brightness,contrast=p.contrast,tint=list(p.base_colour))
    companion=transfer.colourize(scalar,settings,recipe)
    rgb=actual[:,:3]
    srgb=np.where(rgb<=.0031308,rgb*12.92,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
    rendered=np.rint(np.clip(srgb,0,1)*255).astype(np.uint8)
    difference=int(np.max(abs(rendered.astype(int)-companion.astype(int))))
    assert difference<=1,(case,difference)
    Image.fromarray(np.tile(companion,(32,1,1))).save(OUT/f'companion-{case}.png')
    report['cases'].append(dict(bounds=[a,b],stored_log=stored,live_log=target,alpha_error=err,
                               rgb_error=rgb_err,separate_error=err_separate,companion_counts=difference))
    plane.data.materials[0]=mat
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('ADVANCED_RENDER_PASSED',flush=True)
