"""Per-region colour bars for planar scientific maps and flux contours."""
from . import component_visibility
import json
import math
import uuid

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import axes, palettes, legend_typography

ORDER = ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2', 'FLUX_CONTOURS', 'PEAK_CONTOURS')
_signatures = {}
_spectral_choices = {}


def collections(scene):
    return [c for c in scene.collection.children if c.get('frelled_scientific_map_legend')]


def source(scene, coll):
    token = coll.get('frelled_map_token')
    return next((ob for ob in scene.objects if
                 (ob.get('frelled_scientific_map') or ob.get('frelled_flux_contour_map')) and
                 ob.get('frelled_map_token') == token), None)


def base_visible(scene, ob):
    from . import isosurface_legend, renzogram_legend, regions
    if ob is None or ob.get('frelled_mapping_hidden'):
        return False
    owner = ob.get('frelled_mapping_region')
    if owner is None or owner.name not in scene.objects or regions.figure_hidden(owner) or component_visibility.slice_hidden(owner):
        return False
    if isosurface_legend.replaces(scene, owner) or renzogram_legend.replaces(scene, owner):
        return False
    rank = ORDER.index(ob['frelled_mapping_product'])
    return not any(other != ob and (other.get('frelled_scientific_map') or
                                   other.get('frelled_flux_contour_map')) and
                   other.get('frelled_mapping_region') == owner and
                   other.get('frelled_mapping_product') in ORDER[:rank] and
                   not other.get('frelled_mapping_hidden')
                   for other in scene.objects)


def spectral_appearance(ob):
    if not ob.get('frelled_flux_contour_map'):
        return None
    try:
        appearance = json.loads(ob['frelled_contour_appearance'])
    except (KeyError, ValueError):
        return None
    return appearance if appearance['colour_by'] == 'SPECTRAL' else None


def spectral_identity(ob):
    appearance = spectral_appearance(ob)
    endpoints = ob['frelled_contour_world_ranges'][appearance['colour_range']]
    stats = json.loads(ob['frelled_contour_stats'])
    return (appearance['palette'], appearance.get('reverse', False), stats['spectral_title'],
            tuple(f'{float(value):.12g}' for value in endpoints))


def spectral_source(scene):
    """Choose one bar for all visible spectral-coloured contour regions."""
    from . import flux_contours, regions
    all_maps = [ob for ob in flux_contours.objects(scene)
                if spectral_appearance(ob) and spectral_appearance(ob)['palette'] != 'SINGLE' and
                not ob.get('frelled_mapping_hidden') and
                not regions.figure_hidden(ob.get('frelled_mapping_region')) and
                not component_visibility.slice_hidden(ob.get('frelled_mapping_region')) and
                ob.get('frelled_mapping_region') is not None and
                ob.get('frelled_mapping_region').name in scene.objects]
    if len({ob.get('frelled_mapping_region') for ob in all_maps}) < 2:
        return None
    available = [ob for ob in all_maps if base_visible(scene, ob)]
    if not available:
        return None
    selected = set(bpy.context.selected_objects) if bpy.context.scene == scene else set()
    groups = {}
    for ob in available:
        if ob.get('frelled_mapping_region') in selected:
            groups.setdefault(spectral_identity(ob), []).append(ob)
    matched = [group for group in groups.values()
               if len({ob.get('frelled_mapping_region') for ob in group}) >= 2]
    if matched:
        available = max(matched, key=lambda group: len({ob.get('frelled_mapping_region') for ob in group}))
    return min(available, key=lambda ob: (
        ob.get('frelled_mapping_region').get('frelled_region') != 'WHOLE_CUBE',
        spectral_appearance(ob)['colour_range'] != 'GLOBAL',
        ORDER.index(ob['frelled_mapping_product']), ob.name))


def visible(scene, coll):
    ob = source(scene, coll)
    if not base_visible(scene, ob):
        return False
    if spectral_appearance(ob) and ob != spectral_source(scene):
        return False
    return True


def replaces(scene, owner):
    return any(c.get('frelled_mapping_region') == owner and visible(scene, c)
               for c in collections(scene))


def any_visible(scene):
    return any(visible(scene, c) for c in collections(scene))


