"""Region-owned axes snapshots, using the cube axes science and renderer."""
import json
import bpy
from . import region_history
import numpy as np
from . import axes, coordinates, regions


def collections(scene):
    return [c for c in scene.collection.children if c.get('frelled_region_axes')]


def orphaned(scene, coll):
    owner = coll.get('frelled_mapping_region')
    return owner is None or owner.name not in scene.objects


def sync_orphans(scene):
    # Native deletion can bypass Region setup. Retain data for undo, but hide
    # orphan maps and restore their previous visibility if the owner returns.
    for coll in collections(scene):
        missing = orphaned(scene, coll)
        if missing != bool(coll.get('frelled_axes_orphaned', False)):
            coll['frelled_axes_orphaned'] = missing
            draw(scene, coll)


def bounds(scene, ob):
    stretch = regions.positive_stretch(scene)
    if any(m.show_viewport or m.show_render for m in ob.modifiers):
        raise ValueError(ob.name+': apply modifiers before generating axes.')
    matrix = np.array(ob.matrix_world)
    points = regions.vertices(ob.data) @ matrix[:3,:3].T + matrix[:3,3]
    points = points[:, [0,2,1]]
    points[:,2] /= stretch
    return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def draw(scene, coll, science=None):
    science = science or json.loads(coll['frelled_region_axes_model'])
    coll['frelled_axes_orphaned'] = orphaned(scene, coll)
    p = scene.frelled_mapping.axes
    appearance = coll.get('frelled_axes_appearance', [p.label_size, p.line_width, *p.colour])
    figure = scene.frelled_image
    projection, negative = json.loads(coll.get('frelled_region_axes_layout', '["XY", true]'))
    axes.draw_collection(scene, coll, science, scene.frelled.spectral_stretch,
                         appearance[0], bool(coll.get('frelled_mapping_hidden', False)) or orphaned(scene, coll)
                         or regions.figure_hidden(coll.get('frelled_mapping_region')),
                         projection=projection, view_projection=projection, view_negative=negative,
                         line_width=appearance[1]/.1, title_size=figure.title_size,
                         title_gap=figure.title_gap, bottom_left=figure.bottom_left)
    for mat in {mat for ob in coll.objects for mat in ob.data.materials if mat}:
        colour = (*appearance[2:], 1.)
        mat.diffuse_color = colour
        next(n for n in mat.node_tree.nodes if n.type == 'EMISSION').inputs['Color'].default_value = colour
    from . import figures
    figures.region_selection(scene, coll)


def appearance(context):
    scene = context.scene
    owners = set(regions.selected(context))
    p = scene.frelled_mapping.axes
    for coll in collections(scene):
        if coll.get('frelled_mapping_region') in owners:
            coll['frelled_axes_appearance'] = [p.label_size, p.line_width, *p.colour]
            draw(scene, coll)
    from . import legend_typography
    legend_typography.appearance(context)


def update(scene):
    for coll in collections(scene):
        draw(scene, coll)


def redraw(context):
    """Reorient selected snapshots only. Unselected maps keep their last layout."""
    scene = context.scene
    owners = set(regions.selected(context))
    projection, negative = axes._views.get(scene.as_pointer(), ('XY', True))
    for coll in collections(scene):
        if coll.get('frelled_mapping_region') not in owners:
            continue
        science = json.loads(coll['frelled_region_axes_model'])
        if projection not in science['projections']:
            # Upgrade older XY-only snapshots using their original bounds and
            # coordinate settings, rather than the region's current geometry.
            points = np.array([edge[key] for edge in science['projections']['XY']['edges']
                               for key in ('start', 'end')])
            science = coordinates.build_model(science['source'], science['rest'],
                science['convention'], science['sky'], bounds=(points.min(axis=0), points.max(axis=0)),
                physical=science.get('physical'), angular='angular' in science)
            coll['frelled_region_axes_model'] = json.dumps(science, allow_nan=False)
        coll['frelled_region_axes_layout'] = json.dumps([projection, bool(negative)])
        draw(scene, coll, science)


@region_history.map_operation('AXES')
def generate(context):
    scene = context.scene
    owners = regions.selected(context)
    if not owners: raise ValueError('Select one or more regions first.')
    p = scene.frelled_analysis
    if not p.filepath.strip(): raise ValueError('Select an Analysis FITS file first.')
    context.view_layer.update()
    staged = []
    from . import physical_axes
    settings = scene.frelled_mapping.axes
    physical = physical_axes.settings(settings) if settings.coordinate_mode == 'PHYSICAL' else None
    angular = settings.coordinate_mode == 'WCS' and settings.angular_offset
    try:
        for owner in owners:
            science = coordinates.build_model(bpy.path.abspath(p.filepath), p.rest_frequency,
                p.convention, p.sky, bounds=bounds(scene, owner), physical=physical, angular=angular)
            coll = axes.create(scene, science, fixed_xy=True)
            staged.append(coll)
            coll.name = owner.name+' Axes'
            coll['frelled_region_axes'] = True
            coll['frelled_mapping_region'] = owner
            settings = scene.frelled_mapping.axes
            coll['frelled_axes_appearance'] = [settings.label_size, settings.line_width, *settings.colour]
            coll['frelled_region_axes_model'] = json.dumps(science, allow_nan=False)
            for ob in coll.objects:
                ob.name = owner.name+' '+ob.name
                ob['frelled_mapping_region'] = owner
                ob['frelled_mapping_product'] = 'AXES'
            draw(scene, coll, science)
    except Exception:
        for coll in staged: axes.dispose(coll)
        raise
    for coll in collections(scene):
        if coll not in staged and coll.get('frelled_mapping_region') in owners:
            axes.dispose(coll)
    from . import legend_typography
    legend_typography.appearance(context)
    return len(owners)


def action(context, action):
    owners = set(regions.selected(context))
    if not owners: raise ValueError('Select one or more regions first.')
    targets = [c for c in collections(context.scene) if c.get('frelled_mapping_region') in owners]
    if action == 'GENERATE': return generate(context)
    if action == 'DELETE':
        for coll in targets: axes.dispose(coll)
    elif action == 'SELECT':
        # Keep owners selected so that Delete and Visibility remain available.
        for ob in context.selected_objects:
            if ob not in owners: ob.select_set(False)
        for coll in targets:
            coll['frelled_mapping_hidden'] = False
            draw(context.scene, coll)
            for ob in coll.objects:
                if not ob.hide_get():
                    # Modern Blender also blocks select_set on mouse-locked
                    # objects. Retain this explicit selection until deselection.
                    ob.hide_select = False
                    ob.select_set(True)
                    if not context.scene.frelled_figures.selectable:
                        ob['frelled_mapping_selected'] = True
                    context.view_layer.objects.active = ob
    elif action == 'VISIBILITY':
        hide = bool(targets) and all(not c.get('frelled_mapping_hidden', False) for c in targets)
        for coll in targets:
            coll['frelled_mapping_hidden'] = hide
            draw(context.scene, coll)
    return len(targets)


def remove_owner(owner):
    for coll in list(bpy.data.collections):
        if coll.get('frelled_region_axes') and coll.get('frelled_mapping_region') == owner:
            axes.dispose(coll)
