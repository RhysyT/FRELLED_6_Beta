"""Build a packed M33 slice-plane test in fresh Blender 5.2.1.

No legacy scripts executed. Deliberately no joined meshes / reverse copies / GUI.
"""
import bpy
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from PIL import Image
from astropy.io import fits
from mathutils import Vector

root = Path(__file__).resolve().parent.parent
out = root / 'feasibility' / 'm33_materials'
textures = out / 'textures16'
textures.mkdir(parents=True, exist_ok=True)
started = time.perf_counter()
source = root / 'FRELLED_v5.0.2_reference' / 'M33.fits'
with fits.open(source, mode='readonly') as hdus:
    raw = hdus[0].data.astype(np.float64)
valid = np.isfinite(raw) & (raw > 0.001)
scaled = np.zeros(raw.shape, dtype=np.float64)
scaled[valid] = np.clip((np.log10(raw[valid]) + 3.0) / 3.0, 0, 1)
encoded = np.rint(scaled * 65535).astype(np.uint16)
err16 = np.abs(encoded.astype(np.float64)/65535 - scaled)
err8 = np.abs(np.rint(scaled*255)/255-scaled)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'M33 - Eevee material test'
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_samples = 32
scene.eevee.taa_render_samples = 64
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_x = 720
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
world = bpy.data.worlds.new('Black - no lighting')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
scene.world = world
scene['m33_material_test'] = True
scene['m33_projection'] = 'M33_XY'
scene['transfer_function'] = 's=clip((log10(value)+3)/3,0,1); invalid/nonpositive=0; grey=s; alpha=s'
scene['texture_precision'] = '16-bit grayscale PNG; Non-Color; full precision GPU image requested'
scene['scope'] = '650 separate slice planes; no reverse copies; not a scientific-analysis viewer'

nz, ny, nx = raw.shape
unit = 0.01
counts = {}
decode_checks = []
for projection, axis, count in [('XY', 0, nz), ('XZ', 1, ny), ('ZY', 2, nx)]:
    coll = bpy.data.collections.new('M33_'+projection)
    scene.collection.children.link(coll)
    counts[projection] = count
    for index in range(count):
        # Array rows represent increasing physical v. PNG row order is inverted
        # so Blender's bottom-origin UV pixels map to increasing data coordinates.
        plane_data = np.take(encoded, index, axis=axis)
        filename = textures / '{}_{:03d}.png'.format(projection, index)
        Image.fromarray(np.flipud(plane_data).copy()).save(filename)
        img = bpy.data.images.load(str(filename), check_existing=False)
        img.name = '{}_{:03d}_16bit'.format(projection, index)
        img.colorspace_settings.name = 'Non-Color'
        img.use_half_precision = False
        img.alpha_mode = 'NONE'
        if index == count//2:
            decoded = np.empty(plane_data.size*4, dtype=np.float32)
            img.pixels.foreach_get(decoded)
            decoded = decoded.reshape((*plane_data.shape, 4))[:, :, 0]
            maximum_error = float(np.max(np.abs(decoded-plane_data.astype(np.float64)/65535)))
            assert maximum_error < 1e-6, (projection, maximum_error)
            decode_checks.append(dict(projection=projection, float_buffer=img.is_float, depth=img.depth, maximum_error=maximum_error))
        img.pack()
        img.filepath = '//textures16/'+filename.name

        mat = bpy.data.materials.new(img.name)
        mat.use_nodes = True
        mat.surface_render_method = 'BLENDED'
        mat.use_transparency_overlap = True
        mat.use_backface_culling = False
        mat.use_transparent_shadow = False
        nodes = mat.node_tree.nodes
        nodes.clear()
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Closest'
        tex.extension = 'CLIP'
        tex.location = (-450, 100)
        emission = nodes.new('ShaderNodeEmission')
        emission.inputs['Strength'].default_value = 1
        emission.location = (-180, 0)
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        transparent.location = (-180, -140)
        mix = nodes.new('ShaderNodeMixShader')
        mix.location = (60, 100)
        output = nodes.new('ShaderNodeOutputMaterial')
        output.location = (280, 100)
        links = mat.node_tree.links
        links.new(tex.outputs['Color'], emission.inputs['Color'])
        links.new(tex.outputs['Color'], mix.inputs[0])
        links.new(transparent.outputs[0], mix.inputs[1])
        links.new(emission.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs['Surface'])

        if projection == 'XY':
            verts = [(-nx/2,-ny/2,0),(nx/2,-ny/2,0),(nx/2,ny/2,0),(-nx/2,ny/2,0)]
            origin = (0, 0, index-(nz-1)/2)
        elif projection == 'XZ':
            verts = [(-nx/2,0,-nz/2),(nx/2,0,-nz/2),(nx/2,0,nz/2),(-nx/2,0,nz/2)]
            origin = (0, index-(ny-1)/2, 0)
        else:
            verts = [(0,-ny/2,-nz/2),(0,ny/2,-nz/2),(0,ny/2,nz/2),(0,-ny/2,nz/2)]
            origin = (index-(nx-1)/2, 0, 0)
        mesh = bpy.data.meshes.new(img.name)
        mesh.from_pydata([tuple(v*unit for v in vertex) for vertex in verts], [], [(0,1,2,3)])
        uv = mesh.uv_layers.new(name='SliceUV')
        for loop, coord in zip(uv.data, [(0,0),(1,0),(1,1),(0,1)]):
            loop.uv = coord
        ob = bpy.data.objects.new(img.name, mesh)
        ob.location = tuple(v*unit for v in origin)
        ob.data.materials.append(mat)
        coll.objects.link(ob)
    coll.hide_viewport = projection != 'XY'
    coll.hide_render = projection != 'XY'
    print('BUILT', projection, count, flush=True)

