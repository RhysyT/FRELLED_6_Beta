"""Formatted, draggable data limits backed by the existing saved float values."""
import math

import bpy
from bpy.props import StringProperty


def format_value(value):
    if value and (abs(value) < 1e-5 or abs(value) > 1e5):
        mantissa, exponent = f'{value:.6E}'.split('E')
        return mantissa.rstrip('0').rstrip('.') + 'E' + str(int(exponent))
    return f'{value:.6f}'.rstrip('0').rstrip('.') if value else '0'


def target(scene, uid):
    if not uid:
        return scene.frelled
    return next((c for c in scene.frelled_particles.components if c.uid == uid), None)


def apply(scene, owner, key, value):
    if not math.isfinite(value):
        raise ValueError('Enter a finite data value.')
    info = owner.id_properties_ui(key).as_dict()
    owner[key] = min(info.get('max', float('inf')), max(info.get('min', -float('inf')), value))
    if owner == scene.frelled:
        from . import geometry
        geometry.set_appearance(scene)
    else:
        from . import particle_runtime
        particle_runtime.update(owner)
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def draw(layout, owner, key):
    uid = ''
    if owner != owner.id_data.frelled:
        from . import particle_runtime
        uid = particle_runtime.key(owner)[1]
    op = layout.operator('frelled.display_value', text=format_value(float(owner[key])))
    op.key, op.uid = key, uid


class FRELLED_OT_display_value(bpy.types.Operator):
    bl_idname = 'frelled.display_value'
    bl_label = 'Display range'
    bl_options = {'UNDO', 'INTERNAL'}

    key: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    uid: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    value: StringProperty(name='Data value', description='Enter a data value. Scientific notation such as 1E-6 is accepted.')

    @classmethod
    def description(cls, context, properties):
        owner = target(context.scene, properties.uid)
        if owner is None or properties.key not in owner:
            return 'Adjust the display range.'
        return owner.id_properties_ui(properties.key).as_dict().get('description', '') + ' Drag to adjust. Click to type a value.'

    def invoke(self, context, event):
        owner = target(context.scene, self.uid)
        if owner is None or self.key not in owner:
            return {'CANCELLED'}
        self._initial = float(owner[self.key])
        self.value = repr(self._initial)
        self._x = self._last_x = event.mouse_x
        self._dragged = False
        info = owner.id_properties_ui(self.key).as_dict()
        self._low, self._high = info.get('soft_min', 0.), info.get('soft_max', 1.)
        self._current = self._initial
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        owner = target(context.scene, self.uid)
        if owner is None or self.key not in owner:
            return {'CANCELLED'}
        if event.type in {'ESC', 'RIGHTMOUSE'}:
            apply(context.scene, owner, self.key, self._initial)
            return {'CANCELLED'}
        if event.type == 'MOUSEMOVE':
            if abs(event.mouse_x - self._x) > 3:
                self._dragged = True
            if self._dragged:
                delta = event.mouse_x - self._last_x
                span = self._high - self._low
                self._current = min(self._high, max(self._low,
                    self._current + delta * span / (1000. if event.shift else 200.)))
                apply(context.scene, owner, self.key, self._current)
            self._last_x = event.mouse_x
        if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
            if self._dragged:
                return {'FINISHED'}
            bpy.ops.frelled.display_value_edit('INVOKE_DEFAULT', key=self.key,
                                              uid=self.uid, value=self.value)
            return {'CANCELLED'}
        return {'RUNNING_MODAL'}

    def draw(self, context):
        self.layout.prop(self, 'value', text='')

    def execute(self, context):
        owner = target(context.scene, self.uid)
        if owner is None or self.key not in owner:
            return {'CANCELLED'}
        try:
            apply(context.scene, owner, self.key, float(self.value))
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_display_value_edit(bpy.types.Operator):
    bl_idname = 'frelled.display_value_edit'
    bl_label = 'Display range'
    bl_options = {'UNDO', 'INTERNAL'}

    key: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    uid: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    value: StringProperty(name='Data value', description='Enter a data value. Scientific notation such as 1E-6 is accepted.')

    draw = FRELLED_OT_display_value.draw
    execute = FRELLED_OT_display_value.execute

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=260)
