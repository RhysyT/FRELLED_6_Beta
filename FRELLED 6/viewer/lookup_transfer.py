"""Finite PNG scalar transfers, with the existing appearance graph as fallback."""
import json
import bpy
import numpy as np
from . import palettes, scalar_encoding, transfer

VERSION = 1


def table(config):
    """Enumerate PNG16, including the exact PNG8 subset (indices 257*n)."""
    scalar = np.arange(65536, dtype=np.float64) / 65535
    alpha = transfer.remap(scalar, config['encoding'], *config['alpha_range'], config['alpha_log'])
    colour = transfer.remap(scalar, config['encoding'], *config['colour_range'], config['colour_log'])
    colour = np.clip((colour-.5)*config['contrast']+.5+config['brightness'], 0, 1)
    if config['affect']:
        alpha = np.clip((alpha-.5)*config['contrast']+.5+config['brightness'], 0, 1)
    alpha = alpha * config['opacity'] * (scalar > 0)
    alpha = np.where(alpha < config['clip'], 0., alpha)
    if config['scheme'] == 'GREY':
        rgb = np.repeat(colour[:, None], 3, axis=1)
    else:
        indices = np.minimum(np.floor(colour*256).astype(np.int32), 255)
        rgb = np.asarray(palettes.table(config['scheme']), dtype=np.float64)[indices, :3]
    result = np.empty((65536, 4), dtype=np.float32)
    result[:, :3] = rgb * np.asarray(config['tint'], dtype=np.float64)
    result[:, 3] = alpha
    if not np.isfinite(result).all():
        raise ValueError('Transfer table contains nonfinite values')
    return result.reshape(256, 256, 4)


def build(group):
    """Add a disconnected lookup branch without changing legacy node identities."""
    nodes, links = group.nodes, group.links
    output = next(n for n in nodes if n.type == 'GROUP_OUTPUT')
    legacy = nodes.new('NodeReroute'); legacy.name = 'Existing appearance'
    links.new(output.inputs['Shader'].links[0].from_socket, legacy.inputs[0])
    # Keep the fallback connected until a complete table has been uploaded.
    links.new(legacy.outputs[0], output.inputs['Shader'])
    scalar = nodes['Scalar input'].outputs['Scalar']

    def op(kind, *args):
        node = nodes.new('ShaderNodeMath'); node.operation = kind
        for i, value in enumerate(args):
            if isinstance(value, (float, int)):
                node.inputs[i].default_value = value
            else:
                links.new(value, node.inputs[i])
        return node.outputs[0]

    index = op('FLOOR', op('ADD', op('MULTIPLY', scalar, 65535), .5))
    x = op('DIVIDE', op('ADD', op('MODULO', index, 256), .5), 256)
    y = op('DIVIDE', op('ADD', op('FLOOR', op('DIVIDE', index, 256)), .5), 256)
    uv = nodes.new('ShaderNodeCombineXYZ')
    links.new(x, uv.inputs['X']); links.new(y, uv.inputs['Y'])
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Transfer lookup'
    tex.interpolation = 'Closest'; tex.extension = 'EXTEND'
    links.new(uv.outputs[0], tex.inputs['Vector'])
    emission = nodes.new('ShaderNodeEmission'); emission.name = 'Lookup emission'
    links.new(tex.outputs['Color'], emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader'); mix.name = 'Lookup appearance'
    links.new(tex.outputs['Alpha'], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1]); links.new(emission.outputs[0], mix.inputs[2])


def route(group, enabled):
    """Only rewire on transitions; ordinary redraws keep the compiled graph."""
    output = next(n for n in group.nodes if n.type == 'GROUP_OUTPUT').inputs['Shader']
    source = group.nodes['Lookup appearance' if enabled else 'Existing appearance'].outputs[0]
    if not output.links or output.links[0].from_socket != source:
        group.links.new(source, output)
        # Switching between parameter/palette and lookup textures changes the
        # active shader's attributes. Refresh the existing mesh batches once.
        for mesh in bpy.data.meshes:
            if mesh.get('frelled_owner') == group.get('frelled_owner'):
                mesh.update()
    if group.get('frelled_lookup_active') != enabled:
        group['frelled_lookup_active'] = enabled


def update(scene, group, manifest, props, *, count=1, visible=True):
    """Select the validated route and refresh only when its transfer changes."""
    # Independent volumes share a native mesh, but Direct GPU draws a single
    # volume's faces. Keep its table disconnected from the native shader.
    blink = count > 1 and scene.frelled_encoding.renderer == 'GPU' and visible
    eligible = ((count == 1 or blink) and not group.get('frelled_opaque')
                and group.get('frelled_mode', '3D') == '3D'
                and not group.get('frelled_colour_component')
                and not scene.get('frelled_components', False)
                and (count > 1 or not props.velocity_enabled) and not scene.frelled_encoding.half
                and scalar_encoding.format_for(manifest) in ('PNG8', 'PNG16'))
    if not eligible:
        if 'Existing appearance' in group.nodes:
            route(group, False)
        return
    prefix = 'colour' if props.independent_colours else 'live'
    def value(name):
        return props[name] if isinstance(props, bpy.types.PropertyGroup) else getattr(props, name)

    config = dict(encoding=manifest['settings'],
        alpha_range=(value('live_low'), value('live_high')),
        colour_range=(value(prefix+'_low'), value(prefix+'_high')),
        alpha_log=props.log_scale,
        colour_log=props.colour_log if props.independent_colours else props.log_scale,
        opacity=props.opacity*float(visible), clip=props.clip_alpha,
        brightness=props.brightness, contrast=props.contrast,
        affect=props.affect_transparency, scheme=props.scheme, tint=tuple(props.base_colour))
    signature = json.dumps([VERSION, config], sort_keys=True)
    tex = group.nodes.get('Transfer lookup')
    if (tex is not None and tex.image is not None
            and group.get('frelled_lookup_signature') == signature):
        route(group, count == 1)
        return
    try:
        pixels = table(config)
    except (ValueError, OverflowError, FloatingPointError):
        group.pop('frelled_lookup_signature', None)
        if 'Existing appearance' in group.nodes:
            route(group, False)
        return
    if tex is None:
        build(group)
        tex = group.nodes['Transfer lookup']
    if tex.image is None:
        image = bpy.data.images.new('FRELLED transfer lookup', width=256, height=256,
                                    alpha=True, float_buffer=True)
        image['frelled_owner'] = group['frelled_owner']
        image['frelled_transfer_lookup'] = True
        image.colorspace_settings.name = 'Non-Color'
        image.alpha_mode = 'CHANNEL_PACKED'
        image.use_half_precision = False
        tex.image = image
    tex.image.pixels.foreach_set(pixels.ravel())
    tex.image.update()
    # This is an internal control texture, not a separately edited user image.
    # Pack in memory so closing Blender does not offer to save it separately.
    tex.image.pack()
    group['frelled_lookup_signature'] = signature
    route(group, count == 1)
