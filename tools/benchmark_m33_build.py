"""Build one of three controlled M33 imports in a fresh Blender process.

-- --method independent|joined|edit_mesh --repeat N
Times do not include launching Blender; saving is reported separately.
"""
import time
START = time.perf_counter()
import argparse
import sys
import json
from pathlib import Path
import bpy
import bmesh
import numpy as np
from PIL import Image
from astropy.io import fits
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument('--method', required=True, choices=['independent', 'joined', 'edit_mesh'])
parser.add_argument('--repeat', type=int, default=1)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root = Path(__file__).resolve().parents[1]
out = root/'feasibility/m33_imports'
dest = out/args.method
dest.mkdir(parents=True, exist_ok=True)
texture_dir = dest/'textures16'
texture_dir.mkdir(exist_ok=True)
times = {'python_imports_and_setup': time.perf_counter()-START}

def stamp(name, start):
    times[name] = times.get(name, 0) + time.perf_counter()-start

t = time.perf_counter()
with fits.open(root/'FRELLED_v5.0.2_reference/M33.fits', mode='readonly') as hdus:
    raw = hdus[0].data.astype(np.float64)
stamp('fits_read', t)
t = time.perf_counter()
valid = np.isfinite(raw) & (raw > 0.001)
scaled = np.zeros(raw.shape, dtype=np.float64)
scaled[valid] = np.clip((np.log10(raw[valid])+3)/3, 0, 1)
encoded = np.rint(scaled*65535).astype(np.uint16)
stamp('transfer_and_quantization', t)
nz, ny, nx = raw.shape

t = time.perf_counter()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'M33 - '+args.method
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_samples = 32
scene.eevee.taa_render_samples = 64
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.render.resolution_x = scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
world = bpy.data.worlds.new('Black - no lighting')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0,0,0,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
scene.world = world
scene['m33_material_test'] = True
scene['m33_projection'] = 'M33_XY'
scene['import_method'] = args.method
scene['transfer_function'] = 's=clip((log10(value)+3)/3,0,1); invalid/below cutoff=0; grey=s; alpha=s'
stamp('scene_setup', t)

