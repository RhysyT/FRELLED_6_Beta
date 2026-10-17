"""Render the tiny asymmetric fixture to test actual transparency and tint."""
from pathlib import Path
import sys
import bpy
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
scene=bpy.context.scene
for ob in list(scene.objects):
    if not ob.get('frelled_owner'):
        bpy.data.objects.remove(ob,do_unlink=True)
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=8
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0,0,0,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
cam=bpy.data.cameras.new('Check camera')
ob=bpy.data.objects.new('Check camera',cam);scene.collection.objects.link(ob)
ob.location=(0,0,1);cam.type='ORTHO';cam.ortho_scale=.06;cam.clip_start=.001
scene.camera=ob
scene.render.resolution_x=scene.render.resolution_y=64
scene.render.resolution_percentage=100
scene.render.dither_intensity=0
scene.render.image_settings.file_format='PNG'
viewer.geometry.apply_projection(scene,'XY',False)
OUT=ROOT/'work/viewer-checks'
arrays={}
for name,opacity,clip,colour in [('grey',.1,0,(1,1,1)),('zero',0,0,(1,1,1)),
                                ('clipped',.1,1,(1,1,1)),('red',.1,0,(1,0,0))]:
    scene.frelled.opacity=opacity;scene.frelled.clip_alpha=clip;scene.frelled.base_colour=colour
    path=OUT/f'appearance-{name}.png'
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    arrays[name]=np.array(Image.open(path))[...,:3].astype(int)
assert arrays['grey'].max()>0
assert arrays['zero'].max()==0
assert arrays['clipped'].max()==0
assert arrays['red'][...,0].max()>0 and arrays['red'][...,1:].max()==0
(OUT/'appearance-checks.json').write_text('{"success":true,"checks":["grey visible","opacity zero black","clip above all alpha black","red tint with zero green/blue"]}')
print('VIEWER_APPEARANCE_OK')
