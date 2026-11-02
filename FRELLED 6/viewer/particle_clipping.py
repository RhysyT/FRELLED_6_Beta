"""Scale ordinary viewport depth ranges to visible particle bounds and zoom."""
import itertools
import math

import bpy
import numpy as np

_previous = {}


def bounds(data, positions=None):
    radius = float(data[:, 3].max())
    low, high = positions if positions is not None else (data[:, :3].min(axis=0), data[:, :3].max(axis=0))
    return low.astype('f8') - radius, high.astype('f8') + radius


def depth_range(eye, distance, boxes):
    """Keep the near plane small relative to zoom, and encompass loaded extents."""
    eye = np.asarray(eye, dtype='f8')
    farthest = max(float(np.linalg.norm(np.asarray(corner) - eye))
                   for low, high in boxes
                   for corner in itertools.product(*zip(low, high)))
    # Orthographic views also need space behind their centre. A generous far
    # margin avoids repeated projection changes during orbiting.
    far = max(10000., farthest * 4)
    # A fixed .001 at simulation scales loses clip-space precision in perspective.
    # Scaling with zoom retains close inspection without an enormous depth ratio.
    near = max(.001, float(distance) * 1e-4,
               min(far * 1e-6, float(distance) * .01))
    return near, max(far, near * 100)


def visible_bounds(scene):
    from . import particle_runtime
    if not hasattr(scene, 'frelled_particles'):
        return []
    result = []
    for component in scene.frelled_particles.components:
        entry = particle_runtime.entries.get((scene.as_pointer(), component.uid))
        if component.visible and component.loaded and entry and 'bounds' in entry:
            result.append(entry['bounds'])
    return result


def restore(space):
    previous = _previous.pop(space.as_pointer(), None)
    if previous:
        space.clip_start, space.clip_end = previous[1:]
        return True
    return False


def update_view(scene, space):
    if space is None or space.type != 'VIEW_3D':
        return False
    # Fly/Walk temporarily use a different orbit distance. Keep the established
    # projection throughout navigation, then resume adaptation after it exits.
    if any(op.bl_idname in {'VIEW3D_OT_fly', 'VIEW3D_OT_walk'}
           for window in bpy.context.window_manager.windows
           if window.scene == scene and any(area.spaces.active == space for area in window.screen.areas)
           for op in window.modal_operators):
        return False
    boxes = visible_bounds(scene)
    if not boxes:
        return restore(space)
    view = space.region_3d
    if view.view_perspective == 'CAMERA':
        return False  # Managed cameras already have their own clipping calculation.
    eye = view.view_matrix.inverted().translation
    near, far = depth_range(eye, view.view_distance, boxes)
    if far <= space.clip_end and far >= space.clip_end * .5:
        near = max(near, min(space.clip_end * 1e-6, view.view_distance * .01))
    _previous.setdefault(space.as_pointer(), (space, space.clip_start, space.clip_end))
    changed = False
    if not math.isclose(near, space.clip_start, rel_tol=.05, abs_tol=1e-6):
        space.clip_start = near
        changed = True
    # Expand immediately, but shrink only after a substantial scale change.
    if far > space.clip_end or far < space.clip_end * .5:
        space.clip_end = far
        changed = True
    if changed and not bpy.app.background:
        view.update()
    return changed


def sync(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D' and update_view(scene, area.spaces.active):
                    area.tag_redraw()


def clear():
    for space, near, far in list(_previous.values()):
        try:
            space.clip_start, space.clip_end = near, far
        except ReferenceError:
            pass
    _previous.clear()
