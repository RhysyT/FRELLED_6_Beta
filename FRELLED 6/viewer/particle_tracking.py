"""Particle medians used as persistent viewport and optional camera targets."""
import math

import bpy
import numpy as np
from mathutils import Vector

TAG = 'frelled_particle_tracker'
_states = {}
_views = {}
_changing = False


def view_spaces(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    yield area.spaces.active


def tracker(component):
    return next((ob for ob in component.id_data.objects
                 if ob.get(TAG) == component.uid), None)


def camera_component(cam):
    for scene in cam.users_scene:
        if hasattr(scene, 'frelled_particles'):
            for component in scene.frelled_particles.components:
                if component.track and component.tracking_camera == cam:
                    return component
    return None


def camera_target(cam):
    component = camera_component(cam)
    ob = tracker(component) if component else None
    # Location is current even within frame_change_pre, before depsgraph evaluation.
    return Vector(ob.location) if ob else None


def points(component, entry):
    rows = entry['source'].frame(entry.get('animation_frame', component.id_data.frame_current))
    result = np.array(rows[:, [0, 2, 1]], dtype='f8', copy=True)
    result[:, 1] *= component.id_data.frelled.spectral_stretch
    return result


def bind_views(scene, ob):
    for space in view_spaces(scene):
        token = space.as_pointer()
        if space.lock_object != ob:
            _views[token] = (space, space.lock_object, space.lock_bone, space.lock_cursor)
            space.lock_cursor = False
            space.lock_bone = ''
            space.lock_object = ob
            space.region_3d.view_location = ob.location


def update(component, entry):
    if not component.track:
        return
    from . import particle_runtime, camera_animation
    token = particle_runtime.key(component)
    ob = tracker(component)
    if ob is None:
        _states.pop(token, None)
        ob = bpy.data.objects.new(component.name + ' tracking target', None)
        ob[TAG] = component.uid
        component.id_data.collection.objects.link(ob)
        ob.hide_render = ob.hide_select = True
        for layer in component.id_data.view_layers:
            ob.hide_set(True, view_layer=layer)
    stamp = (id(entry['source']), entry.get('animation_frame', component.id_data.frame_current),
             component.id_data.frelled.spectral_stretch)
    if _states.get(token) != stamp:
        ob.location = np.median(points(component, entry), axis=0)
        _states[token] = stamp
    bind_views(component.id_data, ob)
    cam = component.tracking_camera
    if cam is not None and cam.name in component.id_data.objects:
        camera_animation.apply(cam)


def frame(component, entry):
    """Fit a sphere containing the nearest 90% of centres, once on activation."""
    ob = tracker(component)
    if ob is None:
        return
    offsets = points(component, entry) - np.asarray(ob.location)
    distances = np.linalg.norm(offsets, axis=1)
    rank = max(0, math.ceil(.9 * len(distances)) - 1)
    radius = float(np.partition(distances, rank)[rank])
    if radius <= 0:
        return  # A single-particle tracking file retains the user's zoom.
    for space in view_spaces(component.id_data):
        view = space.region_3d
        if view.view_perspective == 'CAMERA':
            continue
        matrix = view.window_matrix
        scale = max(abs(matrix[0][0]), abs(matrix[1][1]))
        if view.is_perspective:
            distance = radius * math.sqrt(1 + scale * scale)
        elif scale > 0:
            distance = view.view_distance * radius * scale
        else:
            distance = radius * 3.5
        view.view_distance = max(distance * 1.1, .001)
        space.clip_end = max(space.clip_end, view.view_distance + radius * 2)


def release(component, *, forget_camera=True):
    from . import particle_runtime, camera_animation
    ob = tracker(component)
    if ob is not None:
        for space in view_spaces(component.id_data):
            if space.lock_object != ob:
                continue
            saved = _views.pop(space.as_pointer(), None)
            space.lock_object = None
            space.region_3d.view_location = ob.location
            if saved:
                _, previous, bone, cursor = saved
                try:
                    space.lock_object = previous
                except ReferenceError:
                    pass
                space.lock_bone, space.lock_cursor = bone, cursor
        bpy.data.objects.remove(ob, do_unlink=True)
    _states.pop((component.id_data.as_pointer(), component.uid), None)
    cam = component.tracking_camera
    if forget_camera:
        component.tracking_camera = None
    if cam is not None and cam.name in component.id_data.objects:
        # Removing the empty restores the original, untouched region offsets.
        camera_animation.apply(cam)


def stop(component):
    component['track'] = False
    release(component)


def changed(component, context):
    global _changing
    if _changing:
        return
    from . import particle_runtime, regions, figure_export, camera_animation
    _changing = True
    try:
        if not component.track:
            release(component)
            return
        entry = particle_runtime.entries.get(particle_runtime.key(component))
        if not component.loaded or entry is None:
            stop(component)
            return
        for other in component.id_data.frelled_particles.components:
            if other.uid != component.uid and other.track:
                stop(other)
        component.tracking_camera = None
        selected = regions.selected(context)
        if len(selected) == 1:
            cam = figure_export.camera_for(component.id_data, selected[0])
            if cam is not None:
                if not cam.data.frelled_animation.get('initialized'):
                    camera_animation.adopt(cam)
                component.tracking_camera = cam
        update(component, entry)
        frame(component, entry)
        context.view_layer.update()
    except (OSError, ValueError, RuntimeError, IndexError) as exc:
        stop(component)
        component.status = f'Particle tracking failed: {exc}'
    finally:
        _changing = False
        particle_runtime.redraw()


def sync(scene):
    from . import particle_runtime
    if not hasattr(scene, 'frelled_particles'):
        return
    for component in scene.frelled_particles.components:
        if component.track:
            entry = particle_runtime.entries.get(particle_runtime.key(component))
            if entry is not None:
                try:
                    update(component, entry)
                except (OSError, ValueError, RuntimeError, IndexError) as exc:
                    component.status = f'Particle tracking failed: {exc}'


def reset():
    _states.clear()
    _views.clear()
    # Preserve valid saved trackers and remove deleted/disabled-component leftovers.
    for scene in bpy.data.scenes:
        active = {c.uid for c in scene.frelled_particles.components if c.track}
        seen = set()
        for ob in list(scene.objects):
            uid = ob.get(TAG)
            if uid is not None:
                if uid not in active or uid in seen:
                    bpy.data.objects.remove(ob, do_unlink=True)
                seen.add(uid)


def shutdown():
    for scene in bpy.data.scenes:
        if hasattr(scene, 'frelled_particles'):
            for component in scene.frelled_particles.components:
                release(component, forget_camera=False)
    _states.clear()
    _views.clear()
