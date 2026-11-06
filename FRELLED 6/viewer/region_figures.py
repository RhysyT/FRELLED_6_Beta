"""Region/figure management shared by viewport and render visibility."""
from . import component_visibility
import bpy
from bpy.props import EnumProperty
from . import regions

DESCRIPTIONS = {
    'FOCUS': 'Hide all unselected regions and their components',
    'HIDE': 'Hide the currently selected region and all its components',
    'REVEAL': 'Reveal all regions and their components',
}
OWNER_KEYS = ('frelled_mapping_region', 'frelled_annotation_region', 'frelled_query_region')


def component_owner(item):
    return next((item.get(key) for key in OWNER_KEYS if item.get(key) is not None), None)


def components(scene, owners):
    collections = [coll for coll in scene.collection.children_recursive if component_owner(coll) in owners]
    objects = {ob for ob in scene.objects if component_owner(ob) in owners}
    for coll in collections:
        objects.update(coll.all_objects)
    return objects, collections


def show(scene, ob, hide):
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def refresh(scene):
    from . import (region_annotations, maps, flux_contours, flux_sum,
                   renzograms, isosurfaces, segmentation, surveys, query_markers, vector_runtime)
    regions.update_visibility(scene)
    region_annotations.sync_orphans(scene)
    for module in (maps, flux_contours, flux_sum, renzograms, isosurfaces, segmentation, vector_runtime):
        module.update(scene)
    for ob in surveys.objects(scene):
        surveys.visible(scene, ob)
    query_markers.update_all(scene)
    # A reveal can touch already-suppressed legend objects without changing the
    # cached legend signature. Reapply their normal precedence/unused-label rules.
    from . import map_legend, renzogram_legend, isosurface_legend
    for module in (isosurface_legend, renzogram_legend, map_legend):
        for coll in module.collections(scene):
            module.draw(scene, coll, force=True)
    renzogram_legend.refresh_axes(scene)


def action(context, command):
    scene = context.scene
    all_regions = set(regions.regions(scene))
    selected = set(regions.selected(context))
    if command == 'REVEAL':
        targets = all_regions
    elif not selected:
        # The legacy buttons are harmless when no region is selected.
        return 0
    elif command == 'FOCUS':
        targets = all_regions - selected
    elif command == 'HIDE':
        targets = selected
    else:
        raise ValueError('Unknown region visibility action.')
    hide = command != 'REVEAL'
    objects, collections = components(scene, targets)
    # Capture pre-Stage-13 annotation visibility before applying the owner gate.
    for ob in objects:
        if ob.get('frelled_annotation') and 'frelled_annotation_hidden' not in ob:
            ob['frelled_annotation_hidden'] = bool(ob.get(component_visibility.PREFIX + 'render_base', ob.hide_render) or ob.hide_get())
    for owner in targets:
        owner['frelled_figure_hidden'] = hide
        if not hide and 'frelled_region_reveal' in owner:
            del owner['frelled_region_reveal']
    if not hide:
        for item in (*objects, *collections):
            for key in ('frelled_mapping_hidden', 'frelled_annotation_hidden',
                        'frelled_query_hidden', 'frelled_query_labels_hidden'):
                if key in item:
                    item[key] = False
        scene.frelled_annotations.hidden = False
    for ob in objects:
        show(scene, ob, hide)
    # Native visibility is reconciled with existing slice, opacity and legend
    # rules. Owner gates prevent later runtime/appearance updates revealing maps.
    refresh(scene)
    return len(targets)


class FRELLED_OT_region_figures(regions.RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.region_figures'
    bl_label = 'Region/figure management'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(key, key, '') for key in DESCRIPTIONS])

    @classmethod
    def description(cls, context, properties):
        return DESCRIPTIONS[properties.action]

    def execute(self, context):
        action(context, self.action)
        return {'FINISHED'}


class FRELLED_PT_region_figures(bpy.types.Panel):
    bl_label = 'Region/figure management'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 2

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from . import panel_help
        from .mapping import fixed_cells
        panel_help.heading(self.layout, 'Control which regions and their components are visible', 'figures_regions')
        focus, hide, reveal = fixed_cells(self.layout, 3)
        focus.operator('frelled.region_figures', text='Focus on selected').action = 'FOCUS'
        hide.operator('frelled.region_figures', text='Hide this one').action = 'HIDE'
        reveal.operator('frelled.region_figures', text='Reveal everything').action = 'REVEAL'


CLASSES = (FRELLED_OT_region_figures, FRELLED_PT_region_figures)
