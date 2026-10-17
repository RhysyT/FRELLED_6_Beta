from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/multi-volume-refinements'
import viewer
from viewer import modes,volumes,geometry
viewer.register();bpy.ops.wm.open_mainfile(filepath=str(OUT/'three-samples-review.blend'),use_scripts=False)
s=bpy.context.scene;modes.reopen(s);geometry.apply_projection(s,'XY',True)
c=bpy.data.cameras.new('Sample inspection');o=bpy.data.objects.new('Sample inspection',c);s.collection.objects.link(o);s.camera=o
c.type='ORTHO';c.ortho_scale=300;c.clip_end=2000;o.location=(150,-500,135);o.rotation_euler=(Vector((150,135,135))-o.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='BLENDER_EEVEE';s.render.resolution_x=600;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.filepath=str(OUT/'sample-render.png');bpy.ops.render.render(write_still=True)
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            space=a.spaces.active
            print('SPACE',space.region_3d.view_matrix,space.region_3d.perspective_matrix, 'LOCAL',space.local_view,'CLIP',space.region_3d.use_clip_planes)
print('GROUPS',[(g.name,g.get('frelled_opaque'),list(g.nodes['Display parameters 0'].image.pixels[:])) for g in bpy.data.node_groups if g.get('frelled_owner')==s['frelled_dataset']])
