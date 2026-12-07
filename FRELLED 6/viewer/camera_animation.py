"""Region-centred camera orbits and viewport turntable recordings."""
import math
import json
from pathlib import Path

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ExportHelper
from mathutils import Vector

from . import figure_export as figures
from . import project_folder

FORMATS = [('MP4', 'MP4 / H.264', 'Perceptually lossless movie with slowest encoding'),
           ('PNG', 'PNG sequence', 'Lossless numbered images'),
           ('JPEG', 'JPEG sequence', 'Numbered compressed images')]
EXTENSIONS = {'MP4': '.mp4', 'PNG': '.png', 'JPEG': '.jpg'}
_updating = False
_recording = None
_timeline_states = {}


def control_camera(context):
    """Keep camera controls available while editing or deselecting regions."""
    cam = figures.selected_camera(context)
    if cam is not None:
        return cam
    scene = context.scene
    for cam in (scene.get('frelled_last_figure_camera'), scene.camera):
        if (cam is not None and cam.name in scene.objects and cam.get('frelled_figure_camera')
                and cam.get('frelled_camera_region') is not None
                and cam['frelled_camera_region'].name in scene.objects):
            return cam
    return None


def rotation_period(scene):
    cam = scene.camera
    if cam and cam.get('frelled_figure_camera'):
        return cam.data.frelled_animation.turn_frames
    return max((cam.data.frelled_animation.turn_frames for cam in figures.cameras(scene)), default=0)


def timeline_end(scene, period=None):
    from . import modes, volumes
    period = rotation_period(scene) if period is None else period
    if modes.current(scene) == '2D' and period:
        manifests = [item['manifest'] for item in volumes.entries(scene)]
        if scene.get('frelled_manifest'):
            manifests.append(modes.manifest(scene))
        return max([period]+[len(paths) for m in manifests for paths in m['projections'].values()])
    return period


def sync_timeline(scene):
    if _recording is not None:
        return
    from . import modes, navigation
    period = rotation_period(scene)
    fields = ('frame_start', 'frame_end', 'use_preview_range', 'lock_frame_selection_to_range')
    key = 'frelled_rotation_timeline'
    state = (period, modes.current(scene), timeline_end(scene, period))
    if _timeline_states.get(scene.as_pointer()) == state:
        return
    if period:
        if key not in scene:
            previous = json.loads(scene['frelled_3d_timeline']) if 'frelled_3d_timeline' in scene else None
            scene[key] = json.dumps({field: previous[field] if previous else getattr(scene, field) for field in fields})
        scene.frame_start, scene.frame_end = 1, state[2]
        scene.use_preview_range = False
        scene.lock_frame_selection_to_range = True
        navigation.frame_timeline(scene, state[2])
    elif key in scene:
        saved = json.loads(scene[key])
        del scene[key]
        if modes.current(scene) == '2D':
            if 'frelled_3d_timeline' in scene:
                previous = json.loads(scene['frelled_3d_timeline'])
                previous.update(saved)
                scene['frelled_3d_timeline'] = json.dumps(previous)
            modes.sync_slice(scene)
        else:
            for field, value in saved.items():
                setattr(scene, field, value)
        navigation.frame_timeline(scene, scene.frame_end, scene.frame_start)
    _timeline_states[scene.as_pointer()] = state


def object_for(data):
    return next((ob for ob in bpy.data.objects if ob.type == 'CAMERA' and ob.data == data
                 and ob.get('frelled_figure_camera')), None)


def centre(cam):
    target = cam.get('frelled_camera_region')
    return sum(figures.corners(target), Vector())/8 if target else Vector()


def target_position(cam):
    from . import particle_tracking
    tracked = particle_tracking.camera_target(cam)
    if tracked is not None:
        return tracked
    p = cam.data.frelled_animation
    return centre(cam)+Vector(tuple(p.get('offset_'+axis, 0.) for axis in 'xyz'))


def azimuth(p):
    base = p.get('base_azimuth', 0.)
    cam = object_for(p.id_data)
    scene = next(iter(cam.users_scene), None) if cam else None
    if p.turn_frames and scene:
        base += (scene.frame_current_final-1)*360/p.turn_frames
    return base if not p.turn_frames and base == 360 else base % 360


