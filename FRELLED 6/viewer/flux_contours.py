"""Region-owned integrated and peak flux contour maps."""
from . import component_visibility
import json
import uuid

import bpy
from . import region_history
import numpy as np

from . import (coordinates, flux_contour_science as science, map_layers,
               palettes, region_axes, regions, renzogram_science)

KEYS = tuple(science.PRODUCTS)
LABELS = {'FLUX_CONTOURS': 'Integrated flux contours',
          'PEAK_CONTOURS': 'Peak flux contours'}


def objects(scene, key=None):
    found = [ob for ob in scene.objects if ob.get('frelled_flux_contour_map')]
    return found if key is None else [ob for ob in found if ob.get('frelled_mapping_product') == key]


def remove(ob):
    from . import map_legend
    map_legend.remove_map(ob['frelled_map_token'])
    curve = ob.data
    materials = list(curve.materials)
    bpy.data.objects.remove(ob, do_unlink=True)
    if not curve.users:
        bpy.data.curves.remove(curve)
    for mat in materials:
        if mat and not mat.users:
            bpy.data.materials.remove(mat)


def remove_owner(owner):
    targets = [ob for ob in bpy.data.objects if ob.get('frelled_flux_contour_map') and
               ob.get('frelled_mapping_region') == owner]
    for ob in targets:
        remove(ob)


def level_fraction(values, limits, spacing, scaling='ACTUAL', stats=None):
    """Map physical contour levels to their colour-scheme positions."""
    low, high = (float(value) for value in limits)
    values = np.asarray(values, dtype=float)
    if spacing == 'MULTIPLY' and scaling == 'NORMALISED':
        span = stats['maximum']-stats['minimum']
        values = (values-stats['minimum'])/span
        low = (low-stats['minimum'])/span
        high = (high-stats['minimum'])/span
    if high == low:
        return np.full_like(values, .5)
    if spacing == 'MULTIPLY' and low > 0:
        fraction = (np.log(values)-np.log(low))/(np.log(high)-np.log(low))
    else:
        fraction = (values-low)/(high-low)
    return np.clip(fraction, 0., 1.)


def colour(ob, index, props):
    if props.palette == 'SINGLE':
        return (*props.colour, 1.)
    if props.colour_by == 'SPECTRAL':
        limits = ob['frelled_contour_ranges'][props.colour_range]
        fraction = renzogram_science.fraction(ob['frelled_contour_channel'], limits)
    else:
        levels = ob['frelled_contour_levels']
        stats = json.loads(ob['frelled_contour_stats'])
        fraction = float(level_fraction(levels[index], (levels[0], levels[-1]),
                                        ob.get('frelled_contour_spacing', props.spacing),
                                        ob.get('frelled_contour_scaling', props.scaling), stats))
    return tuple(palettes.table(props.palette, props.reverse)[round(fraction*255)])


def apply(ob, props):
    ob.data.bevel_depth = props.thickness
    for index, mat in enumerate(ob.data.materials):
        rgba = colour(ob, index, props)
        mat.diffuse_color = rgba
        mat.node_tree.nodes['Colour'].inputs['Color'].default_value = rgba
    ob['frelled_contour_appearance'] = json.dumps(dict(
        palette=props.palette, reverse=props.reverse, colour=list(props.colour), colour_by=props.colour_by,
        colour_range=props.colour_range,
        spacing=ob.get('frelled_contour_spacing', props.spacing),
        scaling=ob.get('frelled_contour_scaling', props.scaling)))
    from . import map_legend
    for coll in map_legend.collections(bpy.context.scene):
        if coll.get('frelled_map_token') == ob['frelled_map_token']:
            map_legend.apply(coll, ob)
            map_legend.draw(bpy.context.scene, coll)


def appearance(props, context):
    if not context.scene:
        return
    key = next((k for k in KEYS if props == getattr(context.scene.frelled_mapping, k.lower())), None)
    if key is None:
        return
    owners = set(regions.selected(context))
    for ob in objects(context.scene, key):
        if ob.get('frelled_mapping_region') in owners:
            apply(ob, props)
    from . import map_legend
    map_legend.update(context.scene)


def visible(scene, ob):
    owner = ob.get('frelled_mapping_region')
    hide = bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or owner.name not in scene.objects
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def update(scene):
    for ob in objects(scene):
        if 'frelled_contour_spacing' not in ob or 'frelled_contour_scaling' not in ob:
            props = getattr(scene.frelled_mapping, ob['frelled_mapping_product'].lower())
            if 'frelled_contour_spacing' not in ob:
                ob['frelled_contour_spacing'] = props.spacing
            if 'frelled_contour_scaling' not in ob:
                ob['frelled_contour_scaling'] = props.scaling
            apply(ob, props)
        visible(scene, ob)
    from . import map_legend
    map_legend.update(scene)