def dispose(coll):
    token = coll['frelled_scientific_map_legend']
    _signatures.pop(coll.as_pointer(), None)
    for ob in list(coll.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and data.users == 0:
            (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.curves).remove(data)
    bpy.data.collections.remove(coll)
    for mat in list(bpy.data.materials):
        if mat.get('frelled_scientific_map_legend') == token and mat.users == 0:
            bpy.data.materials.remove(mat)
    for image in list(bpy.data.images):
        if image.get('frelled_scientific_map_legend') == token and image.users == 0:
            bpy.data.images.remove(image)


def remove_map(token):
    for coll in list(bpy.data.collections):
        if coll.get('frelled_map_token') == token and coll.get('frelled_scientific_map_legend'):
            dispose(coll)


def emission(token, name):
    mat = bpy.data.materials.new(name)
    mat['frelled_scientific_map_legend'] = token
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    colour = mat.node_tree.nodes.new('ShaderNodeEmission'); colour.name = 'Colour'
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(colour.outputs[0], output.inputs['Surface'])
    return mat


def build(scene, map_object):
    owner = map_object['frelled_mapping_region']
    from . import maps, flux_contours
    labels = {**maps.LABELS, **flux_contours.LABELS}
    name = owner.name+' '+labels[map_object['frelled_mapping_product']]+' colour bar'
    coll = bpy.data.collections.new(name)
    token = uuid.uuid4().hex
    coll['frelled_scientific_map_legend'] = token
    coll['frelled_map_token'] = map_object['frelled_map_token']
    coll['frelled_mapping_region'] = owner
    scene.collection.children.link(coll)
    try:
        mesh = bpy.data.meshes.new('Map colour bar')
        mesh.from_pydata([(0,0,0),(1,0,0),(1,0,1),(0,0,1)], [], [(0,1,2,3)])
        uv = mesh.uv_layers.new()
        for loop, point in zip(uv.data, ((0,0),(0,1),(1,1),(1,0))): loop.uv = point
        bar = bpy.data.objects.new(name, mesh); coll.objects.link(bar)
        bar['frelled_legend_part'] = 'bar'
        mat = emission(token, 'Map colour bar'); mesh.materials.append(mat)
        image = bpy.data.images.new('Map colour bar', width=256, height=1,
                                    alpha=True, float_buffer=True)
        image['frelled_scientific_map_legend'] = token
        image.colorspace_settings.name = 'Non-Color'
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.name = 'Ramp'
        tex.image = image; tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
        mat.node_tree.links.new(tex.outputs['Color'], mat.node_tree.nodes['Colour'].inputs['Color'])
        textmat = emission(token, 'Map colour bar labels')
        ticks = bpy.data.objects.new(name+' ticks', bpy.data.curves.new('Map colour bar ticks', 'CURVE'))
        coll.objects.link(ticks); ticks['frelled_legend_part'] = 'ticks'
        ticks.data.dimensions = '3D'; ticks.data.materials.append(textmat)
        for i in range(6):
            label = bpy.data.objects.new(name+' label', bpy.data.curves.new('Map colour bar label', 'FONT'))
            coll.objects.link(label); label['frelled_legend_label'] = i
            label.data.materials.append(textmat)
        for ob in coll.objects:
            ob['frelled_mapping_region'] = owner
            ob['frelled_mapping_product'] = map_object['frelled_mapping_product']
        apply(coll, map_object)
        for layer in scene.view_layers: layer.update()
        draw(scene, coll, force=True)
        return coll
    except Exception:
        dispose(coll)
        raise


def apply(coll, map_object):
    from . import maps, flux_contours
    if map_object.get('frelled_flux_contour_map'):
        appearance = json.loads(map_object['frelled_contour_appearance'])
        stats = json.loads(map_object['frelled_contour_stats'])
        levels = map_object['frelled_contour_levels']
        spacing = appearance.get('spacing', map_object.get('frelled_contour_spacing', 'ADD'))
        spectral = appearance['colour_by'] == 'SPECTRAL'
        endpoints = (map_object['frelled_contour_world_ranges'][appearance['colour_range']]
                     if spectral else [levels[0], levels[-1]])
        title = 'Spectral position: '+stats['spectral_title'] if spectral else ''
        signature = json.dumps([appearance, list(endpoints), title])
        if coll.get('frelled_legend_appearance') == signature:
            return
        table = None if appearance['palette'] == 'SINGLE' else palettes.table(appearance['palette'], appearance.get('reverse', False))
        if appearance['palette'] == 'SINGLE':
            rgba = np.tile([*appearance['colour'], 1.], (256, 1))
        elif not spectral and len(levels) == 1:
            rgba = np.tile(table[128], (256, 1))
        elif not spectral and spacing == 'MULTIPLY':
            values = np.linspace(levels[0], levels[-1], 256)
            fractions = flux_contours.level_fraction(values, (levels[0], levels[-1]), 'MULTIPLY',
                                                      appearance.get('scaling', map_object.get('frelled_contour_scaling', 'ACTUAL')),
                                                      stats)
            rgba = table[np.rint(fractions*255).astype(int)]
        else:
            rgba = table
        bar = next(o for o in coll.objects if o.get('frelled_legend_part') == 'bar')
        image = bar.data.materials[0].node_tree.nodes['Ramp'].image
        image.pixels.foreach_set(np.asarray(rgba, dtype=np.float32).ravel())
        image.update(); image.pack()
        coll['frelled_legend_appearance'] = signature
        coll['frelled_legend_endpoints'] = endpoints
        coll['frelled_legend_units'] = stats['units'] if not spectral else ''
        coll['frelled_legend_title'] = title
        _signatures.pop(coll.as_pointer(), None)
        return
    stats = json.loads(map_object['frelled_map_stats'])
    appearance = json.loads(map_object['frelled_map_appearance'])
    signature = json.dumps([appearance[k] for k in
                            ('actual_endpoints', 'stretch', 'palette', 'brightness', 'contrast')]+[appearance.get('reverse',False)])
    if coll.get('frelled_legend_appearance') == signature:
        return
    (lower, upper), actual = maps.endpoints(stats, appearance)
    values = np.linspace(lower, upper, 256)
    if appearance['stretch'] == 'LOG':
        boost = max(0., -min(lower, upper))+1e-6
        transfer = (np.log(values+boost)-np.log(lower+boost))/(
            np.log(upper+boost)-np.log(lower+boost))
    else:
        transfer = (values-lower)/(upper-lower)
    transfer = np.clip(transfer, 0, 1)
    adjusted = np.clip((transfer-.5)*appearance['contrast']+.5, 0, 1)
    adjusted = np.clip(adjusted*appearance['brightness'], 0, 1)
    rgba = palettes.table(appearance['palette'], appearance.get('reverse',False))[np.rint(adjusted*255).astype(int)]
    bar = next(o for o in coll.objects if o.get('frelled_legend_part') == 'bar')
    image = bar.data.materials[0].node_tree.nodes['Ramp'].image
    image.pixels.foreach_set(np.asarray(rgba, dtype=np.float32).ravel())
    image.update(); image.pack()
    coll['frelled_legend_appearance'] = signature
    coll['frelled_legend_endpoints'] = actual
    coll['frelled_legend_units'] = stats['units']
    _signatures.pop(coll.as_pointer(), None)


def nice_ticks(start, stop):
    """Choose three to five 1/2/5 × 10^n major ticks within the displayed range."""
    low, high = sorted((float(start), float(stop)))
    span = high-low
    if not math.isfinite(span) or span <= 0:
        return [low], [], None
    decade = math.floor(math.log10(span))
    choices = []
    for power in range(decade-3, decade+2):
        try:
            scale = 10.**power
        except OverflowError:
            continue
        for multiplier in (1, 2, 5):
            step = multiplier*scale
            if not math.isfinite(step) or step <= 0:
                continue
            tolerance = span*1e-10
            first = math.ceil((low-tolerance)/step)
            last = math.floor((high+tolerance)/step)
            count = last-first+1
            if 3 <= count <= 5:
                values = [step*i for i in range(first, last+1)]
                coverage = (values[-1]-values[0])/span
                choices.append((count, coverage, step, values))
    if not choices:
        return np.linspace(low, high, 5).tolist(), [], None
    _, _, step, major = max(choices, key=lambda choice: (choice[0], choice[1]))
    minor_step = step/5
    if minor_step <= 0:
        return major, [], step
    first = math.ceil((low-span*1e-10)/minor_step)
    last = math.floor((high+span*1e-10)/minor_step)
    minor = [minor_step*i for i in range(first, last+1)
             if not any(math.isclose(minor_step*i, value, rel_tol=0,
                                     abs_tol=step*1e-8) for value in major)]
    return major, minor, step


def tick_label(value, step):
    if step is not None and abs(value) < step*1e-8:
        value = 0.
    if step is None or not value:
        return f'{value:.6g}'
    digits = max(6, math.floor(math.log10(abs(value)))-math.floor(math.log10(step))+1)
    return f'{value:.{min(17, digits)}g}'


def draw(scene, coll, force=False):
    source_object = source(scene, coll)
    hidden = not visible(scene, coll)
    if source_object is None:
        return
    stats = json.loads(source_object['frelled_contour_stats'] if source_object.get('frelled_flux_contour_map')
                       else source_object['frelled_map_stats'])
    if spectral_appearance(source_object):
        channels, dec, ra = stats['shape']
        low, high = [0, 0, 0], [ra, dec, channels]
    else:
        low, high = stats['low'], stats['high']
    endpoints = coll['frelled_legend_endpoints']
    signature = (scene.frelled.spectral_stretch, legend_typography.signature(scene, coll),
                 hidden, tuple(endpoints))
    if not force and _signatures.get(coll.as_pointer()) == signature:
        return
    base = max(high[0]-low[0], high[1]-low[1])*.024
    size = legend_typography.size(scene, coll)
    width = base*.65; x = high[0]+base*1.5
    y = low[2]*scene.frelled.spectral_stretch
    height = high[1]-low[1]
    major, minor, step = nice_ticks(*endpoints)
    span = endpoints[1]-endpoints[0]
    position = lambda value: (value-endpoints[0])/span if span else .5
    labels = [tick_label(value, step) for value in major]
    rotation = Matrix(((1,0,0),(0,0,-1),(0,1,0))).to_quaternion()
    for ob in coll.objects:
        part = ob.get('frelled_legend_part')
        if part == 'bar':
            ob.location = (x,y,low[1]); ob.scale = (width,1,height)
        elif part == 'ticks':
            ob.data.bevel_depth = base*.05
            axes.write_lines(ob.data, [(Vector((x+width,y,low[1]+height*position(value))),
                                        Vector((x+width+base*length,y,low[1]+height*position(value))))
                                       for values, length in ((major, .5), (minor, .25))
                                       for value in values])
        else:
            i = ob['frelled_legend_label']; title = i == 5
            ob['frelled_legend_is_title'] = title
            ob.data.body = (coll.get('frelled_legend_title') or
                            maps_title(source_object['frelled_mapping_product'],
                                       coll['frelled_legend_units']) if title else
                            labels[i] if i < len(labels) else '')
            ob.data.size = base*size*(.9 if title else 1)
            ob.data.align_x = 'CENTER' if title else 'LEFT'; ob.data.align_y = 'CENTER'
            gap = base*(.8+.35*size)
            if title: gap += base*size*(max(map(len, labels), default=8)*.63+1)
            ob.location = (x+width+gap,y,(low[1]+high[1])/2 if title else
                           low[1]+height*position(major[i]) if i < len(major) else low[1])
            ob.rotation_mode = 'QUATERNION'
            ob.rotation_quaternion = rotation @ Quaternion((0,0,1),-np.pi/2) if title else rotation
        hide_part = hidden or (part not in ('bar', 'ticks') and not title and i >= len(major))
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide_part):
                ob.hide_set(component_visibility.local_hidden(ob, hide_part), view_layer=layer)
        component_visibility.render_visibility(scene, ob, hide_part)
    legend_typography.place_titles(scene, coll, base)
    _signatures[coll.as_pointer()] = signature


def maps_title(key, units):
    from . import maps, flux_contours
    return {**maps.LABELS, **flux_contours.LABELS}[key]+(' ('+units+')' if units else '')


def update(scene):
    from . import maps, flux_contours
    choice = spectral_source(scene)
    wanted = maps.objects(scene)+[ob for ob in flux_contours.objects(scene)
                                  if not spectral_appearance(ob)]
    if choice is not None:
        wanted.append(choice)
    tokens = {ob['frelled_map_token'] for ob in wanted}
    for coll in list(collections(scene)):
        if coll.get('frelled_map_token') not in tokens:
            dispose(coll)
    for map_object in wanted:
        if not any(c.get('frelled_map_token') == map_object['frelled_map_token']
                   for c in collections(scene)):
            build(scene, map_object)
    for coll in list(collections(scene)):
        ob = source(scene, coll)
        if ob is None: dispose(coll)
        else:
            apply(coll, ob)
            draw(scene, coll)
    token = choice['frelled_map_token'] if choice is not None else None
    pointer = scene.as_pointer()
    if _spectral_choices.get(pointer) != token:
        _spectral_choices[pointer] = token
        from . import renzogram_legend
        renzogram_legend.refresh_axes(scene)