def set_azimuth(p, value):
    if not p.turn_frames:
        p['base_azimuth'] = value


def target_get(axis):
    def get(p):
        cam = object_for(p.id_data)
        return target_position(cam)['xyz'.index(axis)] if cam else 0.
    return get


def target_set(axis):
    def set(p, value):
        cam = object_for(p.id_data)
        from . import particle_tracking
        if cam and not p.turn_frames and particle_tracking.camera_component(cam) is None:
            p['offset_'+axis] = value-centre(cam)['xyz'.index(axis)]
    return set


def adopt(cam):
    """Import existing/expert-edited transforms without moving the camera."""
    global _updating
    from . import particle_tracking
    if _updating or cam.data.frelled_animation.turn_frames or particle_tracking.camera_component(cam) is not None:
        return
    _updating = True
    try:
        p = cam.data.frelled_animation
        position = cam.matrix_world.translation
        forward = cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        distance = max(.0001, (centre(cam)-position).dot(forward))
        target = position+forward*distance
        direction = (position-target).normalized()
        p['distance'] = distance
        p['altitude'] = math.degrees(math.asin(max(-1., min(1., direction.z))))
        altitude_ui(p)
        p['base_azimuth'] = math.degrees(math.atan2(direction.x, -direction.y)) % 360
        for axis, value in zip('xyz', target-centre(cam)):
            p['offset_'+axis] = value
        p['initialized'] = True
        p['last_matrix'] = [v for row in cam.matrix_world for v in row]
        p['last_centre'] = list(centre(cam))
    finally:
        _updating = False


def altitude_ui(p):
    # Direct ID-property assignment (including saved cameras) otherwise leaves
    # an unbounded UI range, overriding the RNA slider's declared degree range.
    if 'altitude' in p:
        ui = p.id_properties_ui('altitude')
        values = dict(min=-90., max=90., soft_min=-90., soft_max=90., step=3., precision=2)
        current = ui.as_dict()
        if any(current.get(key) != value for key, value in values.items()):
            ui.update(**values)


def apply(cam):
    p = cam.data.frelled_animation
    a, z = math.radians(p.altitude), math.radians(p.azimuth)
    direction = Vector((math.cos(a)*math.sin(z), -math.cos(a)*math.cos(z), math.sin(a)))
    location = target_position(cam)+direction*p.distance
    # Explicit Euler keeps the horizon upright even at either pole.
    rotation = (math.pi/2-a, 0., z)
    from mathutils import Euler, Matrix
    matrix = Matrix.LocRotScale(location, Euler(rotation), Vector((1, 1, 1)))
    # Blender decomposes an assigned matrix into float32 transform channels.
    # Their round trip can differ by more than 1e-7 in rotation entries. Do not
    # tag a stationary camera on every UI poll for that numerical noise.
    if any(abs(cam.matrix_world[i][j]-matrix[i][j]) > 1e-6 for i in range(4) for j in range(4)):
        cam.matrix_world = matrix
    values = [v for row in matrix for v in row]
    if list(p.get('last_matrix', [])) != values:
        p['last_matrix'] = values
    values = list(centre(cam))
    if list(p.get('last_centre', [])) != values:
        p['last_centre'] = values
    figures.clipping(cam)


def changed(p, context):
    if _updating:
        return
    cam = object_for(p.id_data)
    if cam:
        apply(cam)
        context.view_layer.update()


def projection_changed(p, context):
    cam = object_for(p.id_data)
    if cam:
        cam.data.type = p.projection
        figures.update_camera(cam.data.frelled_image, context)


def rotation_changed(p, context):
    cam = object_for(p.id_data)
    if cam is None:
        return
    if p.turn_frames:
        if not p.get('locked'):
            p['saved_locks'] = list(cam.lock_location)+list(cam.lock_rotation)+list(cam.lock_scale)
            p['locked'] = True
        cam.lock_location = cam.lock_rotation = cam.lock_scale = (True, True, True)
    elif p.get('locked'):
        old = p.get('previous_turn_frames', 0)
        scene = next(iter(cam.users_scene), context.scene)
        if old:
            p['base_azimuth'] = (p.get('base_azimuth', 0.)+(scene.frame_current_final-1)*360/old) % 360
        saved = p.get('saved_locks', [False]*9)
        cam.lock_location, cam.lock_rotation, cam.lock_scale = saved[:3], saved[3:6], saved[6:]
        p['locked'] = False
    p['previous_turn_frames'] = p.turn_frames
    changed(p, context)
    sync_timeline(next(iter(cam.users_scene), context.scene))


