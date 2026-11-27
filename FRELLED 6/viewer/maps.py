"""Region-owned planar scientific maps with live shader appearance."""
from . import component_visibility
import json
import math
import uuid

import bpy
from . import region_history
import numpy as np

from . import map_layers, maps_science as science, palettes, region_axes, regions

KEYS = ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2')
LABELS = {'FLUX': 'Integrated flux', 'PEAK': 'Peak flux',
          'MOMENT1': 'Velocity', 'MOMENT2': 'Velocity dispersion'}


def objects(scene, key=None):
    result = [ob for ob in scene.objects if ob.get('frelled_scientific_map')]
    return result if key is None else [ob for ob in result if ob.get('frelled_mapping_product') == key]


def key_for_settings(scene, props):
    return next((key for key in KEYS if props == getattr(scene.frelled_mapping, key.lower())), None)


def settings(props):
    return dict(scaling=props.scaling, minimum=props.minimum, maximum=props.maximum,
                stretch=props.stretch, palette=props.image_palette, reverse=props.reverse,
                brightness=props.brightness, contrast=props.contrast,
                display=props.display, opacity=props.opacity)


def palette_image(token, scheme, reverse=False):
    image = next((im for im in bpy.data.images if im.get('frelled_map_palette') == token), None)
    if image is None:
        image = bpy.data.images.new('Map colour scheme', width=256, height=1,
                                    alpha=True, float_buffer=True)
        image['frelled_map_palette'] = token
        image['frelled_map_owner'] = token
        image.colorspace_settings.name = 'Non-Color'
    if image.get('frelled_map_scheme') != scheme or bool(image.get('frelled_map_reverse', False)) != reverse:
        image.pixels.foreach_set(palettes.table(scheme, reverse).ravel())
        image['frelled_map_scheme'] = scheme
        image['frelled_map_reverse'] = reverse
        image.update(); image.pack()
    return image


def op(nodes, links, operation, *inputs, name=None):
    node = nodes.new('ShaderNodeMath'); node.operation = operation
    if name: node.name = name
    for index, value in enumerate(inputs):
        if isinstance(value, (int, float)): node.inputs[index].default_value = value
        else: links.new(value, node.inputs[index])
    return node.outputs[0]


def value(nodes, name, default=0.):
    node = nodes.new('ShaderNodeValue'); node.name = name
    node.outputs[0].default_value = default
    return node.outputs[0]


