"""Region-owned vector snapshots, selectable map objects and GPU lifecycle."""
from . import component_visibility
import bpy
import numpy as np
from bpy.app.handlers import persistent

from . import regions, vector_io, vector_render

entries = {}
handle = None
busy = False
FIELDS = ('filepath', 'line_colour', 'arrow_colour', 'length', 'thickness', 'arrow_size')


def objects(scene):
    return [ob for ob in scene.objects if ob.get('frelled_vector_map')]


def clear():
    for entry in entries.values():
        entry['renderer'].close()
    entries.clear()


def remove(ob):
    entry = entries.pop(ob.as_pointer(), None)
    if entry:
        entry['renderer'].close()
    mesh = ob.data
    groups = {m.node_group for m in ob.modifiers if m.type == 'NODES' and m.node_group
              and m.node_group.get('frelled_vector_snapshot_display')}
    bpy.data.objects.remove(ob, do_unlink=True)
    if not mesh.users:
        bpy.data.meshes.remove(mesh)
    for group in groups:
        if not group.users:
            bpy.data.node_groups.remove(group)


def hide_native_snapshot(ob):
    """Keep original snapshot attributes while evaluating to no native geometry."""
    if any(m.type == 'NODES' and m.node_group and m.node_group.get('frelled_vector_snapshot_display')
           for m in ob.modifiers):
        return
    group = next((g for g in bpy.data.node_groups if g.get('frelled_vector_snapshot_display')), None)
    if group is None:
        group = bpy.data.node_groups.new('FRELLED vector snapshot display', 'GeometryNodeTree')
        group['frelled_vector_snapshot_display'] = True
        group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        group.nodes.new('NodeGroupOutput')  # An unconnected geometry output is empty.
    modifier = ob.modifiers.new('Hide native vector anchors', 'NODES')
    modifier.node_group = group


def remove_owner(owner):
    for ob in list(bpy.data.objects):
        if ob.get('frelled_vector_map') and ob.get('frelled_mapping_region') == owner:
            remove(ob)


def attribute(mesh, name):
    values = np.empty((len(mesh.vertices), 3), 'f4')
    mesh.attributes[name].data.foreach_get('vector', values.ravel())
    return values


def visible(scene, ob):
    owner = ob.get('frelled_mapping_region')
    hide = (owner is None or owner.name not in scene.objects or regions.figure_hidden(owner)
            or bool(ob.get('frelled_mapping_hidden')))
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def update(scene):
    stretch = scene.frelled.spectral_stretch
    for ob in objects(scene):
        hide_native_snapshot(ob)
        if ob.get('frelled_vector_stretch') != stretch:
            points = attribute(ob.data, 'vector_start')
            points[:, 1] *= stretch
            ob.data.vertices.foreach_set('co', points.ravel())
            ob.data.update()
            ob['frelled_vector_stretch'] = stretch
            entry = entries.pop(ob.as_pointer(), None)
            if entry:
                entry['renderer'].close()
        visible(scene, ob)
    redraw()


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def build(scene, owner, data, source):
    mesh = bpy.data.meshes.new(owner.name+' vector snapshot')
    ob = bpy.data.objects.new(owner.name+' Vectors', mesh)
    try:
        scene.collection.objects.link(ob)
        ob['frelled_vector_map'] = True
        ob['frelled_mapping_region'] = owner
        ob['frelled_mapping_product'] = 'VECTORS'
        ob['frelled_mapping_hidden'] = False
        ob['frelled_vector_source'] = source
        mesh.vertices.add(len(data))
        for name, values in (('vector_start', data[:, [0, 2, 1]]),
                             ('vector_direction', data[:, [3, 5, 4]])):
            attr = mesh.attributes.new(name, 'FLOAT_VECTOR', 'POINT')
            attr.data.foreach_set('vector', np.asarray(values, 'f4').ravel())
        # Original loose vertices retain snapshot data. An empty evaluated output
        # prevents Blender drawing anchor points alongside the GPU arrows.
        update(scene)
        return ob
    except Exception:
        remove(ob)
        raise


