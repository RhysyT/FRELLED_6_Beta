"""Region-owned categorical mask surfaces, sharing isosurface shaders."""
from . import component_visibility
import hashlib
import numpy as np
import bpy
from . import region_history

from . import isosurfaces, palettes, region_axes, regions
from . import segmentation_science as science

MAX_MASK_OBJECTS = 1_000  # Default. Active limit is saved in scene.frelled_safety.


def objects(scene):
    return [ob for ob in scene.objects if ob.get('frelled_mapping_product') == 'SEGMENTATION'
            and 'frelled_segmentation_id' in ob]


def remove_owner(owner):
    for ob in list(bpy.data.objects):
        if ob.get('frelled_mapping_product') == 'SEGMENTATION' and ob.get('frelled_mapping_region') == owner:
            isosurfaces.remove(ob)


def id_text(mask_id):
    value = mask_id
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def colour(mask_id, props):
    if props.palette == 'SINGLE':
        return (*props.colour, 1.)
    digest = hashlib.sha256(id_text(mask_id).encode('utf-8')).digest()
    fraction = .08 + .84 * (int.from_bytes(digest[:4], 'big') / 0xffffffff)
    return tuple(palettes.table(props.palette)[round(fraction * 255)])


def material(mask_id, cache):
    key = id_text(mask_id)
    mat = cache.get(key)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new('Segment '+key)
    mat['frelled_segmentation_id'] = key
    mat.use_nodes = True
    mat.use_transparent_shadow = False
    mat.node_tree.nodes.clear()
    surface = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    surface.name = 'Surface'
    surface.inputs['Roughness'].default_value = .7
    surface.inputs['Emission Strength'].default_value = .35
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(surface.outputs['BSDF'], output.inputs['Surface'])
    cache[key] = mat
    return mat


def apply(ob, props):
    for mat in ob.data.materials:
        rgba = colour(mat['frelled_segmentation_id'], props)
        surface = mat.node_tree.nodes['Surface']
        surface.inputs['Base Color'].default_value = rgba
        surface.inputs['Emission Color'].default_value = rgba
        mat.diffuse_color = rgba
        isosurfaces.configure_opacity(ob, props.display, props.iso_opacity, mat)


def appearance(props, context):
    if not context.scene or props != context.scene.frelled_mapping.segmentation:
        return
    owners = set(regions.selected(context))
    for ob in objects(context.scene):
        if ob.get('frelled_mapping_region') in owners:
            apply(ob, props)


def visible(scene, ob):
    owner = ob.get('frelled_mapping_region')
    hide = bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or owner.name not in scene.objects
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def update(scene):
    stretch = scene.frelled.spectral_stretch
    for ob in objects(scene):
        if ob.scale.y != stretch:
            ob.scale.y = stretch
        visible(scene, ob)


def source(context):
    owners = regions.selected(context)
    if not owners:
        raise ValueError('Select one or more regions first.')
    path = context.scene.frelled_mapping.segmentation.filepath.strip()
    if not path:
        raise ValueError('Choose a segmentation FITS file first.')
    context.view_layer.update()
    return owners, bpy.path.abspath(path)


def preview(context):
    owners, path = source(context)
    counts, shape = science.preview(path, [region_axes.bounds(context.scene, owner) for owner in owners])
    analysis_path = context.scene.frelled_analysis.filepath.strip()
    if analysis_path:
        from .coordinates import read_header
        analysis_shape = read_header(bpy.path.abspath(analysis_path))[1]['shape']
        if shape != analysis_shape:
            raise ValueError(f'Mask cube shape {shape} differs from the Analysis cube {analysis_shape}.')
    return sum(counts)


