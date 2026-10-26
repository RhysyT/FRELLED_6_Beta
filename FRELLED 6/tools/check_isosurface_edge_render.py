"""Tiny material-only Eevee render: rim must have more alpha than face-on."""
from regression_paths import work as check_work
from pathlib import Path
import sys,json
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/isosurfaces');OUT.mkdir(parents=True,exist_ok=True)
from viewer import isosurfaces
s=bpy.context.scene
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24)
sphere=bpy.context.object
mat=bpy.data.materials.new('Isosurface edge check');sphere.data.materials.append(mat)
mat.use_nodes=True;mat.node_tree.nodes.clear()
surface=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled');surface.name='Surface'
surface.inputs['Base Color'].default_value=(1,1,1,1)
surface.inputs['Emission Color'].default_value=(1,1,1,1)
surface.inputs['Emission Strength'].default_value=1
out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(surface.outputs['BSDF'],out.inputs['Surface'])
isosurfaces.ensure_edge_shader(mat)
mat.node_tree.nodes['View opacity'].inputs[0].default_value=.6
mat.surface_render_method='BLENDED'
cam_data=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cam_data);s.collection.objects.link(cam)
cam.location=(0,-5,0);cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO';cam_data.ortho_scale=2.6;s.camera=cam
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=4
s.render.resolution_x=96;s.render.resolution_y=96;s.render.resolution_percentage=100
s.render.film_transparent=True;s.render.image_settings.file_format='PNG'
s.render.filepath=str(OUT/'edge-opacity.png')
s.view_settings.view_transform='Standard'
bpy.ops.render.render(write_still=True)
with Image.open(OUT/'edge-opacity.png') as image:
    rgba=np.asarray(image)
centre=float(rgba[48,48,3])/255;rim=float(rgba[48,76,3])/255
assert rim>centre+.05,(centre,rim)
(OUT/'edge-render.json').write_text(json.dumps({'centre_alpha':centre,'rim_alpha':rim,'resolution':[96,96],'samples':4},indent=2))
print('EDGE_RENDER',centre,rim)
