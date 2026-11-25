"""Region-owned renzograms, transactional generation and live appearance."""
import json
import bpy
from . import region_history
import numpy as np
from . import regions, region_axes, palettes, renzogram_science as science, renzogram_geometry


def objects(scene):
    return [ob for ob in scene.objects if ob.get('frelled_renzogram_combined') or 'frelled_renzogram_channel' in ob]


def remove(ob):
    data = ob.data
    materials = list(data.materials)
    groups = [m.node_group for m in ob.modifiers if m.type == 'NODES' and m.node_group]
    bpy.data.objects.remove(ob, do_unlink=True)
    if not data.users:
        (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.curves).remove(data)
    for group in groups:
        if not group.users: bpy.data.node_groups.remove(group)
    for mat in materials:
        if mat and not mat.users: bpy.data.materials.remove(mat)


def remove_owner(owner):
    from . import renzogram_legend
    renzogram_legend.remove_owner(owner)
    for ob in list(bpy.data.objects):
        if (ob.get('frelled_renzogram_combined') or 'frelled_renzogram_channel' in ob) and ob.get('frelled_mapping_region') == owner:
            remove(ob)


def visible_channel(scene):
    """Resolve original channel indices, including sparse exports and preview."""
    from . import modes
    if not scene.frelled_mapping.renzogram.lock_to_channel:
        return None
    if not scene.get('frelled_dataset'):
        return max(0, scene.frame_current-1)
    if modes.current(scene) == '2D' and scene.frelled.show_fits and scene.get('frelled_slice_error'):
        return -1
    manifest = modes.manifest(scene)
    indices = manifest['indices'].get('XY', range(manifest['shape'][0]))
    return indices[max(0, min(len(indices)-1, scene.frame_current-1))]


def update(scene):
    from .surveys import visible
    channel = visible_channel(scene)
    for ob in objects(scene):
        ensure_opaque(ob)
        if ob.get('frelled_renzogram_combined'):
            renzogram_geometry.update(ob, scene.frelled.spectral_stretch, channel)
            visible(scene, ob)
            continue
        # Compare at Blender's storage precision, avoiding perpetual depsgraph
        # updates when a non-binary stretch rounds differently in float64.
        depth = float(np.float32(ob['frelled_renzogram_channel']*scene.frelled.spectral_stretch))
        if ob.location.y != depth: ob.location.y = depth
        visible(scene, ob, extra_hidden=channel is not None and ob['frelled_renzogram_channel'] != channel)
    from . import renzogram_legend
    renzogram_legend.update(scene)


def apply(ob, p):
    if ob.get('frelled_renzogram_combined'):
        renzogram_geometry.apply(ob, p)
        return
    ob.data.bevel_depth = p.thickness
    limits = ob['frelled_renzogram_ranges'][p.colour_range]
    f = science.fraction(ob['frelled_renzogram_channel'], limits)
    colour = (*p.colour, 1.) if p.palette == 'SINGLE' else palettes.table(p.palette)[round(f*255)].tolist()
    mat = ob.data.materials[0]
    ensure_opaque(ob)
    mat.diffuse_color = colour
    mat.node_tree.nodes['Colour'].inputs['Color'].default_value = colour


def ensure_opaque(ob):
    """Upgrade saved blended contour materials once, without rebuilding maps."""
    mat = ob.data.materials[0]
    nodes = mat.node_tree.nodes
    if 'Opacity' not in nodes:return
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    mat.node_tree.links.new(nodes['Colour'].outputs[0],output.inputs['Surface'])
    nodes.remove(nodes['Opacity'])
    for node in list(nodes):
        if node.type == 'BSDF_TRANSPARENT':nodes.remove(node)
    mat.surface_render_method = 'DITHERED'


def appearance(props, context):
    if not context.scene or props != context.scene.frelled_mapping.renzogram: return
    owners = set(regions.selected(context))
    for ob in objects(context.scene):
        if ob.get('frelled_mapping_region') in owners: apply(ob, props)
    from . import renzogram_legend
    for coll in renzogram_legend.collections(context.scene):
        if coll.get('frelled_mapping_region') in owners: renzogram_legend.apply(coll,props)