def build(scene, owner, mask_id, vertices, faces, staged, materials):
    key = id_text(mask_id)
    mesh = bpy.data.meshes.new(owner.name+' Segment '+key+' mesh')
    mesh.from_pydata(vertices.tolist(), [], faces.tolist())
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    ob = bpy.data.objects.new(owner.name+' Segment '+key, mesh)
    staged.append(ob)
    scene.collection.objects.link(ob)
    ob['frelled_mapping_product'] = 'SEGMENTATION'
    ob['frelled_mapping_region'] = owner
    ob['frelled_segmentation_id'] = key
    # The isosurface opacity shader is shared, with one opacity per mask.
    ob['frelled_isosurface_level'] = 1.
    ob['frelled_isosurface_range'] = [0., 1.]
    ob['frelled_isosurface_index'] = 0
    ob['frelled_isosurface_count'] = 1
    ob.scale.y = scene.frelled.spectral_stretch
    mesh.materials.append(material(mask_id, materials))
    apply(ob, scene.frelled_mapping.segmentation)
    return ob


def build_combined(scene, owner, surfaces, staged, materials):
    if not surfaces:
        return
    vertices, faces, slots = [], [], []
    offset = 0
    for index, (mask_id, points, triangles) in enumerate(surfaces):
        vertices.append(points)
        faces.append(triangles + offset)
        slots.extend([index] * len(triangles))
        offset += len(points)
    ob = build(scene, owner, surfaces[0][0], np.concatenate(vertices),
               np.concatenate(faces), staged, materials)
    ob.name = owner.name + ' Segments'
    ob['frelled_segmentation_ids'] = [id_text(item[0]) for item in surfaces]
    for mask_id, _, _ in surfaces[1:]:
        ob.data.materials.append(material(mask_id, materials))
    ob.data.polygons.foreach_set('material_index', slots)
    apply(ob, scene.frelled_mapping.segmentation)
    return ob


@region_history.map_operation('SEGMENTATION')
def generate(context, confirmed=False, object_mode=None):
    from .mapping import check_mesh_budget
    scene = context.scene
    count = preview(context)
    from . import safety_limits
    if confirmed and object_mode is None:
        object_mode = 'SEPARATE'
    safety_limits.check_objects(scene, 'segmentation_objects', count, object_mode)
    if count == 0:
        raise ValueError('Selected regions contain no nonzero finite mask IDs. Previous maps retained.')
    owners, path = source(context)
    staged = []
    reports = []
    materials = {mat['frelled_segmentation_id']: mat for mat in bpy.data.materials
                 if 'frelled_segmentation_id' in mat}
    try:
        for owner in owners:
            result = science.extract(path, region_axes.bounds(scene, owner), check_mesh_budget)
            if object_mode == 'COMBINED':
                build_combined(scene, owner, result['surfaces'], staged, materials)
            else:
                for mask_id, vertices, faces in result['surfaces']:
                    build(scene, owner, mask_id, vertices, faces, staged, materials)
            reports.append(f'{owner.name}: {len(result["surfaces"])} mask(s), {result["vertices"]:,} vertices')
    except Exception:
        for ob in staged:
            isosurfaces.remove(ob)
        raise
    for ob in objects(scene):
        if ob not in staged and ob.get('frelled_mapping_region') in owners:
            isosurfaces.remove(ob)
    for owner in owners:
        regions.display(owner, 'WIRE')
    scene.frelled_mapping.status = 'Segmentation: '+'. '.join(reports)
    update(scene)
    return len(staged)


def action(context, action, confirmed=False, object_mode=None):
    if action == 'GENERATE':
        return generate(context, confirmed, object_mode)
    owners = set(regions.selected(context))
    if not owners:
        raise ValueError('Select one or more regions first.')
    targets = [ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') in owners]
    if action == 'DELETE':
        for ob in targets:
            isosurfaces.remove(ob)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners:
                ob.select_set(False)
        for ob in targets:
            ob['frelled_mapping_hidden'] = False
        update(context.scene)
        for ob in targets:
            ob.select_set(True)
            context.view_layer.objects.active = ob
    elif action == 'VISIBILITY':
        hide = bool(targets) and all(not ob.get('frelled_mapping_hidden', False) for ob in targets)
        for ob in targets:
            ob['frelled_mapping_hidden'] = hide
        update(context.scene)
    return len(targets)
