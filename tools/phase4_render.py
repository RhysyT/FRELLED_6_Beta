"""Conventional Eevee camera renders of native alternatives, outside FRELLED."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import phase4_feasibility as p
import bpy
from mathutils import Vector
import time

scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=800; scene.render.resolution_y=600; scene.render.resolution_percentage=100
scene.eevee.taa_render_samples=16
scene.view_settings.view_transform='Standard'
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0
results=[]
for mode in ('native_points','native_halos','native_vectors'):
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
    camera=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(camera); scene.camera=camera
    camera.location=(0,-8,5)
    camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'; camera.data.ortho_scale=8
    data=p.fixture(10000 if mode!='native_vectors' else 256,0)
    ob,billboard=p.native_build(mode,data); p.native_update(ob,mode,data)
    if billboard: billboard.inputs['Rotation'].default_value=camera.rotation_euler
    scene.render.filepath=str(p.OUT/(mode+'-camera.png'))
    started=time.perf_counter(); bpy.ops.render.render(write_still=True)
    results.append({'mode':mode,'count':len(data),'elapsed_seconds':time.perf_counter()-started,
                    'file':mode+'-camera.png','exists':Path(scene.render.filepath).is_file()})
p.emit('camera-renders.json',{'renders':results,'complete':True})
print('PHASE4_CAMERA_RENDERS_COMPLETE',flush=True)
