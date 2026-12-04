"""Convenient access to Blender's VR inspection and recreational navigation."""
from types import SimpleNamespace
import time

import addon_utils
import bpy
from bpy.props import EnumProperty, FloatProperty, PointerProperty
from mathutils import Quaternion, Vector

from . import panel_help
from .encoding_controls import EeveeConfirmation
from .ui import ViewerPanel

VR_ADDON = 'viewport_vr_preview'
_enabled_vr = False
_vr_error = ''
active = None


def compact_panel(cls, context):
    """Temporarily omit other sidebar bodies without changing expansion state."""
    return bool(active and context.window == active._window and context.area == active._area
                and getattr(cls, 'bl_space_type', '') == 'VIEW_3D'
                and getattr(cls, 'bl_region_type', '') in {'UI', 'TOOLS'}
                and cls is not FRELLED_PT_recreation)


def longest_dimension(scene):
    from . import modes, spectral
    if scene.get('frelled_dataset'):
        return spectral.extent(modes.manifest(scene)['shape'], scene.frelled.spectral_stretch)
    return 5.0


def flight_speed(scene):
    # At mid throttle the entire displayed extent takes five seconds to cross.
    return longest_dimension(scene) / 5.0 * scene.frelled_recreation.throttle / 50.0


def loaded(scene):
    """Called only after a successful FITS load has committed."""
    scene.frelled_recreation.throttle = 50.0


class FRELLED_RecreationSettings(bpy.types.PropertyGroup):
    throttle: FloatProperty(name='Throttle', default=50, min=0, max=100,
        subtype='PERCENTAGE', precision=0,
        description='Set the flight speed. At 50%, cross the longest displayed cube dimension in five seconds. Reset to 50% when loading FITS data')