def build(scene, owner, result, ranges, world_ranges, props):
    from .mapping import check_mesh_budget
    check_mesh_budget([result['vertices']])
    token = uuid.uuid4().hex
    curve = bpy.data.curves.new(owner.name+' '+LABELS[result['product']], 'CURVE')
    curve.dimensions = '3D'; curve.resolution_u = 1; curve.bevel_resolution = 0
    ob = bpy.data.objects.new(owner.name+' '+LABELS[result['product']], curve)
    scene.collection.objects.link(ob)
    ob['frelled_flux_contour_map'] = True
    ob['frelled_map_token'] = token
    ob['frelled_mapping_product'] = result['product']
    ob['frelled_mapping_region'] = owner
    ob['frelled_mapping_hidden'] = False
    ob['frelled_map_plane'] = True
    ob['frelled_map_depth'] = result['bounds'][1][2]
    ob['frelled_contour_channel'] = result['bounds'][1][2]
    ob['frelled_contour_ranges'] = ranges
    ob['frelled_contour_world_ranges'] = world_ranges
    ob['frelled_contour_levels'] = [level for level, _ in result['contours']]
    ob['frelled_contour_spacing'] = props.spacing
    ob['frelled_contour_scaling'] = props.scaling
    ob['frelled_contour_stats'] = json.dumps({k: v for k, v in result.items() if k != 'contours'})
    try:
        for index, (level, paths) in enumerate(result['contours']):
            mat = bpy.data.materials.new(f'{owner.name} {LABELS[result["product"]]} {level:.6g}')
            curve.materials.append(mat)
            mat.use_nodes = True; mat.surface_render_method = 'DITHERED'
            mat.use_transparent_shadow = False
            nodes = mat.node_tree.nodes; nodes.clear()
            emission = nodes.new('ShaderNodeEmission'); emission.name = 'Colour'
            output = nodes.new('ShaderNodeOutputMaterial')
            mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
            for xy, closed in paths:
                spline = curve.splines.new('POLY'); spline.points.add(len(xy)-1)
                points = np.ones((len(xy), 4), dtype=float)
                points[:, 0] = xy[:, 0]; points[:, 1] = 0.; points[:, 2] = xy[:, 1]
                spline.points.foreach_set('co', points.ravel())
                spline.use_cyclic_u = closed
                spline.material_index = index
        apply(ob, props)
        return ob
    except Exception:
        remove(ob)
        raise


@region_history.map_operation()
def generate(context, key):
    from .mapping import check_mesh_budget
    scene = context.scene; owners = regions.selected(context)
    if not owners:
        raise ValueError('Select one or more regions first.')
    if not scene.frelled_analysis.filepath.strip():
        raise ValueError('Select an Analysis FITS file first.')
    context.view_layer.update()
    path = bpy.path.abspath(scene.frelled_analysis.filepath)
    props = getattr(scene.frelled_mapping, key.lower())
    bounds = [region_axes.bounds(scene, owner) for owner in owners]
    selected = [min(box[0][2] for box in bounds), max(box[1][2] for box in bounds)]
    source = coordinates.Source(path, scene.frelled_analysis.rest_frequency,
                                scene.frelled_analysis.convention)
    staged = []; reports = []
    try:
        for owner, box in zip(owners, bounds):
            result = science.extract(path, box, key, props, check_mesh_budget,
                                     scene.frelled_analysis.rest_frequency,
                                     scene.frelled_analysis.convention)
            ranges = dict(GLOBAL=[0., float(result['shape'][0])],
                          LOCAL=[box[0][2], box[1][2]], SELECTED=selected)
            x = (result['low'][0]+result['high'][0])/2
            y = (result['low'][1]+result['high'][1])/2
            world = {name: [float(source.evaluate([[x, y, channel]])[0, 2])
                            for channel in limits] for name, limits in ranges.items()}
            staged.append(build(scene, owner, result, ranges, world, props))
            reports.append(f'{owner.name}: {len(result["contours"])} level(s), {result["vertices"]:,} vertices')
    except Exception:
        for ob in staged:
            remove(ob)
        raise
    for ob in objects(scene, key):
        if ob not in staged and ob.get('frelled_mapping_region') in owners:
            remove(ob)
    for owner in owners:
        regions.display(owner, 'WIRE')
    map_layers.initialize(scene)
    update(scene)
    from . import renzogram_legend
    renzogram_legend.refresh_axes(scene)
    scene.frelled_mapping.status = LABELS[key]+': '+'. '.join(reports)
    return len(staged)


def action(context, action, key):
    owners = set(regions.selected(context))
    if not owners:
        raise ValueError('Select one or more regions first.')
    if action == 'GENERATE':
        return generate(context, key)
    targets = [ob for ob in objects(context.scene, key)
               if ob.get('frelled_mapping_region') in owners]
    if action == 'DELETE':
        for ob in targets:
            remove(ob)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners:
                ob.select_set(False)
        for ob in targets:
            ob['frelled_mapping_hidden'] = False
            visible(context.scene, ob)
            ob.select_set(True); context.view_layer.objects.active = ob
    elif action == 'VISIBILITY':
        hide = bool(targets) and all(not ob.get('frelled_mapping_hidden', False) for ob in targets)
        for ob in targets:
            ob['frelled_mapping_hidden'] = hide
    update(context.scene)
    from . import renzogram_legend
    renzogram_legend.refresh_axes(context.scene)
    return len(targets)


def statistics(context, key):
    owners = regions.selected(context)
    lines = []
    for owner in owners:
        ob = next((item for item in objects(context.scene, key)
                   if item.get('frelled_mapping_region') == owner), None)
        if ob:
            stats = json.loads(ob['frelled_contour_stats'])
            lines.append(f'{owner.name}: {stats["minimum"]:.6g} to {stats["maximum"]:.6g} {stats["units"]}'.rstrip())
    return lines or ['Actual range: available after generation.']
