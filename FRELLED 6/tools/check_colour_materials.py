"""Palette sources, actual Eevee RGBA, shared opaque images and saved upgrades."""
from pathlib import Path
import importlib.util
import json
import sys
import numpy as np
import bpy
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/colour-2d'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry, palettes
viewer.register()
scene = bpy.context.scene
for ob in list(scene.objects):
    bpy.data.objects.remove(ob,do_unlink=True)
scene['frelled_dataset'] = 'colour-check'
scene['frelled_manifest'] = json.dumps(dict(source=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'),
                                         settings=dict(low=0.,high=1.,log=False)))
geometry.reset_live_range(scene)
props = scene.frelled
props.opacity = 1; props.brightness = 0; props.contrast = 1
group = geometry.appearance_group('colour-check',props)
opaque = geometry.appearance_group('colour-check',props,opaque=True)
path = OUT/'scalar-ramp.png'
values = np.rint(np.linspace(0,1,256)*65535).astype(np.uint16)
Image.fromarray(np.tile(values,(16,1))).save(path)
mat = geometry.material(str(path),'colour-check',group,0)
source_image = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE')
opaque_mat = geometry.material(None,'colour-check',opaque,0,image=source_image)
assert next(n.image for n in opaque_mat.node_tree.nodes if n.type=='TEX_IMAGE') is source_image
bpy.ops.mesh.primitive_plane_add(size=2)
plane = bpy.context.object; plane.scale.y = 16/256
plane.data.materials.append(mat)
cam = bpy.data.cameras.new('Palette camera')
ob = bpy.data.objects.new('Palette camera',cam); scene.collection.objects.link(ob)
ob.location = (0,0,2); cam.type='ORTHO'; cam.ortho_scale=2
scene.camera=ob
scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=1
scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'
scene.render.resolution_x=256; scene.render.resolution_y=16
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR'; scene.render.image_settings.color_mode='RGBA'
scene.render.image_settings.color_depth='32'

def render(label):
    geometry.set_appearance(scene)
    scene.render.filepath=str(OUT/(label+'.exr'))
    bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False)
    pixels=np.array(im.pixels[:]).reshape(16,256,4)[8]
    bpy.data.images.remove(im)
    return pixels

grey=render('grey-new')
# Render the preserved pre-change graph with the same image/material/camera.
spec=importlib.util.spec_from_file_location('viewer.baseline_geometry',OUT/'baseline/geometry.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
old_group=old.appearance_group('baseline-grey',props)
group_node=next(n for n in mat.node_tree.nodes if n.type=='GROUP')
group_node.node_tree=old_group
baseline=render('grey-baseline')
assert np.array_equal(grey,baseline),np.max(abs(grey-baseline))
group_node.node_tree=group
report={'grey_exact':True,'shared_image':True,'schemes':{}}
# Independently evaluate the copied reference's original custom definitions.
legacy=(ROOT.parent/'FRELLED_v5.0.2_reference/FRELLEDScripts/External_RenderImages.py').read_text()
section=legacy[legacy.index('# Define custom colourbars'):legacy.index('# Default is to use full sample')]
import matplotlib
from types import SimpleNamespace
registered={}
exec(section,dict(matplotlib=matplotlib,plt=SimpleNamespace(register_cmap=lambda cmap:registered.update({cmap.name:cmap}))))
panels=[]
for scheme,label,_,_ in palettes.ITEMS:
    props.scheme=scheme
    rgb=palettes.table(scheme)[:,:3]
    name='gray' if scheme=='GREY' else scheme
    ref=np.array((registered[name] if name in registered else matplotlib.colormaps[name])(np.linspace(0,1,256)))[:,:3]
    expected=np.where(ref<=.04045,ref/12.92,((ref+.055)/1.055)**2.4)
    assert np.allclose(rgb,expected,atol=2e-7)
    actual=render('palette-'+scheme)
    scalar=values.astype(float)/65535
    expected_rgb=np.repeat(scalar[:,None],3,axis=1) if scheme=='GREY' else rgb
    assert np.max(abs(actual[:,3]-grey[:,3]))<1e-6
    err=float(np.max(abs(actual[:,:3]-expected_rgb*scalar[:,None])))
    assert err<.003,(scheme,err)
    report['schemes'][scheme]=err
    # Opaque colour swatches for a legible review artifact.
    srgb=np.where(expected_rgb<=.0031308,12.92*expected_rgb,1.055*np.maximum(expected_rgb,0)**(1/2.4)-.055)
    panel=Image.new('RGB',(420,30),'#202020')
    ImageDraw.Draw(panel).text((6,8),label,fill='white')
    panel.paste(Image.fromarray(np.tile(np.uint8(np.clip(srgb,0,1)*255),(20,1,1))),(155,5))
    panels.append(panel)
sheet=Image.new('RGB',(840,30*14),'#202020')
for i,panel in enumerate(panels): sheet.paste(panel,((i//14)*420,(i%14)*30))
sheet.save(OUT/'palettes.png')
report['live_controls'] = []
for brightness,contrast,affect,opacity,clip,low,high in (
        (.1,1.,False,.4,.03,.1,.9), (-.2,2.,True,1.,.2,0.,1.),
        (.3,.5,True,.1,.03,.2,.8)):
    props.scheme='plasma'; props.brightness=brightness; props.contrast=contrast
    props.affect_transparency=affect; props.opacity=opacity; props.clip_alpha=clip
    props['live_low']=low; props['live_high']=high
    actual=render('live-colour-'+str(len(report['live_controls'])))
    remap=np.clip((scalar-low)/(high-low),0,1)
    adjusted=np.clip((remap-.5)*contrast+.5+brightness,0,1)
    alpha=(adjusted if affect else remap)*opacity*(scalar>0)
    alpha=alpha*(alpha>=clip)
    rgb=palettes.table('plasma')[np.minimum((adjusted*256).astype(int),255),:3]
    assert np.max(abs(actual[:,3]-alpha))<.003
    assert np.max(abs(actual[:,:3]-rgb*alpha[:,None]))<.003
    report['live_controls'].append(dict(brightness=brightness,contrast=contrast,
        affect=affect,opacity=opacity,clip=clip,low=low,high=high))
props['live_low']=0.; props['live_high']=1.; props.contrast=1
props.scheme='viridis'; props.opacity=.01; props.clip_alpha=.9; props.brightness=.4
plane.data.materials[0]=opaque_mat
pixels=render('opaque-viridis')
assert np.max(abs(pixels[:,3]-1))<1e-6
assert np.max(abs(pixels[0,:3]-palettes.table('viridis')[0,:3]))<.003
report['opaque_alpha_one_and_zero_minimum']=True
# Simulate old saved node groups and confirm rebuild preserves settings.
del group['frelled_appearance_version']
geometry.set_appearance(scene)
assert group['frelled_appearance_version']==2 and props.scheme=='viridis'
scene['frelled_viewer']=True
scene['frelled_code_root']=str(ROOT)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'colour-materials.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'colour-materials.blend'),use_scripts=False)
scene=bpy.context.scene
assert scene.frelled.scheme=='viridis'
loaded=next(im for im in bpy.data.images if im.get('frelled_palette')=='viridis')
assert np.max(abs(np.array(loaded.pixels[:]).reshape(256,4)-palettes.table('viridis')))<.00001
report['save_reopen_and_upgrade']=True
(OUT/'materials.json').write_text(json.dumps(report,indent=2))
print('COLOUR_MATERIAL_CHECKS_PASSED',flush=True)