camera_data = bpy.data.cameras.new('Review camera')
camera = bpy.data.objects.new('Review camera', camera_data)
scene.collection.objects.link(camera)
camera.location = (3.2,-4.5,6)
camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 4.2
scene.camera = camera

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.shading.type = 'MATERIAL'
            space.shading.use_scene_world = True
            space.shading.use_scene_lights = True
            space.shading.use_scene_world_render = True
            space.shading.use_scene_lights_render = True
            space.overlay.show_overlays = False
            space.clip_end = 100
            space.region_3d.view_location = (0,0,0)
            space.region_3d.view_distance = 5.2
            space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective = 'ORTHO'

switcher = bpy.data.texts.load(str(out / 'collection_switcher.py'))
switcher.use_module = True
readme = bpy.data.texts.new('READ_ME_FIRST.txt')
readme.write('M33 material-only prototype\n\nOpen using Open_M33.cmd for automatic projection switching.\nAlready loaded: M33, greyscale log 0.001 to 1.0, 16-bit textures.\nMiddle mouse: orbit; wheel: zoom; Shift+middle mouse: pan.\nNumpad 7/1/3: XY/XZ/ZY; Ctrl+numpad: opposite direction.\nF3: M33 Stop Switching / M33 Start Switching (when script is running).\nIf opened directly and scripts are disabled, XY remains visible.\nRun collection_switcher.py in the Text Editor to enable switching.\nNo need to enable automatic Python globally.\nThe largest viewport controls all three collection visibilities.\nNo reverse planes, sparse sampling, WCS axes, GUI or live FITS rescaling.\nAll textures are packed; the blend file can be opened without re-importing FITS.\nSee README.md beside this file for scope and test results.\n')

report = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), fits_dtype='float32 on disk',
              shape_zyx=list(raw.shape), plane_counts=counts, planes=sum(counts.values()),
              transfer_function=scene['transfer_function'], material='Transparent/Emission mix; BLENDED; overlap on; no culling/shadows',
              image_format='16-bit grayscale PNG', decode_checks=decode_checks,
              max_quantization_error_16bit=float(err16.max()), max_quantization_error_8bit=float(err8.max()),
              build_seconds=time.perf_counter()-started,
              limitation='Quantization comparison is numerical, not proof of a visible quality improvement. Mapping is baked; original precision provenance unknown.')
(out/'build-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'M33_Eevee_5.2.1.blend'), compress=True)
print('M33_BUILD_COMPLETE', json.dumps(report), flush=True)
