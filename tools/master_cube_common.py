"""Helpers for blank masters and small/moderate FITS loading only."""
import numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'feasibility/reusable_masters'
CAPACITY=8000
AXES={'XY':2,'XZ':1,'ZY':0}
UVS=((0,0),(1,0),(1,1),(0,1))
DATASETS={
    'M33':dict(source=ROOT/'FRELLED_v5.0.2_reference/M33.fits',shape=(80,270,300),low=.001,high=1.,log=True),
    'NGC2903':dict(source=ROOT/'NGC2903_CO_21_p2_SN.fits',shape=(221,1102,816),low=1.,high=5.,log=False),
}

def material_template():
    import bpy
    mat=bpy.data.materials.new('Temporary node template')
    mat.use_nodes=True
    mat.surface_render_method='BLENDED'
    mat.use_transparency_overlap=True
    mat.use_backface_culling=False
    mat.use_transparent_shadow=False
    nodes=mat.node_tree.nodes
    nodes.clear()
    tex=nodes.new('ShaderNodeTexImage')
    tex.name='Slice Image'
    tex.interpolation='Closest'
    tex.extension='CLIP'
    emission=nodes.new('ShaderNodeEmission')
    emission.inputs['Strength'].default_value=1
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    opacity=nodes.new('ShaderNodeMath')
    opacity.name='Maximum Slice Opacity'
    opacity.operation='MULTIPLY'
    opacity.inputs[1].default_value=.1
    mix=nodes.new('ShaderNodeMixShader')
    output=nodes.new('ShaderNodeOutputMaterial')
    links=mat.node_tree.links
    links.new(tex.outputs['Color'],emission.inputs['Color'])
    links.new(tex.outputs['Color'],opacity.inputs[0])
    links.new(opacity.outputs[0],mix.inputs[0])
    links.new(transparent.outputs[0],mix.inputs[1])
    links.new(emission.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],output.inputs['Surface'])
    return mat

def setup_view(scene,shape):
    import bpy
    from mathutils import Vector
    scene.render.engine='BLENDER_EEVEE'
    scene.eevee.taa_samples=32
    scene.eevee.taa_render_samples=64
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.render.resolution_percentage=100
    world=bpy.data.worlds.get('Black') or bpy.data.worlds.new('Black')
    world.use_nodes=True
    world.node_tree.nodes['Background'].inputs['Color'].default_value=(0,0,0,1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value=0
    scene.world=world
    rotation=(-Vector((3.2,-4.5,6))).to_track_quat('-Z','Y')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                s=area.spaces.active
                s.shading.type='MATERIAL'
                s.shading.use_scene_world=s.shading.use_scene_lights=True
                s.overlay.show_overlays=s.overlay.show_outline_selected=True
                s.overlay.show_floor=s.overlay.show_axis_x=s.overlay.show_axis_y=False
                s.overlay.show_axis_z=s.overlay.show_extras=False
                s.region_3d.view_location=(0,0,0)
                s.region_3d.view_distance=max(shape)*.01*1.75
                s.region_3d.view_rotation=rotation
                s.region_3d.view_perspective='ORTHO'

def check_masters():
    import bpy
    holding=bpy.data.scenes['Master Holding']
    assert len(holding.objects) in (3,6)
    mats=set()
    for ob in holding.objects:
        assert len(ob.data.polygons)==CAPACITY
        assert len(ob.data.vertices)==CAPACITY*4
        assert len(ob.data.materials)==CAPACITY
        normal=AXES[ob['projection']]
        for face in ob.data.polygons:
            original=ob.data.materials[face.material_index]['slice_index']
            assert all(abs(ob.data.vertices[v].co[normal]-original)<1e-5 for v in face.vertices)
        for mat in ob.data.materials:
            assert mat.node_tree.nodes['Slice Image'].image is None
            assert abs(mat.node_tree.nodes['Maximum Slice Opacity'].inputs[1].default_value-.1)<1e-6
            mats.add(mat)
    assert len(mats)==CAPACITY*3
    return dict(objects=len(holding.objects),unique_blank_materials=len(mats),faces_per_object=CAPACITY)