class FRELLED_OT_flight(bpy.types.Operator):
    bl_idname = 'frelled.flight'
    bl_label = 'Flight sim mode'
    bl_description = 'Press a direction key to cruise, steer with the mouse and adjust the throttle with +/-. Press Space to stop or Escape to restore the starting view'
    bl_options = {'INTERNAL', 'BLOCKING'}

    @classmethod
    def poll(cls, context):
        from . import operations
        return bool(ViewerPanel.poll(context) and context.area and context.area.type == 'VIEW_3D'
                    and not active and not operations.busy() and not bpy.app.background)

    def invoke(self, context, event):
        global active
        self._area, self._window, self._scene = context.area, context.window, context.scene
        self._region = next(r for r in self._area.regions if r.type == 'WINDOW')
        self._view = self._area.spaces.active.region_3d
        if self._view.lock_rotation:
            self.report({'WARNING'}, 'Unlock the view before flying')
            return {'CANCELLED'}
        self._saved = (self._view.view_location.copy(), self._view.view_rotation.copy(),
                       self._view.view_distance, self._view.view_perspective)
        # Fly a free view, including when entered from a camera. Never move a scene camera.
        if self._view.view_perspective == 'CAMERA':
            matrix = self._view.view_matrix.inverted()
            eye, rotation = matrix.translation, matrix.to_quaternion()
        else:
            # Orthographic view matrices omit the viewing distance. Include it
            # explicitly, otherwise entering flight would jump to the cube centre.
            rotation = self._view.view_rotation.copy()
            eye = self._view.view_location + rotation @ Vector((0, 0, self._view.view_distance))
        self._view.view_rotation = rotation
        self._view.view_perspective = 'PERSP'
        self._view.view_distance = 0
        self._view.view_location = eye
        self._direction = Vector((0, 0, 0))
        self._direction_name = 'stopped'
        self._mouse = (0., 0.)
        self._last = time.monotonic()
        self._timer = context.window_manager.event_timer_add(.016, window=self._window)
        self._draw = bpy.types.SpaceView3D.draw_handler_add(self.draw_hud, (), 'WINDOW', 'POST_PIXEL')
        active = self
        self._window.cursor_modal_set('CROSSHAIR')
        self._window.cursor_warp(self._region.x + self._region.width // 2,
                                 self._region.y + self._region.height // 2)
        context.workspace.status_text_set('Flight: WASD / Q E direction | +/- or wheel throttle | Space stop | Enter finish | Esc cancel')
        context.window_manager.modal_handler_add(self)
        self._area.tag_redraw()
        return {'RUNNING_MODAL'}

    def draw_hud(self):
        if bpy.context.area != self._area or bpy.context.region != self._region:
            return
        import blf
        blf.size(0, 16)
        blf.color(0, 1, 1, 1, 1)
        blf.position(0, self._region.width / 2 - 5, self._region.height / 2 - 7, 0)
        blf.draw(0, '+')
        throttle = self._scene.frelled_recreation.throttle
        blf.position(0, 24, 30, 0)
        blf.draw(0, f'Throttle {throttle:.0f}% | {self._direction_name} | Space: stop | Enter: finish | Esc: cancel')

    def advance(self, seconds):
        # Integrate in elapsed seconds, independent of viewport redraw rate.
        rotation = self._view.view_rotation
        mx, my = self._mouse
        rotation = (Quaternion((0, 0, 1), -mx * seconds * 1.5) @ rotation
                    @ Quaternion((1, 0, 0), my * seconds * 1.5))
        rotation.normalize()
        self._view.view_rotation = rotation
        displacement = rotation @ self._direction * flight_speed(self._scene) * seconds
        self._view.view_location += displacement
        self._area.tag_redraw()

    def modal(self, context, event):
        if active is not self:
            return {'CANCELLED'}
        if context.scene != self._scene or self._window.scene != self._scene:
            self.finish(context, cancel=True)
            return {'CANCELLED'}
        if event.type in {'ESC', 'RIGHTMOUSE', 'WINDOW_DEACTIVATE'}:
            self.finish(context, cancel=True)
            return {'CANCELLED'}
        if event.type in {'RET', 'NUMPAD_ENTER', 'LEFTMOUSE'} and event.value == 'PRESS':
            self.finish(context)
            return {'FINISHED'}
        if event.type == 'MOUSEMOVE':
            def steering(position, centre):
                offset = (position - centre) / max(1, centre)
                if abs(offset) <= .1:
                    return 0.
                return min(1., (abs(offset) - .1) / .9) * (1 if offset > 0 else -1)
            self._mouse = (steering(event.mouse_x - self._region.x, self._region.width / 2),
                           steering(event.mouse_y - self._region.y, self._region.height / 2))
        elif event.type == 'TIMER':
            now = time.monotonic()
            # Avoid a large jump after a stalled frame.
            self.advance(min(.1, now - self._last))
            self._last = now
        elif event.value == 'PRESS':
            directions = {'W': ((0, 0, -1), 'forward'), 'S': ((0, 0, 1), 'backward'),
                          'A': ((-1, 0, 0), 'left'), 'D': ((1, 0, 0), 'right'),
                          'Q': ((0, -1, 0), 'down'), 'E': ((0, 1, 0), 'up')}
            if event.type in directions:
                direction, self._direction_name = directions[event.type]
                self._direction = Vector(direction)
            elif event.type == 'SPACE':
                self._direction = Vector((0, 0, 0))
                self._direction_name = 'stopped'
            elif event.type in {'NUMPAD_PLUS', 'EQUAL', 'WHEELUPMOUSE', 'NUMPAD_MINUS', 'MINUS', 'WHEELDOWNMOUSE'}:
                sign = 1 if event.type in {'NUMPAD_PLUS', 'EQUAL', 'WHEELUPMOUSE'} else -1
                settings = self._scene.frelled_recreation
                settings.throttle = max(0., min(100., settings.throttle + 5 * sign))
        return {'RUNNING_MODAL'}

    def finish(self, context, cancel=False):
        global active
        if active is not self:
            return
        active = None
        context.window_manager.event_timer_remove(self._timer)
        bpy.types.SpaceView3D.draw_handler_remove(self._draw, 'WINDOW')
        self._window.cursor_modal_restore()
        self._window.workspace.status_text_set(None)
        if cancel:
            self._view.view_location, self._view.view_rotation, self._view.view_distance, self._view.view_perspective = self._saved
        else:
            # Retain a useful orbit pivot after leaving flight.
            distance = max(1., self._saved[2])
            self._view.view_location += self._view.view_rotation @ Vector((0, 0, -distance))
            self._view.view_distance = distance
        self._area.tag_redraw()

    def cancel(self, context):
        self.finish(context, cancel=True)


@bpy.app.handlers.persistent
def before_load(_):
    from . import vr_view
    vr_view.clear()
    if active:
        active.finish(bpy.context, cancel=True)


def enable_vr():
    """Enable for this session, without writing the user's add-on preferences."""
    global _enabled_vr, _vr_error
    _vr_error = ''
    try:
        if not addon_utils.check(VR_ADDON)[1]:
            module = addon_utils.enable(VR_ADDON, default_set=False, persistent=True)
            if module is None:
                raise RuntimeError('Blender could not enable VR Scene Inspection')
            _enabled_vr = True
    except Exception as exc:
        _vr_error = str(exc)


class FRELLED_OT_vr_session(EeveeConfirmation, bpy.types.Operator):
    bl_idname = 'frelled.vr_session'
    bl_label = 'Start VR Session'
    bl_description = 'Start VR with the longest displayed data dimension at one metre and the data in front of you. Use the camera viewpoint when starting from a camera view'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return bool(ViewerPanel.poll(context) and context.area and context.area.type == 'VIEW_3D')

    def eevee_reason(self, context):
        from . import vr_view
        if not vr_view.running(context):
            return 'Starting a VR session requires Eevee.'

    def gpu_return_reason(self, context):
        return 'vr'

    def apply(self, context):
        from . import vr_view
        try:
            return vr_view.toggle(context)
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def draw_vr_session(layout, context):
    running = bpy.types.XrSessionState.is_running(context)
    layout.operator('frelled.vr_session', text='Stop VR Session' if running else 'Start VR Session',
                    icon='SNAP_FACE' if running else 'PLAY')
    if not running:
        layout.label(text='Longest data dimension: 1 metre')
    settings = context.window_manager.xr_session_settings
    col = layout.column(align=True, heading='Tracking')
    col.prop(settings, 'use_positional_tracking', text='Positional')
    col.prop(settings, 'use_absolute_tracking', text='Absolute')
    layout.prop(context.scene, 'vr_actions_enable', text='Actions')


class FRELLED_OT_vr_controls(bpy.types.Operator):
    bl_idname = 'frelled.vr_controls'
    bl_label = 'VR Scene Inspection'
    bl_description = 'Open Blender\'s VR controls. Configure a compatible headset and OpenXR runtime before starting a session'
    bl_options = {'INTERNAL'}

    section: EnumProperty(name='Controls', items=(
        ('SESSION', 'Session and view', 'Start or stop VR and adjust its view'),
        ('LANDMARKS', 'Landmarks', 'Choose the starting position and scale'),
        ('ACTIONS', 'Action maps', 'Configure controller actions'),
        ('FEEDBACK', 'Viewport feedback', 'Show VR feedback in the desktop view'),
        ('SCOUTING', 'Location scouting', 'Use Blender\'s VR capture controls'),
    ))

    @classmethod
    def poll(cls, context):
        return ViewerPanel.poll(context) and context.area and context.area.type == 'VIEW_3D'

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=460)

    def execute(self, context):
        return {'FINISHED'}

    def draw(self, context):
        layout = self.layout
        layout.label(text='VR Scene Inspection')
        if _vr_error:
            from .project_management import panel_lines
            panel_lines(layout, context, _vr_error)
            return
        if not bpy.app.build_options.xr_openxr:
            layout.label(text='This Blender build has no OpenXR support.', icon='INFO')
            return
        from viewport_vr_preview import gui
        layout.prop(self, 'section', text='')
        names = {
            'SESSION': ('session', 'session_view'),
            'LANDMARKS': ('landmarks',),
            'ACTIONS': ('actionmaps',),
            'FEEDBACK': ('viewport_feedback',),
            'SCOUTING': ('location_scouting_captures', 'location_scouting_viewfinder',
                         'location_scouting_viewfinder_passepartout'),
        }
        for name in names[self.section]:
            cls = getattr(gui, 'VIEW3D_PT_vr_' + name)
            box = layout.box()
            title = box.row()
            title.label(text=cls.bl_label)
            if name == 'session':
                draw_vr_session(box.column(), context)
                continue
            header = cls.__dict__.get('draw_header')
            if header:
                header(SimpleNamespace(layout=title), context)
            # Draw the bundled add-on itself, so its controls and behaviour stay standard.
            # Keep header toggles outside a body the native draw may disable.
            cls.draw(SimpleNamespace(layout=box.column()), context)


