"""Component ownership and master visibility/selection gates."""
import bpy
from bpy.app.handlers import persistent

GROUPS = (('fits', 'FITS images'), ('axes', 'Main axes'), ('regions', 'Regions'),
          ('maps', 'Generated maps'), ('annotations', 'Region annotations'),
          ('cameras', 'Cameras'), ('catalogues', 'Catalogue markers'), ('particles', 'Particles'))
PREFIX = 'frelled_controls_'
PARENT_SLICE_HIDDEN = 'frelled_region_slice_hidden'
_syncing = False


def category(ob):
    # Ownership tags survive renaming. Region axes and colour bars belong to maps.
    if ob.type == 'CAMERA':
        return 'cameras'
    if ob.get('frelled_region'):
        return 'regions'
    if ob.get('frelled_annotation'):
        return 'annotations'
    if ob.get('frelled_nbody_runtime'):
        return 'particles'
    if ob.get('frelled_mapping_product') or ob.get('frelled_survey') or ob.get('frelled_vector_map'):
        return 'maps'
    for coll in ob.users_collection:
        if coll.get('frelled_query_objects'):
            return 'catalogues'
        if coll.get('frelled_mapping_region') is not None or coll.get('frelled_region_axes'):
            return 'maps'
        if coll.get('frelled_mode') and coll.get('frelled_owner'):
            return 'fits'
        if coll.get('frelled_axes_owner'):
            return 'axes'
    return None


def group_visible(scene, group):
    if group == 'fits':
        return scene.frelled.show_fits
    if group == 'axes':
        return not scene.frelled_analysis.hide
    return bool(scene.get(PREFIX + 'visible_' + str(group), True))


def gated(scene, ob):
    group = category(ob)
    owner = ob.get('frelled_mapping_region') if group == 'maps' else None
    if group == 'maps' and owner is None:
        owner = next((c.get('frelled_mapping_region') for c in ob.users_collection
                      if c.get('frelled_mapping_region') is not None), None)
    return bool(ob.get(PREFIX + 'hidden', False) or not group_visible(scene, group)
                or slice_hidden(owner))


def slice_hidden(owner):
    return bool(owner is not None and owner.get(PARENT_SLICE_HIDDEN, False))


def local_hidden(ob, hidden):
    return bool(ob.get(PREFIX + 'hidden', hidden))


def render_visibility(scene, ob, hidden):
    """Record the local render choice while a master gate temporarily hides it."""
    hidden = local_hidden(ob, hidden)
    key = PREFIX + 'render_base'
    if gated(scene, ob):
        if ob.get(key) != bool(hidden):
            ob[key] = bool(hidden)
        hidden = True
    elif key in ob:
        del ob[key]
    if ob.hide_render != bool(hidden):
        ob.hide_render = bool(hidden)


def selection_lock(scene, ob, default):
    group = scene.get(PREFIX + 'select_' + str(category(ob)))
    individual = ob.get(PREFIX + 'selectable')
    if group is False or group == 0 or individual is False or individual == 0:
        return True
    if individual is not None or group is not None:
        return False
    return default


def sync(scene):
    global _syncing
    if _syncing or not scene or not scene.get('frelled_viewer'):
        return
    _syncing = True
    try:
        for ob in scene.objects:
            hidden = gated(scene, ob)
            key = PREFIX + 'viewport_base'
            if hidden:
                if key not in ob:
                    ob[key] = ob.hide_viewport
                if not ob.hide_viewport:
                    ob.hide_viewport = True
                render_visibility(scene, ob, ob.get(PREFIX + 'render_base', ob.hide_render))
            else:
                if key in ob:
                    ob.hide_viewport = bool(ob[key])
                    del ob[key]
                key = PREFIX + 'render_base'
                if key in ob:
                    ob.hide_render = bool(ob[key])
                    del ob[key]
            locked = selection_lock(scene, ob, ob.hide_select)
            if locked:
                for layer in scene.view_layers:
                    if ob.name in layer.objects and ob.select_get(view_layer=layer):
                        ob.select_set(False, view_layer=layer)
            if ob.hide_select != locked:
                ob.hide_select = locked
    finally:
        _syncing = False


@persistent
def changed(scene, *_):
    sync(scene.original)


@persistent
def loaded(_):
    for scene in bpy.data.scenes:
        sync(scene)
