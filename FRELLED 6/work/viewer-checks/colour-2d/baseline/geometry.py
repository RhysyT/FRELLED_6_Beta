"""Three directly constructed slice meshes and their owned resources."""
import json
import uuid
from array import array
import bpy
from .transfer import coordinates

AXES = {'XY': 2, 'XZ': 1, 'ZY': 0}
UVS = ((0, 0), (1, 0), (1, 1), (0, 1))


def owned(block, token):
    block['frelled_owner'] = token
    return block


def appearance_group(token, props, group=None):
    if group is None:
        group = owned(bpy.data.node_groups.new('FRELLED appearance', 'ShaderNodeTree'), token)
        group.interface.new_socket(name='Scalar', in_out='INPUT', socket_type='NodeSocketFloat')
        group.interface.new_socket(name='Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    nodes, links = group.nodes, group.links
    nodes.clear()
    inp, out = nodes.new('NodeGroupInput'), nodes.new('NodeGroupOutput')
    remap = nodes.new('ShaderNodeMapRange'); remap.name = 'Live range'; remap.clamp = True
    links.new(inp.outputs['Scalar'], remap.inputs['Value'])
    remap.inputs['From Min'].default_value = 0
    remap.inputs['From Max'].default_value = 1
    center = nodes.new('ShaderNodeMath'); center.operation = 'SUBTRACT'; center.inputs[1].default_value = .5
    links.new(remap.outputs[0], center.inputs[0])
    contrast = nodes.new('ShaderNodeMath'); contrast.operation = 'MULTIPLY'; contrast.name = 'Contrast'
    contrast.inputs[1].default_value = props.contrast
    links.new(center.outputs[0], contrast.inputs[0])
    brightness = nodes.new('ShaderNodeMath'); brightness.operation = 'ADD'; brightness.name = 'Brightness'
    brightness.inputs[1].default_value = .5 + props.brightness; brightness.use_clamp = True
    links.new(contrast.outputs[0], brightness.inputs[0])
    alpha_source = nodes.new('ShaderNodeMixRGB'); alpha_source.name = 'Affect transparency'
    alpha_source.inputs[0].default_value = float(props.affect_transparency)
    links.new(remap.outputs[0], alpha_source.inputs[1])
    links.new(brightness.outputs[0], alpha_source.inputs[2])
    valid = nodes.new('ShaderNodeMath'); valid.operation = 'GREATER_THAN'; valid.inputs[1].default_value = 0
    links.new(inp.outputs['Scalar'], valid.inputs[0])
    masked = nodes.new('ShaderNodeMath'); masked.operation = 'MULTIPLY'
    links.new(alpha_source.outputs[0], masked.inputs[0]); links.new(valid.outputs[0], masked.inputs[1])
    opacity = nodes.new('ShaderNodeMath'); opacity.operation = 'MULTIPLY'; opacity.name = 'Opacity'
    opacity.inputs[1].default_value = props.opacity
    links.new(masked.outputs[0], opacity.inputs[0])
    below = nodes.new('ShaderNodeMath'); below.operation = 'LESS_THAN'; below.name = 'Clip Alpha'
    below.inputs[1].default_value = props.clip_alpha
    links.new(opacity.outputs[0], below.inputs[0])
    keep = nodes.new('ShaderNodeMath'); keep.operation = 'SUBTRACT'; keep.inputs[0].default_value = 1
    links.new(below.outputs[0], keep.inputs[1])
    alpha = nodes.new('ShaderNodeMath'); alpha.operation = 'MULTIPLY'
    links.new(opacity.outputs[0], alpha.inputs[0]); links.new(keep.outputs[0], alpha.inputs[1])
    colour = nodes.new('ShaderNodeMixRGB'); colour.blend_type = 'MULTIPLY'; colour.name = 'Base colour'
    colour.inputs[0].default_value = 1
    colour.inputs[1].default_value = (*props.base_colour, 1)
    links.new(brightness.outputs[0], colour.inputs[2])
    emission = nodes.new('ShaderNodeEmission')
    links.new(colour.outputs[0], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(alpha.outputs[0], mix.inputs[0]); links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2]); links.new(mix.outputs[0], out.inputs['Shader'])
    return group


def live_range_description(label):
    opacity = 'transparent' if label == 'Minimum' else 'opaque'
    return label + (f' level of the data, i.e. setting which data values are {opacity}. '
                    'Cannot be adjusted beyond the values set in the "Main data controls" panel : '
                    'reload the data if you need a wider range')


def reset_live_range(scene):
    settings = json.loads(scene['frelled_manifest'])['settings']
    props = scene.frelled
    for key, value in (('live_low', settings['low']), ('live_high', settings['high'])):
        props[key] = float(value)
        description = live_range_description('Minimum' if key == 'live_low' else 'Maximum')
        props.id_properties_ui(key).update(min=float(settings['low']), max=float(settings['high']),
                                          soft_min=float(settings['low']), soft_max=float(settings['high']),
                                          precision=6, description=description)