class FRELLED_AnimationSettings(bpy.types.PropertyGroup):
    projection: EnumProperty(name='Projection', items=[
        ('ORTHO', 'Orthographic', 'Use a camera with an orthographic rendering, i.e. without perspective effects.'),
        ('PERSP', 'Perspective', 'Camera view with perspective')],
        default='ORTHO', update=projection_changed)
    altitude: FloatProperty(name='Alt', min=-90, max=90, precision=2, update=changed,
        description='Camera altitude above the horizontal plane, in degrees')
    azimuth: FloatProperty(name='Az', min=0, max=360, precision=2, get=azimuth, set=set_azimuth,
        update=changed, description='Camera azimuth in degrees. During rotation this follows the current frame')
    target_x: FloatProperty(name='X', get=target_get('x'), set=target_set('x'), update=changed,
        description='Camera target X position in Blender coordinates')
    target_y: FloatProperty(name='Y', get=target_get('y'), set=target_set('y'), update=changed,
        description='Camera target Y position in Blender coordinates')
    target_z: FloatProperty(name='Z', get=target_get('z'), set=target_set('z'), update=changed,
        description='Camera target Z position in Blender coordinates')
    distance: FloatProperty(name='Distance', default=1, min=.0001, soft_max=1000, precision=3,
        update=changed, description='Distance from the camera to its target. Clipping changes according to whether "Clip FITS" is enabled.')
    turn_frames: IntProperty(name='Frames per turn', default=0, min=0, soft_max=1000,
        update=rotation_changed, description='Number of frames for one complete rotation, beginning at frame 1. When enabled, most camera control options are unavailable. Set this to zero to disable rotation and  allow camera adjustments.')
    start: IntProperty(name='Start', default=1, min=1,
        description='First frame to record')
    end: IntProperty(name='End', default=250, min=1,
        description='Last frame to record, included in the output')
    filepath: StringProperty(name='Movie location', options={'PATH_SUPPORTS_BLEND_RELATIVE'},
        get=lambda p: get_filepath(p), set=lambda p, value: set_filepath(p, value),
        description='Movie filename or image-sequence prefix. Choose with the file browser')
    format: EnumProperty(name='Format', items=FORMATS, default='MP4')
    fps: IntProperty(name='Frames/s', default=25, min=1, max=240,
        description='Playback frame rate of the saved movie')


def sync(scene):
    from . import particle_tracking
    particle_tracking.sync(scene)
    if bpy.context.scene == scene:
        cam = figures.selected_camera(bpy.context)
        if cam is not None and scene.get('frelled_last_figure_camera') != cam:
            scene['frelled_last_figure_camera'] = cam
    for cam in figures.cameras(scene):
        if cam.get('frelled_camera_region') not in list(scene.objects):
            continue
        p = cam.data.frelled_animation
        altitude_ui(p)
        if not p.get('initialized'):
            adopt(cam)
        if p.turn_frames or particle_tracking.camera_component(cam) is not None:
            apply(cam)
        else:
            matrix = [v for row in cam.matrix_world for v in row]
            previous = p.get('last_matrix', matrix)
            if any(abs(a-b) > 1e-5 for a, b in zip(matrix, previous)):
                adopt(cam)
            elif tuple(p.get('last_centre', centre(cam))) != tuple(centre(cam)):
                apply(cam)
        if p.projection != cam.data.type and cam.data.type in {'ORTHO', 'PERSP'}:
            p['projection'] = 0 if cam.data.type == 'ORTHO' else 1
    sync_timeline(scene)