def generate(context, confirmed=False, approved_paths=None):
    from . import fits_export, fits_operations, region_history
    scene = context.scene
    owners = regions.selected(context)
    if not owners:
        raise ValueError('Select one or more regions first.')
    # Reuse the Analysis mask contract: analytic primitives, closed edited meshes.
    records = fits_export.records(context, masking=True)
    staged, parameters, sources = [], region_history.PerRegion(), {}
    try:
        for owner, record in zip(owners, records):
            props = owner.frelled_vectors
            if not props.filepath.strip():
                raise ValueError(owner.name+': choose a vector file first.')
            source = bpy.path.abspath(props.filepath)
            if source not in sources:
                from . import safety_limits
                from .safety_policy import identity
                maximum = safety_limits.limit(scene, 'particle_count')
                sources[source] = vector_io.read_table(source,
                    0 if confirmed or identity(source) in (approved_paths or []) else maximum)
            rows = sources[source]
            prepared = fits_operations.prepare_region(record)
            keep = np.zeros(len(rows), dtype=bool)
            for start in range(0, len(rows), 65536):
                keep[start:start+65536] = fits_operations.contains(prepared, rows[start:start+65536, :3])
            staged.append(build(scene, owner, rows[keep], source))
            values = {field: (list(getattr(props, field)) if field.endswith('colour') else getattr(props, field))
                      for field in FIELDS}
            values.update(filepath=source, vectors=int(keep.sum()), boundary_rule='anchor inside, boundary included',
                          region=record)
            parameters[owner.name] = dict(map=values)
    except Exception:
        for ob in staged:
            remove(ob)
        raise
    for ob in objects(scene):
        if ob not in staged and ob.get('frelled_mapping_region') in owners:
            remove(ob)
    for owner in owners:
        regions.display(owner, 'WIRE')
    scene.frelled_mapping.status = 'Vectors: '+'. '.join(
        f'{ob.get("frelled_mapping_region").name}: {len(ob.data.vertices):,} vector(s)' for ob in staged)
    region_history.write_records(scene, parameters.keys(), 'maps', 'Vectors', parameters)
    update(scene)
    return len(staged)


def action(context, command, confirmed=False, approved_files='[]'):
    if command == 'GENERATE':
        import json
        return generate(context, confirmed, json.loads(approved_files))
    owners = set(regions.selected(context))
    if not owners:
        raise ValueError('Select one or more regions first.')
    targets = [ob for ob in objects(context.scene) if ob.get('frelled_mapping_region') in owners]
    if command == 'DELETE':
        for ob in targets:
            remove(ob)
    elif command == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners:
                ob.select_set(False)
        for ob in targets:
            ob['frelled_mapping_hidden'] = False
            visible(context.scene, ob)
            if not ob.hide_get():
                ob.select_set(True)
                context.view_layer.objects.active = ob
    elif command == 'VISIBILITY':
        hide = bool(targets) and all(not ob.get('frelled_mapping_hidden') for ob in targets)
        for ob in targets:
            ob['frelled_mapping_hidden'] = hide
    update(context.scene)
    return len(targets)


def packed(scene, ob):
    data = np.column_stack((attribute(ob.data, 'vector_start'), attribute(ob.data, 'vector_direction')))
    data[:, [1, 4]] *= scene.frelled.spectral_stretch
    matrix = np.asarray(ob.matrix_world, dtype='f8')
    data[:, :3] = data[:, :3] @ matrix[:3, :3].T + matrix[:3, 3]
    data[:, 3:] = data[:, 3:] @ matrix[:3, :3].T
    if not np.isfinite(data).all():
        raise ValueError('Displayed vector coordinates exceed the supported numeric range.')
    return data


def draw():
    scene = bpy.context.scene
    if scene is None or bpy.context.region_data is None:
        return
    for ob in objects(scene):
        owner = ob.get('frelled_mapping_region')
        if owner is None or owner.name not in scene.objects or regions.figure_hidden(owner) or not ob.visible_get():
            continue
        token = ob.as_pointer()
        stamp = (scene.frelled.spectral_stretch, tuple(v for row in ob.matrix_world for v in row))
        entry = entries.get(token)
        try:
            if entry is None or stamp != entry['stamp']:
                if entry:
                    entry['renderer'].close()
                entry = dict(stamp=stamp, renderer=vector_render.GPUVectors(packed(scene, ob)))
                entries[token] = entry
            entry['renderer'].draw(owner.frelled_vectors)
        except Exception as exc:
            scene.frelled_mapping.status = 'Vector drawing failed: '+str(exc)


@persistent
def changed(scene, depsgraph):
    global busy
    if busy:
        return
    busy = True
    try:
        # Handles deletion via Blender as well as the FRELLED region controls.
        for ob in list(objects(scene)):
            if ob.get('frelled_mapping_region') is None:
                remove(ob)
        live = {ob.as_pointer() for ob in bpy.data.objects if ob.get('frelled_vector_map')}
        for token in list(entries):
            if token not in live:
                entries.pop(token)['renderer'].close()
    finally:
        busy = False


@persistent
def restore(_):
    clear()
    for scene in bpy.data.scenes:
        update(scene)


@persistent
def before_load(_):
    clear()


def handlers():
    return ((bpy.app.handlers.load_pre, before_load), (bpy.app.handlers.load_post, restore),
            (bpy.app.handlers.undo_post, restore), (bpy.app.handlers.redo_post, restore),
            (bpy.app.handlers.depsgraph_update_post, changed))


def register():
    global handle
    for collection, callback in handlers():
        if callback not in collection:
            collection.append(callback)
    if not bpy.app.background and handle is None:
        handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')
    restore(None)


def unregister():
    global handle
    clear()
    if handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(handle, 'WINDOW')
        handle = None
    for collection, callback in handlers():
        if callback in collection:
            collection.remove(callback)
