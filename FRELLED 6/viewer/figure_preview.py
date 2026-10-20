"""FITS-only region/camera view clipping, removed before saves and captures."""
from contextlib import contextmanager

import bpy
from bpy.app.handlers import persistent

from . import figure_capture, regions

TAG = 'frelled_camera_preview'
_signatures = {}
_attachments = {}
_paused = set()


def groups(scene=None):
    return [g for g in bpy.data.node_groups if g.get(TAG) and
            (scene is None or g.get('frelled_preview_scene') == scene)]


def detach(mat, node):
    incoming = list(node.inputs['Surface'].links)
    outgoing = list(node.outputs['Surface'].links)
    if incoming:
        for link in outgoing:
            mat.node_tree.links.new(incoming[0].from_socket, link.to_socket)
    mat.node_tree.nodes.remove(node)


def clear(scene=None):
    owned = set(groups(scene))
    images = {bpy.data.images.get(group.get('frelled_clip_parameters', '')) for group in owned}
    if owned:
        for mat in bpy.data.materials:
            if mat.use_nodes:
                for node in list(mat.node_tree.nodes):
                    if node.type == 'GROUP' and node.node_tree in owned:
                        detach(mat, node)
    for group in owned:
        if not group.users:
            bpy.data.node_groups.remove(group)
    for image in images:
        if image is not None and not image.users:
            bpy.data.images.remove(image)
    if scene is None:
        _signatures.clear()
        _attachments.clear()
    else:
        _signatures.pop(scene.as_pointer(), None)
        _attachments.pop(scene.as_pointer(), None)


def attachment_signature(group, materials):
    return (group.as_pointer(), group.users, tuple(sorted(
        (mat.as_pointer(), len(mat.node_tree.nodes), len(mat.node_tree.links)) for mat in materials)))


def camera(scene, space):
    if space.region_3d.view_perspective != 'CAMERA' or space.shading.type not in {'MATERIAL', 'RENDERED'}:
        return None
    cam = space.camera if space.use_local_camera else scene.camera
    if cam is None or not cam.get('frelled_figure_camera') or not cam.data.frelled_image.clip_fits:
        return None
    owner = cam.get('frelled_camera_region')
    return cam if owner is not None and owner.name in scene.objects else None


def target(scene, space, view_layer):
    if space.shading.type not in {'MATERIAL', 'RENDERED'}:
        return None
    if space.region_3d.view_perspective == 'CAMERA':
        cam = camera(scene, space)
        return cam.get('frelled_camera_region') if cam else None
    if not scene.frelled.region_clip:
        return None
    active = view_layer.objects.active
    selected = [ob for ob in regions.regions(scene) if ob.name in view_layer.objects
                and ob.select_get(view_layer=view_layer)]
    return active if len(selected) == 1 and selected[0] == active else None


def sync(scene, space, view_layer, depsgraph):
    if scene.as_pointer() in _paused:
        return
    owner = target(scene, space, view_layer)
    materials = figure_capture.fits_materials(scene, view_layer) if owner else set()
    if not materials:
        if groups(scene):
            clear(scene)
        return
    try:
        parameters = figure_capture.box_parameters(owner, depsgraph)
    except (ValueError, RuntimeError):
        clear(scene)
        return
    owned = groups(scene)
    group = owned[0] if owned else figure_capture.clip_group(owner, depsgraph, live=True)
    if not owned:
        del group['frelled_capture_clip']
        group[TAG] = True
        group['frelled_preview_scene'] = scene
        group.name = 'FRELLED region view clipping'
    signature = (owner.as_pointer(), parameters)
    if _signatures.get(scene.as_pointer()) != signature:
        figure_capture.update_group(group, parameters)
        _signatures[scene.as_pointer()] = signature
    # Keep masks on previously visited projections while clipping stays active.
    # Removing/reinserting nodes when stacks hide invalidates Eevee's cached
    # shaders, making every return to a projection expensive again.
    if _attachments.get(scene.as_pointer()) == attachment_signature(group, materials):
        return
    for mat in materials:
        existing = [n for n in mat.node_tree.nodes if n.type == 'GROUP' and n.node_tree == group]
        if not existing:
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            for output in [n for n in nodes if n.type == 'OUTPUT_MATERIAL']:
                socket = output.inputs['Surface']
                if socket.is_linked:
                    previous = socket.links[0].from_socket
                    node = nodes.new('ShaderNodeGroup')
                    node.node_tree = group
                    links.new(previous, node.inputs['Surface'])
                    links.new(node.outputs['Surface'], socket)
    _attachments[scene.as_pointer()] = attachment_signature(group, materials)


def resume(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
            if areas:
                area = max(areas, key=lambda a: a.width*a.height)
                with bpy.context.temp_override(window=window, area=area):
                    sync(scene, area.spaces.active, window.view_layer, bpy.context.evaluated_depsgraph_get())
                break


@contextmanager
def suspended(scene):
    key = scene.as_pointer()
    nested = key in _paused
    _paused.add(key)
    clear(scene)
    try:
        yield
    finally:
        if not nested:
            _paused.discard(key)
            resume(scene)


@persistent
def before_save(_):
    clear()


def register():
    bpy.app.handlers.save_pre.append(before_save)


def unregister():
    clear()
    _paused.clear()
    if before_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(before_save)