def set_appearance(scene):
    token = scene.get('frelled_dataset')
    if not token:
        return
    props = scene.frelled
    settings = json.loads(scene['frelled_manifest'])['settings']
    if 'live_low' not in props:
        reset_live_range(scene)
    a, b = settings['low'], settings['high']
    for key, label in (('live_low', 'Minimum'), ('live_high', 'Maximum')):
        props.id_properties_ui(key).update(
            min=float(a), max=float(b), soft_min=float(a), soft_max=float(b), precision=6,
            description=live_range_description(label))
    gap = (b - a) * 1e-7
    low = max(a, min(float(props['live_low']), b-gap))
    high = min(b, max(float(props['live_high']), low+gap))
    if props['live_low'] != low:
        props['live_low'] = low
    if props['live_high'] != high:
        props['live_high'] = high
    low, high = coordinates(settings, low, high)
    for group in bpy.data.node_groups:
        if token and group.get('frelled_owner') == token:
            if 'Live range' not in group.nodes:
                appearance_group(token, props, group)
            group.nodes['Opacity'].inputs[1].default_value = scene.frelled.opacity
            group.nodes['Clip Alpha'].inputs[1].default_value = scene.frelled.clip_alpha
            group.nodes['Base colour'].inputs[1].default_value = (*scene.frelled.base_colour, 1)
            group.nodes['Live range'].inputs['From Min'].default_value = low
            group.nodes['Live range'].inputs['From Max'].default_value = high
            group.nodes['Contrast'].inputs[1].default_value = props.contrast
            group.nodes['Brightness'].inputs[1].default_value = .5 + props.brightness
            group.nodes['Affect transparency'].inputs[0].default_value = float(props.affect_transparency)


def material(path, token, group, index):
    image = owned(bpy.data.images.load(path, check_existing=False), token)
    image.colorspace_settings.name = 'Non-Color'
    image.use_half_precision = False
    image.alpha_mode = 'NONE'
    mat = owned(bpy.data.materials.new('FRELLED slice'), token)
    mat['slice_index'] = index
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'
    mat.use_transparency_overlap = True
    mat.use_backface_culling = False
    mat.use_transparent_shadow = False
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage'); tex.image = image
    tex.interpolation = 'Closest'; tex.extension = 'CLIP'
    shader = nodes.new('ShaderNodeGroup'); shader.node_tree = group
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(tex.outputs['Color'], shader.inputs['Scalar'])
    links.new(shader.outputs['Shader'], output.inputs['Surface'])
    return mat


def vertices(projection, index, shape):
    nz, ny, nx = shape
    if projection == 'XY':
        z = index - (nz - 1) / 2
        points = ((-nx/2, -ny/2, z), (nx/2, -ny/2, z), (nx/2, ny/2, z), (-nx/2, ny/2, z))
    elif projection == 'XZ':
        y = index - (ny - 1) / 2
        points = ((-nx/2, y, -nz/2), (nx/2, y, -nz/2), (nx/2, y, nz/2), (-nx/2, y, nz/2))
    else:
        x = index - (nx - 1) / 2
        points = ((x, -ny/2, -nz/2), (x, ny/2, -nz/2), (x, ny/2, nz/2), (x, -ny/2, nz/2))
    return [tuple(c * .01 for c in point) for point in points]


def dispose_dataset(token):
    if not token:
        return
    for kind in ('objects', 'collections', 'meshes', 'materials', 'node_groups', 'images'):
        collection = getattr(bpy.data, kind)
        for block in list(collection):
            if block.get('frelled_owner') == token:
                collection.remove(block, do_unlink=True)


def build_cube(scene, manifest, token=None):
    """Generator: yield between image batches; caller commits only on completion."""
    token = token or uuid.uuid4().hex
    try:
        group = appearance_group(token, scene.frelled)
        for projection, paths in manifest['projections'].items():
            expected = manifest['shape'][{'XY': 0, 'XZ': 1, 'ZY': 2}[projection]]
            if len(paths) != expected:
                raise ValueError('Exported slice count does not match FITS dimensions.')
            coll = owned(bpy.data.collections.new('FRELLED ' + projection), token)
            coll['projection'] = projection
            scene.collection.children.link(coll)
            coll.hide_viewport = coll.hide_render = True
            mesh = owned(bpy.data.meshes.new('FRELLED ' + projection), token)
            ob = owned(bpy.data.objects.new('FRELLED ' + projection, mesh), token)
            coll.objects.link(ob)
            points = [v for i in range(expected) for v in vertices(projection, i, manifest['shape'])]
            mesh.from_pydata(points, [], [(i*4, i*4+1, i*4+2, i*4+3) for i in range(expected)])
            uv = mesh.uv_layers.new(name='SliceUV')
            uv.data.foreach_set('uv', array('f', [c for _ in range(expected) for pair in UVS for c in pair]))
            for index, path in enumerate(paths):
                mesh.materials.append(material(path, token, group, index))
                mesh.polygons[index].material_index = index
                if index % 16 == 15:
                    yield f'Importing {projection}: {index+1}/{expected}'
            mesh.update()
        yield 'Finishing import'
    except BaseException:
        dispose_dataset(token)
        raise


def reverse_slots(mesh, reverse):
    if bool(mesh.get('reverse_order', False)) == reverse:
        return
    materials = list(mesh.materials)
    indices = array('i', [0]) * len(mesh.polygons)
    mesh.polygons.foreach_get('material_index', indices)
    mesh.materials.clear()
    for mat in reversed(materials):
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', array('i', (len(materials)-1-i for i in indices)))
    mesh['reverse_order'] = reverse
    mesh.update()


def choose_projection(direction, current=None):
    scores = {p: abs(direction[a]) for p, a in AXES.items()}
    best = max(scores, key=scores.get)
    return current if current in scores and scores[best] < scores[current]*1.06 else best


def apply_projection(scene, projection, negative):
    token = scene.get('frelled_dataset')
    for coll in scene.collection.children:
        if token and coll.get('frelled_owner') == token:
            visible = coll['projection'] == projection
            # Reassigning even the same visibility value invalidates Blender's
            # dependency graph and causes periodic GPU work during orbiting.
            hidden = not visible
            if coll.hide_viewport != hidden:
                coll.hide_viewport = hidden
            if coll.hide_render != hidden:
                coll.hide_render = hidden
            if visible:
                reverse_slots(coll.objects[0].data, negative)
    if scene.get('frelled_projection') != projection:
        scene['frelled_projection'] = projection