def material(image, token):
    mat = bpy.data.materials.new('Scientific map'); mat['frelled_map_owner'] = token
    mat.use_nodes = True; mat.surface_render_method = 'BLENDED'
    mat.use_backface_culling = False; mat.use_transparent_shadow = False
    nodes = mat.node_tree.nodes; links = mat.node_tree.links; nodes.clear()
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Map'; tex.image = image
    tex.interpolation = 'Closest'; tex.extension = 'CLIP'
    separate = nodes.new('ShaderNodeSeparateXYZ'); links.new(tex.outputs['Color'], separate.inputs[0])
    scalar = separate.outputs['X']
    lower, upper = value(nodes, 'Lower'), value(nodes, 'Upper', 1.)
    low_numeric = op(nodes, links, 'MINIMUM', lower, upper)
    high_numeric = op(nodes, links, 'MAXIMUM', lower, upper)
    clipped = op(nodes, links, 'MINIMUM', op(nodes, links, 'MAXIMUM', scalar, low_numeric), high_numeric)
    linear = op(nodes, links, 'DIVIDE', op(nodes, links, 'SUBTRACT', clipped, lower),
                op(nodes, links, 'SUBTRACT', upper, lower))
    boost = value(nodes, 'Log boost')
    log_x = op(nodes, links, 'LOGARITHM', op(nodes, links, 'ADD', clipped, boost), math.e)
    log_low = op(nodes, links, 'LOGARITHM', op(nodes, links, 'ADD', lower, boost), math.e)
    log_high = op(nodes, links, 'LOGARITHM', op(nodes, links, 'ADD', upper, boost), math.e)
    logarithmic = op(nodes, links, 'DIVIDE', op(nodes, links, 'SUBTRACT', log_x, log_low),
                     op(nodes, links, 'SUBTRACT', log_high, log_low))
    use_log = value(nodes, 'Use log')
    transfer = op(nodes, links, 'ADD',
                  op(nodes, links, 'MULTIPLY', op(nodes, links, 'SUBTRACT', 1., use_log), linear),
                  op(nodes, links, 'MULTIPLY', use_log, logarithmic), name='Transfer')
    clamp = nodes.new('ShaderNodeClamp'); clamp.name = 'Transfer clamp'; links.new(transfer, clamp.inputs['Value'])
    centred = op(nodes, links, 'SUBTRACT', clamp.outputs['Result'], .5)
    adjusted = op(nodes, links, 'ADD',
                  op(nodes, links, 'MULTIPLY', centred, 1., name='Contrast'), .5)
    adjusted = op(nodes, links, 'MULTIPLY', adjusted, 1., name='Brightness')
    colour_clamp = nodes.new('ShaderNodeClamp'); links.new(adjusted, colour_clamp.inputs['Value'])
    index = op(nodes, links, 'MULTIPLY_ADD', colour_clamp.outputs['Result'], 255/256, .5/256)
    uv = nodes.new('ShaderNodeCombineXYZ'); uv.inputs['Y'].default_value = .5
    links.new(index, uv.inputs['X'])
    lut = nodes.new('ShaderNodeTexImage'); lut.name = 'Palette'; lut.extension = 'EXTEND'
    lut.interpolation = 'Closest'; lut.image = palette_image(token, 'GREY')
    links.new(uv.outputs[0], lut.inputs['Vector'])
    intensity_alpha = op(nodes, links, 'MULTIPLY', clamp.outputs['Result'], .5, name='Opacity')
    alpha = op(nodes, links, 'MULTIPLY', tex.outputs['Alpha'], intensity_alpha, name='Valid opacity')
    emission = nodes.new('ShaderNodeEmission'); links.new(lut.outputs['Color'], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader'); mix.name = 'Surface mix'; links.new(alpha, mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1]); links.new(emission.outputs[0], mix.inputs[2])
    output = nodes.new('ShaderNodeOutputMaterial'); links.new(mix.outputs[0], output.inputs['Surface'])
    return mat


def endpoints(stats, values):
    origin, scale = stats['texture_origin'], stats['texture_scale']
    if values['scaling'] == 'NORMALISED':
        actual = [stats['minimum'] + v*(stats['maximum']-stats['minimum'])
                  for v in (values['minimum'], values['maximum'])]
    else:
        actual = [values['minimum'], values['maximum']]
    mapped = [(v-origin)/scale for v in actual]
    if mapped[0] == mapped[1]:
        mapped[0] -= .5; mapped[1] += .5
    return mapped, actual


def apply_appearance(ob, values):
    stats = json.loads(ob['frelled_map_stats'])
    (lower, upper), actual = endpoints(stats, values)
    mat = ob.data.materials[0]; nodes = mat.node_tree.nodes
    nodes['Lower'].outputs[0].default_value = lower
    nodes['Upper'].outputs[0].default_value = upper
    nodes['Log boost'].outputs[0].default_value = max(0., -min(lower, upper))+1e-6
    nodes['Use log'].outputs[0].default_value = float(values['stretch'] == 'LOG')
    nodes['Brightness'].inputs[1].default_value = values['brightness']
    nodes['Contrast'].inputs[1].default_value = values['contrast']
    nodes['Opacity'].inputs[1].default_value = values['opacity']
    socket = nodes['Surface mix'].inputs[0]
    if values['display'] == 'TRANSPARENT':
        alpha = nodes['Valid opacity'].outputs[0]
        if not socket.links or socket.links[0].from_socket != alpha:
            mat.node_tree.links.new(alpha, socket)
    else:
        for link in list(socket.links): mat.node_tree.links.remove(link)
        socket.default_value = 1.
    shown_alpha = values['opacity'] if values['display'] == 'TRANSPARENT' else 1.
    mat.diffuse_color = (*mat.diffuse_color[:3], shown_alpha)
    ob.color = (*ob.color[:3], shown_alpha)
    nodes['Palette'].image = palette_image(ob['frelled_map_token'], values['palette'], values.get('reverse', False))
    saved = dict(values); saved['actual_endpoints'] = actual
    ob['frelled_map_appearance'] = json.dumps(saved, allow_nan=False)
    from . import map_legend
    for coll in map_legend.collections(bpy.context.scene):
        if coll.get('frelled_map_token') == ob['frelled_map_token']:
            map_legend.apply(coll, ob)
            map_legend.draw(bpy.context.scene, coll)


def appearance(props, context):
    if not context.scene: return
    key = key_for_settings(context.scene, props)
    if key is None: return
    owners = set(regions.selected(context)); values = settings(props)
    for ob in objects(context.scene, key):
        if ob.get('frelled_mapping_region') in owners: apply_appearance(ob, values)


def current_stats(props, context):
    if not context.scene: return None
    key = key_for_settings(context.scene, props)
    owners = regions.selected(context)
    owner = context.view_layer.objects.active
    if owner not in owners: owner = owners[0] if len(owners) == 1 else None
    ob = next((item for item in objects(context.scene, key)
               if item.get('frelled_mapping_region') == owner), None)
    return json.loads(ob['frelled_map_stats']) if ob else None


def set_scaling(props, value, context=None):
    if props.scaling == value: return
    context = context or bpy.context
    stats = current_stats(props, context)
    if stats:
        span = stats['maximum']-stats['minimum']
        if span:
            if value == 'NORMALISED':
                props.minimum = (props.minimum-stats['minimum'])/span
                props.maximum = (props.maximum-stats['minimum'])/span
            else:
                props.minimum = stats['minimum']+props.minimum*span
                props.maximum = stats['minimum']+props.maximum*span
        elif value == 'NORMALISED':
            props.minimum, props.maximum = 0., 1.
    props.scaling = value


def visible(scene, ob):
    owner = ob.get('frelled_mapping_region')
    hide = bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or owner.name not in scene.objects
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def update(scene):
    for ob in objects(scene):
        visible(scene, ob)
        # Bring saved opaque maps into the same no-holes contract as new maps.
        saved = json.loads(ob.get('frelled_map_appearance', '{}'))
        if saved.get('display') == 'OPAQUE' and ob.active_material:
            socket = ob.active_material.node_tree.nodes['Surface mix'].inputs[0]
            if socket.is_linked or socket.default_value != 1.:
                for link in list(socket.links): ob.active_material.node_tree.links.remove(link)
                socket.default_value = 1.
    from . import map_legend
    map_legend.update(scene)


def cleanup(token):
    for material_data in list(bpy.data.materials):
        if material_data.get('frelled_map_owner') == token and material_data.users == 0:
            bpy.data.materials.remove(material_data)
    for image in list(bpy.data.images):
        if image.get('frelled_map_owner') == token and image.users == 0:
            bpy.data.images.remove(image)


def remove(ob):
    token = ob['frelled_map_token']; mesh = ob.data
    from . import map_legend
    map_legend.remove_map(token)
    bpy.data.objects.remove(ob, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    cleanup(token)


def remove_owner(owner):
    targets = [ob for ob in bpy.data.objects if ob.get('frelled_scientific_map') and
               ob.get('frelled_mapping_region') == owner]
    for ob in targets: remove(ob)


def build(scene, owner, result, values):
    from .mapping import check_mesh_budget
    check_mesh_budget([4])
    token = uuid.uuid4().hex; ob = mesh = None
    data = result['data']; finite = np.isfinite(data)
    origin = result['minimum']
    scale = result['maximum']-result['minimum']
    if not scale: scale = max(1., abs(origin))
    scalar = np.where(finite, (data-origin)/scale, 0.).astype(np.float32)
    rgba = np.empty((*data.shape, 4), dtype=np.float32)
    rgba[:, :, :3] = scalar[:, :, None]; rgba[:, :, 3] = finite
    try:
        image = bpy.data.images.new(LABELS[result['product']]+' data', width=data.shape[1],
                                    height=data.shape[0], alpha=True, float_buffer=True)
        image['frelled_map_owner'] = token; image.colorspace_settings.name = 'Non-Color'
        image.use_half_precision = False; image.alpha_mode = 'STRAIGHT'; image.file_format = 'OPEN_EXR'
        image.pixels.foreach_set(rgba.ravel()); image.update(); image.pack()
        mat = material(image, token)
        low, high = result['low'], result['high']
        # UVs retain the extracted pixels' native footprint. Only the display
        # face is cropped to the exact region and the cube's spatial limits.
        face_low = np.maximum(result['bounds'][0][:2], (0., 0.))
        face_high = np.minimum(result['bounds'][1][:2], result['shape'][::-1][:2])
        corners = ((face_low[0], face_low[1]), (face_high[0], face_low[1]),
                   (face_high[0], face_high[1]), (face_low[0], face_high[1]))
        mesh = bpy.data.meshes.new(LABELS[result['product']]+' map')
        mesh.from_pydata([(x, 0, y) for x, y in corners], [], [(0, 1, 2, 3)])
        mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name='Map UV')
        for loop, (x, y) in zip(uv.data, corners):
            loop.uv = ((x-low[0])/(high[0]-low[0]), (y-low[1])/(high[1]-low[1]))
        ob = bpy.data.objects.new(owner.name+' '+LABELS[result['product']], mesh)
        ob['frelled_scientific_map'] = True; ob['frelled_map_token'] = token
        ob['frelled_map_plane'] = True; ob['frelled_map_depth'] = result['bounds'][1][2]
        ob['frelled_mapping_product'] = result['product']; ob['frelled_mapping_region'] = owner
        ob['frelled_mapping_hidden'] = False
        stored = {key: value for key, value in result.items() if key != 'data'}
        stored.update(texture_origin=origin, texture_scale=scale)
        ob['frelled_map_stats'] = json.dumps(stored, allow_nan=False)
        scene.collection.objects.link(ob)
        apply_appearance(ob, values)
        from . import map_legend
        map_legend.build(scene, ob)
        return ob
    except Exception:
        if ob is not None: bpy.data.objects.remove(ob, do_unlink=True)
        if mesh is not None and mesh.users == 0: bpy.data.meshes.remove(mesh)
        cleanup(token)
        raise


@region_history.map_operation()
def generate(context, key):
    scene = context.scene; owners = regions.selected(context)
    if not owners: raise ValueError('Select one or more regions first.')
    if key not in KEYS: raise ValueError('Choose a scientific image map first.')
    if not scene.frelled_analysis.filepath.strip(): raise ValueError('Select an Analysis FITS file first.')
    context.view_layer.update()
    path = bpy.path.abspath(scene.frelled_analysis.filepath)
    p = getattr(scene.frelled_mapping, key.lower()); values = settings(p)
    staged = []; reports = []
    try:
        for owner in owners:
            box = region_axes.bounds(scene, owner)
            result = science.extract(path, box, key, scene.frelled_analysis.rest_frequency,
                                     scene.frelled_analysis.convention)
            staged.append(build(scene, owner, result, values))
            reports.append(f'{owner.name}: {result["minimum"]:.6g} to {result["maximum"]:.6g} {result["units"]}'.rstrip())
    except Exception:
        for ob in staged: remove(ob)
        raise
    for ob in objects(scene, key):
        if ob not in staged and ob.get('frelled_mapping_region') in owners: remove(ob)
    for owner in owners: regions.display(owner, 'WIRE')
    map_layers.initialize(scene)
    update(scene)
    from . import renzogram_legend
    renzogram_legend.refresh_axes(scene)
    scene.frelled_mapping.status = LABELS[key]+': '+'. '.join(reports)
    return len(staged)


def action(context, action, key):
    owners = set(regions.selected(context))
    if not owners: raise ValueError('Select one or more regions first.')
    if action == 'GENERATE': return generate(context, key)
    targets = [ob for ob in objects(context.scene, key)
               if ob.get('frelled_mapping_region') in owners]
    if action == 'DELETE':
        for ob in targets: remove(ob)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners: ob.select_set(False)
        for ob in targets:
            ob['frelled_mapping_hidden'] = False; visible(context.scene, ob)
            ob.select_set(True); context.view_layer.objects.active = ob
    elif action == 'VISIBILITY':
        hide = bool(targets) and all(not ob.get('frelled_mapping_hidden', False) for ob in targets)
        for ob in targets: ob['frelled_mapping_hidden'] = hide; visible(context.scene, ob)
    update(context.scene)
    from . import renzogram_legend
    renzogram_legend.refresh_axes(context.scene)
    return len(targets)


def statistics(context, key):
    owners = regions.selected(context); active = context.view_layer.objects.active
    if active not in owners and len(owners) == 1: active = owners[0]
    ordered = ([active] if active in owners else []) + [owner for owner in owners if owner != active]
    lines = []
    for owner in ordered:
        ob = next((item for item in objects(context.scene, key)
                   if item.get('frelled_mapping_region') == owner), None)
        if ob:
            stats = json.loads(ob['frelled_map_stats']); unit = (' '+stats['units']).rstrip()
            lines.append(f'{owner.name}: {stats["minimum"]:.6g} to {stats["maximum"]:.6g}{unit} '
                         f'(5–95%: {stats["percentile05"]:.6g} to {stats["percentile95"]:.6g})')
    return lines or ['Actual range: available after generation.']
