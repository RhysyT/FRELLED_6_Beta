"""Fit the XR viewer to displayed data without transforming scene objects."""
import math
import time

import bpy
from mathutils import Quaternion, Vector

_pending = None


def data_bounds(scene):
    from . import axes, modes, particle_clipping
    boxes = list(particle_clipping.visible_bounds(scene))
    model = modes.manifest(scene) if scene.get('frelled_dataset') else axes.model(scene)
    if model and 'shape' in model:
        nz, ny, nx = model['shape']
        boxes.append(((0., 0., 0.), (nx, nz*scene.frelled.spectral_stretch, ny)))
    if not boxes:
        boxes = [((-.5, -.5, -.5), (.5, .5, .5))]
    low = Vector(tuple(min(float(box[0][i]) for box in boxes) for i in range(3)))
    high = Vector(tuple(max(float(box[1][i]) for box in boxes) for i in range(3)))
    if not all(math.isfinite(value) for value in (*low, *high)):
        raise ValueError('The displayed data have invalid bounds.')
    return low, high


def box_distance(point, low, high):
    return Vector(tuple(max(low[i]-point[i], 0., point[i]-high[i]) for i in range(3))).length


def eye_at_distance(centre, direction, low, high, distance):
    # Solve the actual nearest-box distance, including diagonal/corner approaches.
    left, right = 0., (high-low).length+distance*2
    for _ in range(48):
        middle = (left+right)/2
        if box_distance(centre+direction*middle, low, high) < distance:
            left = middle
        else:
            right = middle
    return centre+direction*((left+right)/2)


def fitted_pose(scene, space=None):
    low, high = data_bounds(scene)
    centre = (low+high)/2
    units_per_metre = max(max(high-low), 1e-6)
    view = getattr(space, 'region_3d', None)
    camera = (getattr(space, 'camera', None) or scene.camera) if view and view.view_perspective == 'CAMERA' else None
    if camera is not None:
        matrix = camera.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
        direction = matrix.translation-centre
        if direction.length < units_per_metre*1e-6:
            direction = matrix.to_quaternion() @ Vector((0, 0, 1))
        direction.normalize()
        # Preserve useful camera distances, but keep close/inside or very remote
        # cameras from producing an unusable first headset view.
        distance = min(max(box_distance(matrix.translation, low, high), units_per_metre), units_per_metre*3)
    else:
        direction = view.view_rotation @ Vector((0, 0, 1)) if view else Vector((0, -1, 0))
        direction.z = 0
        if direction.length < 1e-6:
            direction = Vector((0, -1, 0))
        direction.normalize()
        distance = units_per_metre
    eye = eye_at_distance(centre, direction, low, high, distance)
    rotation = (centre-eye).to_track_quat('-Z', 'Y')
    return dict(low=low, high=high, centre=centre, eye=eye, rotation=rotation,
                units_per_metre=units_per_metre, from_camera=camera is not None)


def prepare(context):
    plan = fitted_pose(context.scene, context.space_data)
    settings = context.window_manager.xr_session_settings
    # Blender 5.2 multiplies navigation scale by View Scale and scene unit scale.
    # Compensate that factor in XR settings, leaving scene units untouched.
    settings.view_scale = 1/max(context.scene.unit_settings.scale_length, 1e-12)
    viewer_factor = settings.view_scale*context.scene.unit_settings.scale_length
    forward = plan['rotation'] @ Vector((0, 0, -1))
    yaw = math.atan2(forward.x, -forward.y)
    scene = context.scene
    # Keep the native Landmarks controls consistent with the fitted session.
    index = next((i for i, lm in enumerate(scene.vr_landmarks) if lm.get('frelled_fit')), None)
    if index is None:
        index = len(scene.vr_landmarks)
        scene.vr_landmarks.add()['frelled_fit'] = True
    scene.vr_landmarks_selected = index
    landmark = scene.vr_landmarks[index]
    landmark.name = 'FRELLED fitted view'
    landmark.type = 'CUSTOM'
    landmark.base_pose_location = plan['eye']/viewer_factor
    landmark.base_pose_angle = yaw
    landmark.base_scale = plan['units_per_metre']/viewer_factor
    scene.vr_landmarks_active = index
    # Explicit assignment also handles an already active landmark on restart.
    settings.base_pose_type = 'CUSTOM'
    settings.base_pose_location = landmark.base_pose_location
    settings.base_pose_angle = yaw
    settings.base_scale = landmark.base_scale
    settings.use_positional_tracking = True
    settings.use_absolute_tracking = False
    settings.clip_start, settings.clip_end = .005, 100.
    return plan


def align(state, plan):
    """Match the first tracked eye pose, including camera pitch and headset yaw."""
    rotation = plan['rotation'] @ Quaternion(state.viewer_pose_rotation).inverted()
    state.navigation_rotation = rotation
    state.navigation_location = plan['eye'] - rotation @ Vector(state.viewer_pose_location)


def clear():
    global _pending
    _pending = None
    if bpy.app.timers.is_registered(finish_start):
        bpy.app.timers.unregister(finish_start)


def pose_ready(state):
    if not state or state.viewer_scale <= 0:
        return False
    location = Vector(state.viewer_pose_location)
    rotation = Quaternion(state.viewer_pose_rotation)
    if not all(math.isfinite(value) for value in (*location, *rotation)) or rotation.magnitude < .5:
        return False
    # Blender returns scale=1, location=0 and identity rotation before its first
    # tracked frame. Scale alone is not readiness. RNA does not expose the
    # native is_view_data_set flag, so ignore that exact fallback pose. A fitted
    # cube start is outside its bounds, never at the world-origin cube corner.
    return bool(location.length_squared or rotation.x or rotation.y or rotation.z)


def finish_start():
    global _pending
    pending = _pending
    if pending is None:
        return None
    try:
        state = pending['wm'].xr_session_state
        if pose_ready(state):
            align(state, pending['plan'])
            _pending = None
            return None
        if time.monotonic() < pending['deadline']:
            return .02
        print('FRELLED: VR initial-view alignment timed out. The fitted base pose remains available.')
    except (ReferenceError, RuntimeError):
        pass
    _pending = None
    return None


def schedule(context, plan):
    global _pending
    clear()
    _pending = dict(wm=context.window_manager, plan=plan, deadline=time.monotonic()+20)
    bpy.app.timers.register(finish_start, first_interval=.02)


def toggle_native():
    return bpy.ops.wm.xr_session_toggle('INVOKE_DEFAULT')


def running(context=None):
    return bpy.types.XrSessionState.is_running(context or bpy.context)


def toggle(context):
    if running(context):
        clear()
        result = toggle_native()
        if 'CANCELLED' not in result:
            from . import renderer_return
            renderer_return.request(context.scene)
        return result
    clear()
    plan = prepare(context)
    result = toggle_native()
    if result != {'CANCELLED'}:
        schedule(context, plan)
    return result
