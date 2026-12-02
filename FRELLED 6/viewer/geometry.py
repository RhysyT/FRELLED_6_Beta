"""Direct 3D stacks and 2D planes, sharing owned scalar images."""
import json
import uuid
from array import array
from . import component_visibility
import bpy
from .transfer import coordinates, display_parameters as log_parameters
from .shader_transfer import set_value
from . import palettes, display_parameters, spectral, velocity

AXES = spectral.AXES
UVS = ((0, 0), (1, 0), (1, 1), (0, 1))
_image_lookup = {}
_range_ui = {}


def clear_image_lookup(token=None):
    if token is None:
        _range_ui.clear()
        _image_lookup.clear()
    else:
        _image_lookup.pop(token, None)


def dataset_image(token, path, created=None, *, scene=None):
    """One datablock per dataset/file, shared by both modes and retained on save."""
    from pathlib import Path
    key = str(Path(path).resolve())
    if token not in _image_lookup:
        _image_lookup[token] = {
            str(Path(bpy.path.abspath(im.filepath)).resolve()): im
            for im in bpy.data.images
            if im.get('frelled_owner') == token and not im.get('frelled_palette') and im.filepath}
    lookup = _image_lookup[token]
    from . import shared_images
    retained = shared_images.packed_path(key)
    if retained is not None:
        lookup[key] = retained
    if key not in lookup:
        im = owned(bpy.data.images.load(key, check_existing=False), token)
        im.colorspace_settings.name = 'Non-Color'
        im.use_half_precision = False
        im.alpha_mode = 'NONE'
        lookup[key] = im
        if created is not None:
            created.append(('images', im))
    im = lookup[key]
    if scene is not None and hasattr(scene, 'frelled_encoding'):
        from . import encoding_controls
        configured = encoding_controls.configure_image(scene, im)
        if configured != im and created is not None:
            created.append(('images', configured))
        im = lookup[key] = configured
    im.use_fake_user = True
    return im


def owned(block, token):
    block['frelled_owner'] = token
    return block


def palette_image(token, scheme):
    """Small, packed lookup shared by all slices belonging to this dataset."""
    for image in bpy.data.images:
        if image.get('frelled_owner') == token and image.get('frelled_palette') == scheme:
            return image
    image = owned(bpy.data.images.new('FRELLED palette ' + scheme, width=256, height=1,
                                      alpha=True, float_buffer=True), token)
    image['frelled_palette'] = scheme
    image.colorspace_settings.name = 'Non-Color'
    image.use_half_precision = False
    image.pixels.foreach_set(palettes.table(scheme).ravel())
    image.update()
    image.pack()
    return image


def set_palette(group, token, scheme):
    if group.get('frelled_appearance_version', 0) < 4:
        set_value(group.nodes['Use palette'].inputs[0], float(scheme != 'GREY'))
    tex = group.nodes['Palette']
    if scheme != 'GREY' and (tex.image is None or tex.image.get('frelled_palette') != scheme):
        tex.image = palette_image(token, scheme)