def make_material(image):
    mat = bpy.data.materials.new(image.name)
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'
    mat.use_transparency_overlap = True
    mat.use_backface_culling = False
    mat.use_transparent_shadow = False
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Closest'
    tex.extension = 'CLIP'
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Strength'].default_value = 1
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    output = nodes.new('ShaderNodeOutputMaterial')
    links = mat.node_tree.links
    links.new(tex.outputs['Color'], emission.inputs['Color'])
    links.new(tex.outputs['Color'], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    return mat

def geometry(projection, index):
    if projection == 'XY':
        vertices = [(-nx/2,-ny/2,0),(nx/2,-ny/2,0),(nx/2,ny/2,0),(-nx/2,ny/2,0)]
        origin = (0,0,index-(nz-1)/2)
    elif projection == 'XZ':
        vertices = [(-nx/2,0,-nz/2),(nx/2,0,-nz/2),(nx/2,0,nz/2),(-nx/2,0,nz/2)]
        origin = (0,index-(ny-1)/2,0)
    else:
        vertices = [(0,-ny/2,-nz/2),(0,ny/2,-nz/2),(0,ny/2,nz/2),(0,-ny/2,nz/2)]
        origin = (index-(nx-1)/2,0,0)
    return vertices, origin

UVS = [(0,0),(1,0),(1,1),(0,1)]
for projection, axis, count in [('XY',0,nz),('XZ',1,ny),('ZY',2,nx)]:
    coll = bpy.data.collections.new('M33_'+projection)
    scene.collection.children.link(coll)
    materials = []
    for index in range(count):
        t = time.perf_counter()
        filename = texture_dir/f'{projection}_{index:03d}.png'
        Image.fromarray(np.flipud(np.take(encoded,index,axis=axis)).copy()).save(filename)
        stamp('png_generation', t)
        t = time.perf_counter()
        image = bpy.data.images.load(str(filename), check_existing=False)
        image.name = f'{projection}_{index:03d}_16bit'
        image.colorspace_settings.name = 'Non-Color'
        image.use_half_precision = False
        image.alpha_mode = 'NONE'
        # Force decoding consistently, rather than deferring most reads to GPU upload.
        _ = image.pixels[0]
        image.pack()
        image.filepath = '//textures16/'+filename.name
        stamp('image_load_decode_pack', t)
        t = time.perf_counter()
        materials.append(make_material(image))
        stamp('material_nodes', t)

    t = time.perf_counter()
    if args.method in ('independent', 'joined'):
        for index, mat in enumerate(materials):
            vertices, origin = geometry(projection,index)
            mesh = bpy.data.meshes.new(mat.name)
            mesh.from_pydata([tuple(x*.01 for x in v) for v in vertices], [], [(0,1,2,3)])
            uv = mesh.uv_layers.new(name='SliceUV')
            for loop, coord in zip(uv.data, UVS):
                loop.uv = coord
            mesh.materials.append(mat)
            ob = bpy.data.objects.new(mat.name,mesh)
            ob.location = tuple(x*.01 for x in origin)
            coll.objects.link(ob)
        stamp('geometry_and_material_assignment', t)
        if args.method == 'joined':
            t = time.perf_counter()
            bpy.ops.object.select_all(action='DESELECT')
            for ob in coll.objects:
                ob.select_set(True)
            bpy.context.view_layer.objects.active = coll.objects[0]
            bpy.ops.object.join()
            bpy.context.object.name = 'M33_'+projection+'_joined'
            # join leaves unused source mesh datablocks; exclude them from the saved test.
            for mesh in list(bpy.data.meshes):
                if mesh.users == 0:
                    bpy.data.meshes.remove(mesh)
            stamp('join_and_unused_mesh_cleanup', t)
    else:
        mesh = bpy.data.meshes.new('M33_'+projection+'_faces')
        ob = bpy.data.objects.new(mesh.name,mesh)
        coll.objects.link(ob)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for mat in materials:
            mesh.materials.append(mat)
        # One Edit Mode session per projection; no intermediate plane objects.
        bpy.ops.object.mode_set(mode='EDIT')
        bm = bmesh.from_edit_mesh(mesh)
        uv = bm.loops.layers.uv.new('SliceUV')
        for index in range(count):
            vertices, origin = geometry(projection,index)
            face = bm.faces.new([bm.verts.new(tuple((v[k]+origin[k])*.01 for k in range(3))) for v in vertices])
            face.material_index = index
            for loop, coord in zip(face.loops,UVS):
                loop[uv].uv = coord
        bmesh.update_edit_mesh(mesh, loop_triangles=True, destructive=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        stamp('geometry_and_material_assignment', t)
    print('BUILT',args.method,projection,count,flush=True)

t = time.perf_counter()
bpy.ops.object.select_all(action='DESELECT')
for projection in ('XY','XZ','ZY'):
    coll = bpy.data.collections['M33_'+projection]
    coll.hide_viewport = coll.hide_render = projection != 'XY'
rotation = (-Vector((3.2,-4.5,6))).to_track_quat('-Z','Y')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.type = 'MATERIAL'
            space.shading.use_scene_world = space.shading.use_scene_lights = True
            space.shading.use_scene_world_render = space.shading.use_scene_lights_render = True
            space.overlay.show_overlays = False
            space.clip_end = 100
            space.region_3d.view_location = (0,0,0)
            space.region_3d.view_distance = 5.2
            space.region_3d.view_rotation = rotation
            space.region_3d.view_perspective = 'ORTHO'
switcher = bpy.data.texts.load(str(root/'feasibility/m33_materials/collection_switcher.py'))
switcher.use_module = True
readme = bpy.data.texts.new('READ_ME_FIRST.txt')
readme.write(f'M33 import comparison: {args.method}\nUse the adjacent Open_M33.cmd launcher.\nMaterial Preview; log greyscale 0.001 to 1.0; packed 16-bit textures.\nF3: M33 Start Switching / M33 Stop Switching.\nCheck all three projections from both sides: joined transparency ordering is under test.\nSee ../README.md for timing and correctness results.\n')
bpy.context.view_layer.update()
stamp('viewport_setup_and_dependency_update',t)
times['import_total'] = time.perf_counter()-START
counts = {name:len(getattr(bpy.data,name)) for name in ('objects','meshes','materials','images')}
assert counts == dict(objects=650 if args.method=='independent' else 3,meshes=650 if args.method=='independent' else 3,materials=650,images=650),counts
assert sum(len(m.polygons) for m in bpy.data.meshes)==650
assert all(i.packed_file for i in bpy.data.images)
t = time.perf_counter()
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'M33.blend'),compress=True)
stamp('save_blend',t)
report = dict(method=args.method,repeat=args.repeat,times_seconds=times,counts=counts,
              blend_bytes=(dest/'M33.blend').stat().st_size,blender=bpy.app.version_string,
              shape_zyx=list(raw.shape),notes='Fresh process; OS file cache uncontrolled. Import includes scientific imports, FITS, PNG generation, images/materials, geometry and dependency update; excludes Blender launch, saving and GPU first draw.')
(dest/f'build-{args.repeat}.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('BUILD_REPORT',json.dumps(report),flush=True)