class FRELLED_PT_recreation(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'I Should Be Working'
    bl_order = 11

    def draw(self, context):
        layout = self.layout
        panel_help.heading(layout, 'VR and flight controls', 'recreation')
        layout.operator('frelled.vr_controls', text='Start VR server', icon='VIEW_CAMERA')
        layout.separator()
        layout.operator('frelled.flight', icon='ORIENTATION_VIEW')
        layout.prop(context.scene.frelled_recreation, 'throttle', slider=True)
        from .project_management import panel_lines
        panel_lines(layout, context, 'Mid throttle: cross the cube in 5 seconds.')
        for line in ('Press a direction key to cruise and use the mouse to steer.',
                     'W / A / S / D : forwards, left, backwards, right.',
                     'Q / E : down / up. +/- (or wheel) to adjust throttle.',
                     'Space : stop movement but stay in flight mode.',
                     'Left click / Enter : finish. Esc / right click : cancel.'):
            panel_lines(layout, context, line)


CLASSES = (FRELLED_RecreationSettings, FRELLED_OT_flight, FRELLED_OT_vr_session,
           FRELLED_OT_vr_controls, FRELLED_PT_recreation)


def register():
    bpy.types.Scene.frelled_recreation = PointerProperty(type=FRELLED_RecreationSettings)
    bpy.app.handlers.load_pre.append(before_load)
    enable_vr()


def unregister():
    global _enabled_vr
    before_load(None)
    if before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(before_load)
    del bpy.types.Scene.frelled_recreation
    if _enabled_vr:
        addon_utils.disable(VR_ADDON, default_set=False)
        _enabled_vr = False
