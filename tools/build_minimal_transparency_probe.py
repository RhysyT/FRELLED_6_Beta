"""Build a script-free M33-sized transparency diagnostic, without FITS pixels."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6/viewer'))
import work_paths

SHAPE = (80, 270, 300)  # z, y, x; verified against supplied M33.fits header.
STRETCH = SHAPE[2] / SHAPE[0]
COUNTS = {'XY': SHAPE[0], 'XZ': SHAPE[1], 'ZY': SHAPE[2]}
COLOUR = (0.25, 0.65, 1.0, 1.0)
OPACITY = 0.02


def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'
    mat.use_transparency_overlap = True
    mat.use_backface_culling = False
    mat.use_transparent_shadow = False
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = COLOUR
    emission.inputs['Strength'].default_value = 1
    mix = nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = OPACITY
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    mat.diffuse_color = (*COLOUR[:3], OPACITY)
    return mat


def plane(projection, index):
    nz, ny, nx = SHAPE
    if projection == 'XY':
        points = [(0, 0, index), (nx, 0, index), (nx, ny, index), (0, ny, index)]
    elif projection == 'XZ':
        points = [(0, index, 0), (nx, index, 0), (nx, index, nz), (0, index, nz)]
    else:
        points = [(index, 0, 0), (index, ny, 0), (index, ny, nz), (index, 0, nz)]
    # Same FRELLED x/z/y mapping and automatic spectral stretch, centred at zero.
    return [(x - nx / 2, (z - nz / 2) * STRETCH, y - ny / 2)
            for x, y, z in points]


def settings(scene, world):
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.use_taa_reprojection = False
    scene.eevee.taa_samples = 0
    scene.eevee.taa_render_samples = 1
    scene.eevee.use_shadows = False
    scene.render.anisotropic_filter = 'FILTER_0'
    scene.world = world
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.resolution_x = 900
    scene.render.resolution_y = 700
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.cursor.location = (0, 0, 0)
    scene['probe_shape_zyx'] = list(SHAPE)
    scene['probe_spectral_stretch'] = STRETCH
    scene['probe_opacity'] = OPACITY


def build():
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', default='minimal-transparency-r1')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if Path(args.folder).name != args.folder or args.folder in ('.', '..'):
        raise ValueError('--folder must be a simple folder name')
    out = work_paths.directory(args.folder)
    target = out / 'M33_Minimal_Transparency.blend'
    if target.exists():
        raise FileExistsError('Preserve the earlier probe: ' + str(target))
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.save_version = 0
    empty_scene = bpy.context.scene
    world = bpy.data.worlds.new('Black background')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
    shared = material('B - shared minimal material')
    camera_data = bpy.data.cameras.new('Diagnostic camera')
    camera_data.type = 'ORTHO'
    camera_data.ortho_scale = 600
    camera = bpy.data.objects.new('Diagnostic camera', camera_data)
    direction = Vector((1.2, -1.5, 1.0)).normalized()
    camera.location = direction * 850
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    report = {'shape_zyx': SHAPE, 'spectral_stretch': STRETCH,
              'projection_plane_counts': COUNTS, 'planes_per_complete_set': sum(COUNTS.values()),
              'opacity': OPACITY, 'scenes': [], 'scope': 'Geometry/material baseline, no image textures or FRELLED activation'}
    for variant in ('A', 'B'):
        for projection, count in COUNTS.items():
            scene = bpy.data.scenes.new(f'{variant}_{projection}_{count:03d}_planes')
            settings(scene, world)
            scene['probe_variant'] = 'per-slice materials' if variant == 'A' else 'shared material'
            scene['probe_projection'] = projection
            scene['probe_planes'] = count
            vertices = [v for index in range(count) for v in plane(projection, index)]
            mesh = bpy.data.meshes.new(scene.name + ' mesh')
            mesh.from_pydata(vertices, [], [tuple(range(i * 4, i * 4 + 4)) for i in range(count)])
            # Retain the same UV layer as the real slice geometry, but no texture.
            uv = mesh.uv_layers.new(name='SliceUV')
            uv.data.foreach_set('uv', [c for _ in range(count) for c in (0, 0, 1, 0, 1, 1, 0, 1)])
            if variant == 'A':
                for index in range(count):
                    mesh.materials.append(material(f'A_{projection}_{index:03d}'))
                    mesh.polygons[index].material_index = index
            else:
                mesh.materials.append(shared)
            mesh.update()
            ob = bpy.data.objects.new('Slice stack ' + projection, mesh)
            scene.collection.objects.link(ob)
            scene.collection.objects.link(camera)
            scene.camera = camera
            report['scenes'].append({'name': scene.name, 'planes': count,
                                     'slice_mesh_objects': 1, 'material_slots': len(mesh.materials)})
    first = bpy.data.scenes['A_XY_080_planes']
    bpy.context.window.scene = first
    bpy.data.scenes.remove(empty_scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.type = 'MATERIAL'
                space.shading.use_scene_world = space.shading.use_scene_lights = True
                space.shading.background_type = 'WORLD'
                space.overlay.show_floor = False
                space.overlay.show_axis_x = space.overlay.show_axis_y = False
                space.overlay.show_extras = False
                space.overlay.show_outline_selected = True
                space.show_region_ui = False
                space.clip_start, space.clip_end = 0.01, 10000
                space.lock_cursor = False
                view = space.region_3d
                view.view_location = (0, 0, 0)
                view.view_rotation = camera.rotation_euler.to_quaternion()
                view.view_perspective = 'ORTHO'
                view.view_distance = 570
    assert not bpy.data.images and not bpy.data.texts
    assert not bpy.utils.blend_paths(absolute=True)
    # A standalone diagnostic artifact, not a FRELLED science project save.
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, check_existing=False)
    report['blend_bytes'] = target.stat().st_size
    (out / 'build.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('MINIMAL_TRANSPARENCY_BUILT ' + json.dumps({'path': str(target), 'bytes': report['blend_bytes']}), flush=True)


if __name__ == '__main__':
    build()
