"""A camera-only, unlit black backing fitted to the projected region box."""
from contextlib import contextmanager

import bpy
from mathutils import Vector

TAG = 'frelled_blackground'
_capturing = {}


def objects(scene):
    return [ob for ob in scene.objects if ob.get(TAG)]


def remove(ob):
    mesh = ob.data
    materials = list(mesh.materials)
    bpy.data.objects.remove(ob, do_unlink=True)
    if not mesh.users:
        bpy.data.meshes.remove(mesh)
    for mat in materials:
        if mat and not mat.users:
            bpy.data.materials.remove(mat)


def hull(points):
    """Convex silhouette of the eight projected box corners."""
    points = sorted(set(points))
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    sides = []
    for sequence in (points, list(reversed(points))):
        side = []
        for point in sequence:
            while len(side) >= 2 and cross(side[-2], side[-1], point) <= 0:
                side.pop()
            side.append(point)
        sides.extend(side[:-1])
    return sides


def vertices(cam, target, depsgraph):
    evaluated = target.evaluated_get(depsgraph)
    inverse = cam.matrix_world.normalized().inverted()
    points = [inverse @ evaluated.matrix_world @ Vector(v) for v in evaluated.bound_box]
    depth = max(-v.z for v in points)
    # Keep the region's projected outline, but put its backing behind generated
    # maps as well. Planar products can be layered beyond the region boundary.
    scene = depsgraph.scene.original
    layer = scene.view_layers[depsgraph.view_layer.name]
    for ob in scene.objects:
        if (ob.get('frelled_mapping_product') and ob.get('frelled_mapping_product') != 'AXES'
                and ob.type in {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT'}
                and ob.visible_get(view_layer=layer)):
            mapped = ob.evaluated_get(depsgraph)
            depth = max(depth, *(-v.z for v in (inverse @ mapped.matrix_world @ Vector(corner)
                                               for corner in mapped.bound_box)))
    # Leave a small gap behind the furthest map/region corner, avoiding z-fighting.
    depth += max(depth*1e-5, 1e-4)
    if cam.data.type == 'PERSP':
        # No finite backing can match a box crossing the camera's eye plane.
        if any(v.z >= -cam.data.clip_start for v in points):
            return []
        outline = hull([(v.x/-v.z, v.y/-v.z) for v in points])
        return [(x*depth, y*depth, -depth) for x, y in outline]
    return [(x, y, -depth) for x, y in hull([(v.x, v.y) for v in points])]


def create(scene, cam):
    mesh = bpy.data.meshes.new('FRELLED blackground')
    ob = bpy.data.objects.new(mesh.name, mesh)
    ob[TAG] = True
    ob['frelled_blackground_camera'] = cam
    ob.hide_select = True
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new(mesh.name)
    mat.use_nodes = True
    mat.diffuse_color = (0, 0, 0, 1)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (0, 0, 0, 1)
    output = nodes.new('ShaderNodeOutputMaterial')
    links.new(emission.outputs[0], output.inputs['Surface'])
    mesh.materials.append(mat)
    return ob


def sync(scene):
    from . import figure_export, regions
    owned = objects(scene)
    cams = figure_export.cameras(scene)
    for ob in owned[:]:
        cam = ob.get('frelled_blackground_camera')
        if cam not in cams or cam.get('frelled_camera_region') is None:
            remove(ob)
            owned.remove(ob)
    cam = _capturing.get(scene.as_pointer(), scene.camera)
    target = cam.get('frelled_camera_region') if cam in cams else None
    enabled = (target is not None and target.name in scene.objects and
               scene.frelled_figures.preset == 'PRINT' and cam.data.frelled_image.enable_blackground
               and not regions.figure_hidden(target))
    backing = next((ob for ob in owned if ob.get('frelled_blackground_camera') == cam), None)
    if enabled:
        points = vertices(cam, target, bpy.context.evaluated_depsgraph_get())
        enabled = len(points) >= 3
        if enabled:
            if backing is None:
                backing = create(scene, cam)
                owned.append(backing)
            signature = [v for point in points for v in point]
            if list(backing.get('frelled_outline', [])) != signature:
                backing.data.clear_geometry()
                backing.data.from_pydata(points, [], [tuple(range(len(points)))])
                backing.data.update()
                backing['frelled_outline'] = signature
            matrix = cam.matrix_world.normalized()
            if backing.matrix_world != matrix:
                backing.matrix_world = matrix
    preview = scene.as_pointer() in _capturing or any(
        w.scene == scene and any(a.type == 'VIEW_3D' and
            a.spaces.active.region_3d.view_perspective == 'CAMERA' and
            (a.spaces.active.camera if a.spaces.active.use_local_camera else scene.camera) == cam
            for a in w.screen.areas) for w in bpy.context.window_manager.windows)
    for ob in owned:
        hidden = not (enabled and ob == backing)
        if ob.hide_render != hidden:
            ob.hide_render = hidden
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != (hidden or not preview):
                ob.hide_set(hidden or not preview, view_layer=layer)


def changed(self, context):
    if context.scene:
        sync(context.scene)


@contextmanager
def capture(scene, cam):
    key = scene.as_pointer()
    previous = _capturing.get(key)
    _capturing[key] = cam
    try:
        sync(scene)
        bpy.context.view_layer.update()
        yield
    finally:
        if previous is None:
            _capturing.pop(key, None)
        else:
            _capturing[key] = previous
        sync(scene)
