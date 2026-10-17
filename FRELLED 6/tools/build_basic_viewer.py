"""Build the empty development viewer, without touching saved preferences."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
scene = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob,do_unlink=True)
scene.name = 'FRELLED 3D'
scene['frelled_viewer'] = True
scene.render.engine = 'BLENDER_EEVEE'
viewer.runtime.configure_render_defaults(scene)
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
world = bpy.data.worlds.new('FRELLED black background')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(0,0,0,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
scene.world=world
workspace=bpy.context.workspace
workspace.name='FRELLED'
bpy.data.batch_remove(ids=[ws for ws in bpy.data.workspaces if ws != workspace])
# Screen joins require GUI redraws; finalize_viewer_layout.py performs them.
screen=bpy.context.screen
for area in screen.areas:
    if area.type=='VIEW_3D':
        viewer.runtime.configure_view(area)
        region=area.spaces.active.region_3d
        region.view_rotation=(-Vector((3.2,-4.5,6))).to_track_quat('-Z','Y')
        region.view_perspective='ORTHO'
        region.view_location=(0,0,0)
        region.view_distance=6
bootstrap=bpy.data.texts.new('FRELLED_startup.py')
bootstrap.write((ROOT / 'viewer/startup.py').read_text(encoding='utf-8'))
scene['frelled_code_root'] = str(ROOT)
bootstrap.use_module=True
info=bpy.data.texts.new('FRELLED_README.txt')
info.write('Use Open_FRELLED_v6.0.0_dev.cmd to enable this project startup script.\n'
           'T toggles FITS Display. Select FITS, choose levels, then Load data.\n'
           'Range and Log scale apply on Load data. Opacity, Clip Alpha and colour are live.\n'
           'Keep the viewer folder and work/viewer-cache with saved development files.\n')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'))
print('FRELLED_VIEWER_BUILT',[(a.type,a.width,a.height) for a in screen.areas],flush=True)