def set_scaling(props, value):
    """Preserve the entered physical level using the active selected region."""
    if props.scaling == value: return
    context = bpy.context
    owners = regions.selected(context)
    owner = context.view_layer.objects.active
    if owner not in owners: owner = owners[0] if len(owners) == 1 else None
    ob = next((ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') == owner), None)
    if ob:
        stats = json.loads(ob['frelled_renzogram_stats'])
        lo, hi = stats['minimum'], stats['maximum']
        props.level = lo+props.level*(hi-lo) if value == 'ACTUAL' else (props.level-lo)/(hi-lo)
    props.scaling = value


def build(scene, owner, ranges, result, staged):
    ob = renzogram_geometry.build(scene, owner, result['channels'], staged)
    ob['frelled_mapping_product'] = 'RENZOGRAM'
    ob['frelled_mapping_region'] = owner
    ob['frelled_renzogram_ranges'] = ranges
    ob['frelled_renzogram_stats'] = json.dumps({k:result[k] for k in ('minimum','maximum','level','units')})
    apply(ob, scene.frelled_mapping.renzogram)
    renzogram_geometry.update(ob, scene.frelled.spectral_stretch, visible_channel(scene))
    return ob


@region_history.map_operation('RENZOGRAM')
def generate(context):
    from .mapping import check_mesh_budget
    from . import renzogram_legend
    scene = context.scene; owners = regions.selected(context)
    if not owners: raise ValueError('Select one or more regions first.')
    if not scene.frelled_analysis.filepath.strip(): raise ValueError('Select an Analysis FITS file first.')
    context.view_layer.update()
    bounds = [region_axes.bounds(scene, owner) for owner in owners]
    selected = [min(b[0][2] for b in bounds), max(b[1][2] for b in bounds)]
    p = scene.frelled_mapping.renzogram
    staged = []; legends = []; reports = []
    try:
        for owner, box in zip(owners, bounds):
            result = science.extract(bpy.path.abspath(scene.frelled_analysis.filepath), box, p.scaling, p.level,
                                     check_mesh_budget)
            ranges = dict(GLOBAL=[0., float(result['shape'][0])], LOCAL=[box[0][2],box[1][2]], SELECTED=selected)
            build(scene, owner, ranges, result, staged)
            legends.append(renzogram_legend.build(scene,owner,bpy.path.abspath(scene.frelled_analysis.filepath),box,ranges,p))
            reports.append(f'{owner.name}: level {result["level"]:.6g} {result["units"]}')
    except Exception:
        for ob in staged: remove(ob)
        for coll in legends: renzogram_legend.dispose(coll)
        raise
    for ob in objects(scene):
        if ob not in staged and ob.get('frelled_mapping_region') in owners: remove(ob)
    for coll in renzogram_legend.collections(scene):
        if coll not in legends and coll.get('frelled_mapping_region') in owners: renzogram_legend.dispose(coll)
    for owner in owners: regions.display(owner, 'WIRE')
    scene.frelled_mapping.status = 'Renzogram: '+'. '.join(reports)
    update(scene)
    renzogram_legend.refresh_axes(scene)
    return len(owners)


def action(context, action):
    from . import renzogram_legend
    owners = set(regions.selected(context))
    if not owners: raise ValueError('Select one or more regions first.')
    if action == 'GENERATE': return generate(context)
    targets = [ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') in owners]
    legends = [c for c in renzogram_legend.collections(context.scene) if c.get('frelled_mapping_region') in owners]
    if action == 'DELETE':
        for ob in targets: remove(ob)
        for coll in legends: renzogram_legend.dispose(coll)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners: ob.select_set(False)
        for ob in targets:
            ob['frelled_mapping_hidden'] = False
        for coll in legends:coll['frelled_mapping_hidden']=False
        update(context.scene)
        for ob in targets:
            ob.select_set(True); context.view_layer.objects.active = ob
        for coll in legends:
            for ob in coll.objects:ob.select_set(True)
    elif action == 'VISIBILITY':
        hide = bool(targets) and all(not ob.get('frelled_mapping_hidden', False) for ob in targets)
        for ob in targets: ob['frelled_mapping_hidden'] = hide
        for coll in legends:coll['frelled_mapping_hidden']=hide
        update(context.scene)
    renzogram_legend.refresh_axes(context.scene)
    return len(targets)


def statistics(context):
    owners = regions.selected(context)
    lines = []
    for owner in owners:
        ob = next((ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') == owner), None)
        if ob:
            stats = json.loads(ob['frelled_renzogram_stats'])
            lines.append(f'{owner.name}: generated level {stats["level"]:.6g} {stats["units"]} (range {stats["minimum"]:.6g} to {stats["maximum"]:.6g})')
    return lines or ['Actual range: available after generation.']