def prepare_view(scene, cam):
    """Choose FITS planes from the camera direction, also during a render."""
    from . import axes, geometry, modes
    from . import figure_blackground
    figure_blackground.sync(scene)
    direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    axes.set_view(scene, direction)
    if scene.get('frelled_dataset') and modes.current(scene) != '2D':
        available = modes.manifest(scene).get('projections', {})
        if available:
            projection = geometry.choose_projection(direction, scene.get('frelled_projection'), available)
            geometry.apply_projection(scene, projection, direction[geometry.AXES[projection]] < 0)


@persistent
def frame_changed(scene, depsgraph=None):
    if not hasattr(bpy.types.Camera, 'frelled_animation'):
        return
    sync(scene)
    if _recording and _recording.name in scene.objects:
        prepare_view(scene, _recording)


@persistent
def reset_timeline(_):
    _timeline_states.clear()


def output_path(scene, cam):
    p = cam.data.frelled_animation
    if p.filepath:
        return Path(bpy.path.abspath(p.filepath)).with_suffix(EXTENSIONS[p.format])
    from . import project_folder
    folder = project_folder.directory(scene)/'Movies'
    folder.mkdir(parents=True, exist_ok=True)
    return folder/(bpy.path.clean_name(cam.get('frelled_camera_region').name)+EXTENSIONS[p.format])


def get_filepath(p):
    stored = p.get('_filepath', p.get('filepath', ''))
    if stored:
        return stored
    cam = object_for(p.id_data)
    if cam and cam.get('frelled_camera_region') is not None and cam.users_scene:
        from . import project_folder
        try:
            folder = project_folder.directory(cam.users_scene[0])/'Movies'
            return str(folder/(bpy.path.clean_name(cam.get('frelled_camera_region').name)+EXTENSIONS[p.format]))
        except ValueError:
            pass
    return ''


def set_filepath(p, value):
    p['_filepath'] = value


def render(context, cam):
    """Synchronous scripting entry point. The panel uses the cancellable job."""
    from . import animation_recording
    return animation_recording.start(context, cam, asynchronous=False)


def format_changed(self, context):
    if self.filepath:
        self.filepath = str(Path(self.filepath).with_suffix(EXTENSIONS[self.output_format]))