def appearance_group(token, props, group=None, *, opaque=False):
    """Same scalar/colour calculation, with either a 3D mix or opaque output.

    Opaque callers supply an isolated slice and reuse the scalar image cache.
    """
    if group is None:
        group = owned(bpy.data.node_groups.new('FRELLED appearance', 'ShaderNodeTree'), token)
        group.interface.new_socket(name='Scalar', in_out='INPUT', socket_type='NodeSocketFloat')
        group.interface.new_socket(name='Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
    if not any(s.name == 'Spectral' and s.in_out == 'INPUT' for s in group.interface.items_tree):
        group.interface.new_socket(name='Spectral', in_out='INPUT', socket_type='NodeSocketFloat')
    nodes, links = group.nodes, group.links
    nodes.clear()
    group['frelled_appearance_version'] = 6
    group['frelled_opaque'] = opaque
    inp, out = nodes.new('NodeGroupInput'), nodes.new('NodeGroupOutput')
    inp.name = 'Scalar input'
    from . import shader_transfer
    shader_transfer.build(nodes, links, inp.outputs['Scalar'])
    remap = nodes.new('ShaderNodeMapRange'); remap.name = 'Live range'; remap.clamp = True
    links.new(inp.outputs['Scalar'], remap.inputs['Value'])
    remap.inputs['From Min'].default_value = 0
    remap.inputs['From Max'].default_value = 1
    colour_remap = nodes.new('ShaderNodeMapRange'); colour_remap.name = 'Colour range'; colour_remap.clamp = True
    links.new(inp.outputs['Scalar'], colour_remap.inputs['Value'])
    colour_remap.inputs['From Min'].default_value = 0
    colour_remap.inputs['From Max'].default_value = 1
    center = nodes.new('ShaderNodeMath'); center.operation = 'SUBTRACT'; center.inputs[1].default_value = .5
    links.new(colour_remap.outputs[0], center.inputs[0])
    contrast = nodes.new('ShaderNodeMath'); contrast.operation = 'MULTIPLY'; contrast.name = 'Contrast'
    contrast.inputs[1].default_value = props.contrast
    links.new(center.outputs[0], contrast.inputs[0])
    brightness = nodes.new('ShaderNodeMath'); brightness.operation = 'ADD'; brightness.name = 'Brightness'
    brightness.inputs[1].default_value = .5 + props.brightness; brightness.use_clamp = True
    links.new(contrast.outputs[0], brightness.inputs[0])
    alpha_center = nodes.new('ShaderNodeMath'); alpha_center.operation = 'SUBTRACT'; alpha_center.inputs[1].default_value = .5
    links.new(remap.outputs[0], alpha_center.inputs[0])
    alpha_contrast = nodes.new('ShaderNodeMath'); alpha_contrast.operation = 'MULTIPLY'; alpha_contrast.name = 'Opacity contrast'
    alpha_contrast.inputs[1].default_value = props.contrast
    links.new(alpha_center.outputs[0], alpha_contrast.inputs[0])
    alpha_brightness = nodes.new('ShaderNodeMath'); alpha_brightness.operation = 'ADD'; alpha_brightness.name = 'Opacity brightness'
    alpha_brightness.inputs[1].default_value = .5 + props.brightness; alpha_brightness.use_clamp = True
    links.new(alpha_contrast.outputs[0], alpha_brightness.inputs[0])
    alpha_source = nodes.new('ShaderNodeMixRGB'); alpha_source.name = 'Affect transparency'
    alpha_source.inputs[0].default_value = float(props.affect_transparency)
    links.new(remap.outputs[0], alpha_source.inputs[1])
    links.new(alpha_brightness.outputs[0], alpha_source.inputs[2])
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
    colour_scalar = brightness.outputs[0]
    if opaque:
        # Invalid and below-export-range samples share encoded zero. Keep them
        # at the palette minimum, even with non-neutral brightness/contrast.
        zero = nodes.new('ShaderNodeMath'); zero.operation = 'MULTIPLY'
        links.new(colour_scalar, zero.inputs[0]); links.new(valid.outputs[0], zero.inputs[1])
        colour_scalar = zero.outputs[0]
    # Matplotlib selects floor(s*256), capped at 255. Address texel centres
    # explicitly; nearest sampling must never interpolate categorical maps.
    times = nodes.new('ShaderNodeMath'); times.operation = 'MULTIPLY'; times.inputs[1].default_value = 256
    links.new(colour_scalar, times.inputs[0])
    floor = nodes.new('ShaderNodeMath'); floor.operation = 'FLOOR'
    links.new(times.outputs[0], floor.inputs[0])
    cap = nodes.new('ShaderNodeMath'); cap.operation = 'MINIMUM'; cap.inputs[1].default_value = 255
    links.new(floor.outputs[0], cap.inputs[0])
    centre = nodes.new('ShaderNodeMath'); centre.operation = 'ADD'; centre.inputs[1].default_value = .5
    links.new(cap.outputs[0], centre.inputs[0])
    uv = nodes.new('ShaderNodeCombineXYZ'); uv.inputs['Y'].default_value = .5
    divide = nodes.new('ShaderNodeMath'); divide.operation = 'DIVIDE'; divide.inputs[1].default_value = 256
    links.new(centre.outputs[0], divide.inputs[0]); links.new(divide.outputs[0], uv.inputs['X'])
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Palette'
    tex.interpolation = 'Closest'; tex.extension = 'EXTEND'
    links.new(uv.outputs[0], tex.inputs['Vector'])
    choose = nodes.new('ShaderNodeMixRGB'); choose.name = 'Use palette'
    links.new(colour_scalar, choose.inputs[1]); links.new(tex.outputs['Color'], choose.inputs[2])
    links.new(choose.outputs[0], colour.inputs[2])
    emission = nodes.new('ShaderNodeEmission')
    links.new(colour.outputs[0], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(alpha.outputs[0], mix.inputs[0]); links.new(transparent.outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2]); links.new(mix.outputs[0], out.inputs['Shader'])
    if opaque:
        links.new(emission.outputs[0], out.inputs['Shader'])
    channels, tint = display_parameters.build(group, token)
    links.new(velocity.build(group, colour.outputs[0], colour_scalar, channels[13], channels[14], opaque),
              emission.inputs['Color'])
    for name, first in (('Live range', 0), ('Colour range', 2)):
        links.new(channels[first], nodes[name].inputs['From Min'])
        links.new(channels[first+1], nodes[name].inputs['From Max'])
    for name, channel in (('Opacity', 4), ('Clip Alpha', 5), ('Contrast', 6), ('Opacity contrast', 6),
                          ('Brightness', 7), ('Opacity brightness', 7), ('Affect transparency', 11), ('Use palette', 12)):
        links.new(channels[channel], nodes[name].inputs[0 if name in ('Affect transparency', 'Use palette') else 1])
    links.new(tint, nodes['Base colour'].inputs[1])
    shader_transfer.display(group, channels)
    display_parameters.update(group, [0,1,0,1,props.opacity,props.clip_alpha,props.contrast,.5+props.brightness,
                                      *props.base_colour,float(props.affect_transparency),float(props.scheme!='GREY'),
                                      float(props.velocity_enabled),1,0])
    set_palette(group, token, props.scheme)
    velocity.palette(group, token, props.velocity_scheme)
    if any(s.name=='Component colour' for s in group.interface.items_tree):
        from . import components
        components.expose(group)
    return group


def live_range_description(label, mode='3D'):
    opacity = 'transparent' if label == 'Minimum' else 'opaque'
    meaning = ('map to the bottom' if label == 'Minimum' else 'map to the top') + ' of the colour scale'
    if mode == '3D':
        meaning = 'are ' + opacity
    return label + (f' level of the data, i.e. setting which data values {meaning}. '
                    'Cannot be adjusted beyond the values set in the "Main data controls" panel : '
                    'reload the data if you need a wider range. Crossing Min and Max reverses this transfer')


def reset_live_range(scene):
    from . import volumes
    entry = volumes.active(scene)
    settings = (entry['manifest'] if entry else json.loads(scene['frelled_manifest']))['settings']
    props = scene.frelled
    scene.pop('frelled_min_drag_floors', None)
    for key, value in (('live_low', settings['low']), ('live_high', settings['high']),
                       ('colour_low', settings['low']), ('colour_high', settings['high'])):
        props[key] = float(value)
        description = live_range_description('Minimum' if key.endswith('_low') else 'Maximum')
        props.id_properties_ui(key).update(min=float(settings['low']), max=float(settings['high']),
                                          soft_min=float(settings['low']), soft_max=float(settings['high']),
                                          precision=6, description=description)


def set_appearance(scene):
    from . import modes, volumes
    if modes.updating:
        return
    token = scene.get('frelled_dataset')
    if not token:
        return
    props = scene.frelled
    entry = volumes.active(scene)
    settings = (entry['manifest'] if entry else json.loads(scene['frelled_manifest']))['settings']
    if 'live_low' not in props:
        reset_live_range(scene)
    from . import shader_transfer
    from . import projection_gpu
    a,b=projection_gpu.display_limits(scene,settings)
    ranges = {}
    ui_key = (token, entry['id'] if entry else None, modes.current(scene), a, b,
              *(props.get(k) for k in ('live_low', 'live_high', 'colour_low', 'colour_high')))
    update_ui = _range_ui.get(scene.as_pointer()) != ui_key
    previous_ui = _range_ui.get(scene.as_pointer())
    scope = json.dumps(ui_key[:5])
    overrides = json.loads(scene.get('frelled_min_drag_floors', '{}')) if update_ui else {}
    floors = overrides.get(scope, {})
    for prefix in ('live', 'colour'):
        for suffix, value in (('low', a), ('high', b)):
            key = prefix + '_' + suffix
            if key not in props:
                props[key] = float(value)
            if update_ui:
                partner = float(props.get(prefix + ('_high' if suffix == 'low' else '_low'), value))
                soft_min, soft_max = a, b
                if suffix == 'low':
                    current = max(a, min(float(props[key]), b))
                    index = 5 if prefix == 'live' else 7
                    minimum_changed = (previous_ui is None or previous_ui[:5] != ui_key[:5] or
                                       previous_ui[index] != props[key])
                    if prefix in floors:
                        # Dragging stays above the remembered floor. Typing below
                        # it deliberately relaxes that restriction to the new value.
                        floors[prefix] = max(a, min(floors[prefix], current, b))
                    elif minimum_changed and current > partner:
                        floors[prefix] = current
                    soft_min, soft_max = (floors[prefix], b) if prefix in floors else (a, partner)
                soft_min, soft_max = max(a, min(soft_min, b)), max(a, min(soft_max, b))
                # Float UI steps are hundredths. Cap below 100 so Blender keeps
                # six decimals even for whole numbers. Slider dragging still
                # uses the adaptive soft span independently of this click step.
                step = max(1e-6, min(99., float(soft_max-soft_min)))
                props.id_properties_ui(key).update(min=float(a), max=float(b),
                    soft_min=float(soft_min), soft_max=float(soft_max), step=step,
                    precision=6, description=(('Minimum' if suffix=='low' else 'Maximum')+' summed data level'
                        if (a,b)!=(settings['low'],settings['high']) else live_range_description('Minimum' if suffix == 'low' else 'Maximum',
                                                                   '2D' if prefix == 'colour' else ('3D' if volumes.multiple(scene) else modes.current(scene)))))
        lo = max(a, min(float(props[prefix+'_low']), b))
        hi = max(a, min(float(props[prefix+'_high']), b))
        for suffix, value in (('low', lo), ('high', hi)):
            if props[prefix+'_'+suffix] != value:
                props[prefix+'_'+suffix] = value
        ranges[prefix] = (lo, hi)
    if update_ui and floors:
        overrides[scope] = floors
        scene['frelled_min_drag_floors'] = json.dumps(overrides)
    _range_ui[scene.as_pointer()] = ui_key
    opacity_log = props.log_scale
    colour_log = props.colour_log if props.independent_colours else opacity_log
    low, high = coordinates(settings, *ranges['live'], opacity_log)
    colour_low, colour_high = coordinates(settings, *ranges['colour' if props.independent_colours else 'live'], colour_log)
    for group in bpy.data.node_groups:
        if (token and group.get('frelled_owner') == token
                and group.get('frelled_mode', '3D') == modes.current(scene)
                and (not entry or group.get('frelled_volume_id',entry['id']) == entry['id'])):
            if group.get('frelled_appearance_version') != 6:
                appearance_group(token, props, group, opaque=bool(group.get('frelled_opaque', False)))
                spectral.upgrade(scene)
            shader_transfer.configure(group, settings, opacity_log, colour_log)
            set_palette(group, token, props.scheme)
            velocity.palette(group, token, props.velocity_scheme)
            companion_enabled = any(v['id']==group.get('frelled_colour_component') and v['visible']
                                    for v in volumes.entries(scene))
            display_parameters.update(group, [low,high,colour_low,colour_high,
                props.opacity * float(entry['visible'] and not entry.get('images_missing', False) if entry else True),props.clip_alpha,props.contrast,.5+props.brightness,
                *props.base_colour,float(props.affect_transparency),float(props.scheme!='GREY'),
                float(props.velocity_enabled and not volumes.multiple(scene)),modes.manifest(scene)['shape'][0],float(companion_enabled)]
                + log_parameters(*ranges['live'],opacity_log)
                + log_parameters(*ranges['colour' if props.independent_colours else 'live'],colour_log))
            from . import lookup_transfer
            lookup_transfer.update(scene, group, entry['manifest'] if entry else modes.manifest(scene), props,
                count=max(1, len(volumes.entries(scene))),
                visible=entry['visible'] and not entry.get('images_missing', False) if entry else True)
    from . import components
    if components.enabled(scene):
        volumes.stash(scene)
        volumes.update_all(scene)



def material(path, token, group, index, *, image=None):
    # Opaque slice materials pass the 3D slice's existing image datablock.
    if image is None:
        image = dataset_image(token, path)
    image.colorspace_settings.name = 'Non-Color'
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
    spectral.connect(mat)
    return mat


def vertices(projection, index, shape):
    nz, ny, nx = shape
    if projection == 'XY':
        points = [(0,0,index),(nx,0,index),(nx,ny,index),(0,ny,index)]
    elif projection == 'XZ':
        points = [(0,index,0),(nx,index,0),(nx,index,nz),(0,index,nz)]
    else:
        points = [(index,0,0),(index,ny,0),(index,ny,nz),(index,0,nz)]
    return [spectral.world(point) for point in points]


def dispose_dataset(token):
    if not token:
        return
    from . import direct_gpu
    direct_gpu.dispose_dataset(token)
    for kind in ('objects', 'collections', 'meshes', 'materials', 'node_groups', 'images'):
        collection = getattr(bpy.data, kind)
        blocks = [block for block in collection if block.get('frelled_owner') == token]
        if blocks:
            bpy.data.batch_remove(ids=blocks)
    clear_image_lookup(token)
    from . import modes
    modes.forget(token)


def build_cube(scene, manifest, token=None, mode='3D'):
    """Generator: yield between image batches; caller commits only on completion."""
    from . import sampling, volumes
    if volumes.entries(scene) and token == scene.get('frelled_dataset'):
        yield from volumes.build(scene, volumes.entries(scene), token, mode)
        return
    manifest = sampling.normalize(manifest)
    token = token or uuid.uuid4().hex
    stretch = scene.frelled.spectral_stretch if token == scene.get('frelled_dataset') else 1.
    created = []

    def track(kind, block):
        owned(block, token)
        block['frelled_mode'] = mode
        created.append((kind, block))
        return block

    try:
        previous_images = {im.as_pointer() for im in bpy.data.images}
        group = track('node_groups', appearance_group(token, scene.frelled, opaque=mode == '2D'))
        created.extend(('images', im) for im in bpy.data.images if im.as_pointer() not in previous_images)
        for projection, paths in manifest['projections'].items():
            original_size = manifest['shape'][sampling.AXIS[projection]]
            slice_indices = manifest['indices'][projection]
            expected = len(paths)
            coll = track('collections', bpy.data.collections.new('FRELLED ' + mode + ' ' + projection))
            coll['projection'] = projection
            scene.collection.children.link(coll)
            coll.hide_viewport = coll.hide_render = True
            mesh = track('meshes', bpy.data.meshes.new('FRELLED ' + mode + ' ' + projection))
            ob = track('objects', bpy.data.objects.new('FRELLED ' + mode + ' ' + projection, mesh))
            ob.hide_select = True
            coll.objects.link(ob)
            mesh['frelled_coordinates'] = 3
            if mode == '2D':
                frame = max(1, (expected + 1) // 2)
                mesh.from_pydata(vertices(projection, 0, manifest['shape']), [], [(0,1,2,3)])
                uv = mesh.uv_layers.new(name='SliceUV')
                uv.data.foreach_set('uv', array('f', [c for pair in UVS for c in pair]))
                im = dataset_image(token, paths[frame-1], created, scene=scene)
                mat = track('materials', material(None, token, group, frame-1, image=im))
                mesh.materials.append(mat)
                ob['frelled_frame'] = frame
                spectral.coordinates(ob, projection, mode, manifest)
                spectral.transform(ob, projection, mode, manifest, stretch)
                mesh.update()
                yield 'Preparing 2D ' + projection
                continue
            points = [v for i in slice_indices for v in vertices(projection, i, manifest['shape'])]
            mesh.from_pydata(points, [], [(i*4, i*4+1, i*4+2, i*4+3) for i in range(expected)])
            uv = mesh.uv_layers.new(name='SliceUV')
            uv.data.foreach_set('uv', array('f', [c for _ in range(expected) for pair in UVS for c in pair]))
            for index, path in enumerate(paths):
                im = dataset_image(token, path, created, scene=scene)
                mesh.materials.append(track('materials', material(None, token, group, index, image=im)))
                mesh.polygons[index].material_index = index
                if index % 16 == 15 or index+1 == expected:
                    yield f'Importing {projection}: {index+1}/{expected}'
            mesh.update()
            spectral.coordinates(ob, projection, mode, manifest)
            spectral.transform(ob, projection, mode, manifest, stretch)
        from . import gpu_preparation
        yield from gpu_preparation.textures(scene, token, [block for kind, block in created if kind == 'images'])
        yield 'Finishing import'
    except BaseException:
        # A lazy mode build shares a token with the already visible dataset.
        # Remove only this construction's resources, never the existing mode.
        for kind in ('objects', 'collections', 'meshes', 'materials', 'node_groups', 'images'):
            for created_kind, block in created:
                if created_kind == kind:
                    if kind == 'images' and block.users > int(block.use_fake_user):
                        continue  # The active mode acquired this shared image.
                    getattr(bpy.data, kind).remove(block, do_unlink=True)
        clear_image_lookup(token)
        raise


def reverse_slots(mesh, reverse):
    if bool(mesh.get('reverse_order', False)) == reverse:
        return
    materials = list(mesh.materials)
    indices = array('i', [0]) * len(mesh.polygons)
    mesh.polygons.foreach_get('material_index', indices)
    mesh.materials.clear()
    if mesh.get('frelled_interleaved'):
        order = sorted(range(len(materials)), key=lambda i: (
            (-1 if reverse else 1)*materials[i]['slice_index'], -materials[i]['frelled_volume_order']))
    else:
        order = list(reversed(range(len(materials))))
    inverse = [0]*len(order)
    for new, old in enumerate(order):
        inverse[old] = new
        mat = materials[old]
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', array('i', (inverse[i] for i in indices)))
    mesh['reverse_order'] = reverse
    mesh.update()


def choose_projection(direction, current=None, available=None):
    scores = {p: abs(direction[a]) for p, a in AXES.items() if available is None or p in available}
    best = max(scores, key=scores.get)
    return current if current in scores and scores[best] < scores[current]*1.06 else best


def apply_projection(scene, projection, negative):
    from . import modes, volumes
    token = scene.get('frelled_dataset')
    items = volumes.entries(scene)
    eyes_visible = (any(v['visible'] for v in items) if items and volumes.exclusive(scene)
                    else len(items)!=1 or items[0]['visible'])
    for coll in scene.collection.children:
        if token and coll.get('frelled_owner') == token:
            visible = (coll['projection'] == projection and coll.get('frelled_mode', '3D') == modes.current(scene)
                       and not (modes.current(scene) == '3D' and scene.get('frelled_2d_preview'))
                       and scene.frelled.show_fits
                       and eyes_visible
                       and not (modes.current(scene) == '2D' and scene.get('frelled_slice_error')))
            # Keep collections in the dependency graph. Disabling a collection
            # rebuilds Eevee's visible geometry/material state on every switch.
            # Per-view-layer object hiding retains that state for fast orbiting.
            hidden = not visible
            was_disabled = coll.hide_viewport
            if was_disabled:
                coll.hide_viewport = False  # Also migrates previously saved viewers.
            for layer in scene.view_layers:
                if was_disabled:
                    layer.update()  # Newly enabled objects need view-layer bases first.
                for ob in coll.objects:
                    locked = component_visibility.selection_lock(scene, ob, True)
                    if locked and ob.name in layer.objects and ob.select_get(view_layer=layer):
                        ob.select_set(False, view_layer=layer)
                    if ob.hide_select != locked: ob.hide_select = locked
                    if ob.name in layer.objects and ob.hide_get(view_layer=layer) != hidden:
                        ob.hide_set(hidden, view_layer=layer)
            if coll.hide_render != hidden:
                coll.hide_render = hidden
            if visible and modes.current(scene) == '3D':
                reverse_slots(coll.objects[0].data, negative)
    if scene.get('frelled_projection') != projection:
        scene['frelled_projection'] = projection
    from . import renzograms
    renzograms.update(scene)
    from . import query_markers
    query_markers.sync_projection(scene)
    from . import axes
    axes.update(scene, projection=projection,
                negative=bool(scene.get('frelled_negative', False)) if modes.current(scene) == '2D' else negative)
    from . import regions
    regions.update_visibility(scene)
