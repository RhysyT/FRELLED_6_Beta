"""One mesh per catalogue batch, including its optional name labels."""
from . import component_visibility
import json
from math import pi
import bpy
from . import navigation, query_markers, regions


def rows(coll):
    return json.loads(coll.get('frelled_query_combined_rows', '[]'))


def update(scene, coll):
    owner = coll.get('frelled_query_region')
    orphan = owner is None or owner.name not in scene.objects
    ob = next(iter(coll.objects), None)
    if ob is None:
        return
    hide = orphan or regions.figure_hidden(owner)
    for layer in scene.view_layers:
        if ob.name in layer.objects:
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)
    stamp = repr((scene.frelled.spectral_stretch, navigation.projection(scene),
        *(coll.get('frelled_query_' + key) for key in (
            'marker_size', 'text_size', 'label_position', 'hidden', 'labels_hidden',
            'reveal_suppressed')), tuple(coll['frelled_query_colour'])))
    if coll.get('frelled_query_combined_stamp') == stamp:
        return
    records = rows(coll)
    vertices, faces = [], []
    template = query_markers.shape_data(coll['frelled_query_shape'])
    temp = bpy.data.objects.new('Temporary catalogue geometry', template)
    scene.collection.objects.link(temp)
    font = bpy.data.curves.new('Temporary catalogue labels', 'FONT')
    text = bpy.data.objects.new('Temporary catalogue label', font)
    scene.collection.objects.link(text)
    size = float(coll['frelled_query_marker_size'])
    text_size = float(coll['frelled_query_text_size'])
    position = coll.get('frelled_query_label_position', 'RIGHT')
    font.size = text_size
    font.align_x = 'RIGHT' if position == 'LEFT' else 'CENTER' if position in ('ABOVE', 'BELOW') else 'LEFT'
    font.align_y = 'BOTTOM' if position == 'ABOVE' else 'TOP' if position == 'BELOW' else 'CENTER'
    text.rotation_euler[0] = pi / 2

    def append(mesh, matrix, centre):
        offset = len(vertices)
        vertices.extend(tuple(matrix @ v.co + centre) for v in mesh.vertices)
        faces.extend(tuple(offset + i for i in polygon.vertices) for polygon in mesh.polygons)

    from mathutils import Matrix, Vector
    try:
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = temp.evaluated_get(depsgraph)
        marker_mesh = evaluated.to_mesh()
        try:
            for record in records:
                if record.get('suppressed') and not coll.get('frelled_query_reveal_suppressed'):
                    continue
                centre = Vector(navigation.to_world(scene, record['pixels']))
                if not coll.get('frelled_query_hidden'):
                    append(marker_mesh, Matrix.Scale(size, 4), centre)
                if not coll.get('frelled_query_labels_hidden'):
                    font.body = record['name']
                    bpy.context.view_layer.update()
                    label = text.evaluated_get(depsgraph)
                    label_mesh = label.to_mesh()
                    gap = size / 2 + max(.1, size * .1)
                    shift = Vector((-gap, 0, 0) if position == 'LEFT' else
                                   (0, 0, gap) if position == 'ABOVE' else
                                   (0, 0, -gap) if position == 'BELOW' else (gap, 0, 0))
                    try:
                        append(label_mesh, text.rotation_euler.to_matrix().to_4x4(), centre + shift)
                    finally:
                        label.to_mesh_clear()
        finally:
            evaluated.to_mesh_clear()
        mesh = bpy.data.meshes.new('Combined catalogue markers')
        try:
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            mat = ob.data.materials[0]
            mesh.materials.append(mat)
            colour = (*coll['frelled_query_colour'], 1.)
            mat.diffuse_color = colour
            next(n for n in mat.node_tree.nodes if n.type == 'EMISSION').inputs['Color'].default_value = colour
        except Exception:
            bpy.data.meshes.remove(mesh)
            raise
        old = ob.data
        ob.data = mesh
        if old.users == 0:
            bpy.data.meshes.remove(old)
        coll['frelled_query_combined_stamp'] = stamp
        coll['frelled_query_projection'] = scene.get('frelled_projection', 'XY')
    finally:
        bpy.data.objects.remove(temp, do_unlink=True)
        bpy.data.objects.remove(text, do_unlink=True)
        bpy.data.curves.remove(font)
        if isinstance(template, bpy.types.Mesh):
            bpy.data.meshes.remove(template)
        else:
            bpy.data.curves.remove(template)


def build(scene, coll, owner, bounds, rows, sky_wcs, source, appearance):
    records = [dict(row, pixels=list(query_markers.position(
        scene, row, owner, bounds, sky_wcs, source))) for row in rows]
    coll['frelled_query_combined_rows'] = json.dumps(records, allow_nan=False)
    mesh = bpy.data.meshes.new('Combined catalogue markers')
    ob = bpy.data.objects.new('Catalogue markers and labels', mesh)
    coll.objects.link(ob)
    ob['frelled_query_combined'] = True
    mesh.materials.append(query_markers.material(appearance['colour']))
    update(scene, coll)
    return coll