class FRELLED_OT_animation_path(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.animation_path'
    bl_label = 'Set animation output'
    bl_description = 'Choose the movie filename or image-sequence prefix and file format'
    filename_ext = '.mp4'
    check_extension = False
    check_existing: BoolProperty(default=False, options={'HIDDEN'})
    filter_glob: StringProperty(default='*.mp4;*.png;*.jpg', options={'HIDDEN'})
    output_format: EnumProperty(name='Format', items=FORMATS, update=format_changed)
    camera_name: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @project_folder.output_operation(invoke=True, when=lambda self, context: control_camera(context) is not None)
    def invoke(self, context, event):
        cam = control_camera(context)
        if cam is None:
            return {'CANCELLED'}
        self.camera_name = cam.name
        self.output_format = cam.data.frelled_animation.format
        try:
            self.filepath = str(output_path(context.scene, cam))
            Path(self.filepath).parent.mkdir(parents=True, exist_ok=True)
        except (ValueError, OSError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return ExportHelper.invoke(self, context, event)

    def check(self, context):
        previous = self.filepath
        format_changed(self, context)
        return previous != self.filepath

    def draw(self, context):
        self.layout.prop(self, 'output_format')

    def execute(self, context):
        cam = bpy.data.objects.get(self.camera_name)
        if cam is None or cam.name not in context.scene.objects:
            self.report({'ERROR'}, 'The camera is no longer available.')
            return {'CANCELLED'}
        p = cam.data.frelled_animation
        p.format = self.output_format
        path = str(Path(self.filepath).with_suffix(EXTENSIONS[p.format]))
        # Project save/reopen performs relative-path conversion consistently.
        p.filepath = path
        return {'FINISHED'}


class FRELLED_OT_camera_animation(bpy.types.Operator):
    bl_idname = 'frelled.camera_animation'
    bl_label = 'Render camera animation'
    bl_description = 'Record the selected camera from "Start" to "End", using the image dimensions in "Figure setup"'

    def invoke(self, context, event):
        cam = control_camera(context)
        if cam:
            try:
                path = output_path(context.scene, cam)
                p = cam.data.frelled_animation
                existing = path.exists() if p.format == 'MP4' else any(
                    path.with_name(path.stem+f'_{frame:04d}'+path.suffix).exists()
                    for frame in range(p.start, p.end+1))
                if existing:
                    return context.window_manager.invoke_confirm(
                        self, event, title='Replace animation output?',
                        message='Files for this animation already exist.', confirm_text='Replace and render')
            except (ValueError, OSError) as exc:
                self.report({'ERROR'}, str(exc))
                return {'CANCELLED'}
        return self.execute(context)

    def execute(self, context):
        cam = control_camera(context)
        try:
            if cam is None:
                raise ValueError('Select one region and use "Image edit" first.')
            from . import animation_recording
            animation_recording.start(context, cam)
        except (OSError, ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_cancel_camera_animation(bpy.types.Operator):
    bl_idname = 'frelled.cancel_camera_animation'
    bl_label = 'Cancel'
    bl_description = 'Stop recording after the current frame, or stop movie encoding. Completed sequence frames are retained'

    def execute(self, context):
        from . import animation_recording
        animation_recording.cancel()
        return {'FINISHED'}


class FRELLED_PT_camera_animation(bpy.types.Panel):
    bl_label = 'Advanced camera/animation control'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 4
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from . import animation_recording, panel_help
        from .mapping import fixed_cells
        root = self.layout
        help_row = root.row()
        help_row.alignment = 'RIGHT'
        panel_help.button(help_row, 'figures_animation')
        layout = root.column()
        layout.enabled = _recording is None
        cam = control_camera(context)
        if animation_recording.active and animation_recording.active.scene == context.scene:
            root.label(text=animation_recording.active.status)
            root.operator('frelled.cancel_camera_animation', text='Cancel')
            cam = animation_recording.active.cam
        elif animation_recording.last_result and animation_recording.last_result['status'] == 'Failed':
            root.label(text='Animation failed. See the system console.', icon='ERROR')
        if cam is None:
            layout.label(text='Use "Image edit" in "Figure setup" first.')
            return
        p = cam.data.frelled_animation
        rotation, target = fixed_cells(layout, 2)
        rotation.label(text='Camera rotation')
        target.label(text='Camera target position')
        rotation.enabled = not p.turn_frames
        from . import particle_tracking
        target.enabled = not p.turn_frames and particle_tracking.camera_component(cam) is None
        alt, az = fixed_cells(rotation, 2)
        alt.prop(p, 'altitude')
        az.prop(p, 'azimuth')
        for col, axis in zip(fixed_cells(target, 3), 'xyz'):
            col.prop(p, 'target_'+axis, text='')
        projection, distance = fixed_cells(layout, 2)
        projection.row(align=True).prop(p, 'projection', expand=True)
        distance.prop(p, 'distance')
        row = layout.row(align=True)
        row.prop(p, 'filepath', text='Movie location')
        row.operator('frelled.animation_path', text='', icon='FILE_FOLDER')
        layout.label(text='Frame control')
        start, end, turn = fixed_cells(layout, 3)
        start.prop(p, 'start')
        end.prop(p, 'end')
        turn.prop(p, 'turn_frames', text='Frames/turn')
        rate, button = fixed_cells(layout, 2)
        rate.prop(p, 'fps')
        button.operator('frelled.camera_animation')


def register():
    if frame_changed not in bpy.app.handlers.frame_change_pre:
        bpy.app.handlers.frame_change_pre.append(frame_changed)
    from . import animation_recording
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.save_pre):
        if animation_recording.before_load_or_save not in handlers:
            handlers.append(animation_recording.before_load_or_save)
    if reset_timeline not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(reset_timeline)


def unregister():
    from . import animation_recording
    animation_recording.cancel()
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.save_pre):
        if animation_recording.before_load_or_save in handlers:
            handlers.remove(animation_recording.before_load_or_save)
    _timeline_states.clear()
    if reset_timeline in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(reset_timeline)
    if frame_changed in bpy.app.handlers.frame_change_pre:
        bpy.app.handlers.frame_change_pre.remove(frame_changed)


CLASSES = (FRELLED_AnimationSettings, FRELLED_OT_animation_path,
           FRELLED_OT_camera_animation, FRELLED_OT_cancel_camera_animation, FRELLED_PT_camera_animation)
