"""M33-only viewport projection switching. Run from Text Editor or launcher.

No imports outside Blender. No preferences are changed. Rerunning replaces
the prior timer rather than stacking operators. F3: M33 Start/Stop Switching.
"""
import bpy
import time
from mathutils import Vector

KEY = '_m33_material_test_switcher'
MENU_KEY = KEY + '_menu'
NAMES = ('M33_XY', 'M33_XZ', 'M33_ZY')

def choose_projection(direction, current=None):
    scores = {'M33_XY': abs(direction[2]), 'M33_XZ': abs(direction[1]), 'M33_ZY': abs(direction[0])}
    best = max(scores, key=scores.get)
    if current in scores and scores[best] < scores[current] * 1.06:
        return current
    return best

def apply_projection(scene, name):
    for candidate in NAMES:
        collection = bpy.data.collections.get(candidate)
        if collection:
            hidden = candidate != name
            if collection.hide_viewport != hidden:
                collection.hide_viewport = hidden
            if collection.hide_render != hidden:
                collection.hide_render = hidden
    if scene.get('m33_projection') != name:
        scene['m33_projection'] = name

class M33_OT_switch(bpy.types.Operator):
    bl_idname = 'view3d.m33_start_switching'
    bl_label = 'M33 Start Switching'
    _timer = None

    def execute(self, context):
        previous = bpy.app.driver_namespace.get(KEY)
        if previous:
            previous['active'] = False
        self._state = {'active': True}
        bpy.app.driver_namespace[KEY] = self._state
        self._window = context.window
        self._scene = context.scene
        self._last_update = 0.0
        self._timer = context.window_manager.event_timer_add(0.15, window=self._window)
        context.window_manager.modal_handler_add(self)
        print('M33 collection switching started (one projection, no reversed copies).')
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if not self._state['active'] or context.scene != self._scene:
            self.cancel(context)
            return {'CANCELLED'}
        # Event has no timer member in Blender 5.2. Throttle TIMER events by
        # elapsed time so other operators' timers cannot multiply our work.
        now = time.monotonic()
        if event.type == 'TIMER' and now-self._last_update >= 0.14:
            self._last_update = now
            areas = [a for a in self._window.screen.areas if a.type == 'VIEW_3D']
            if areas:
                area = max(areas, key=lambda a: a.width * a.height)
                region = area.spaces.active.region_3d
                if region:
                    direction = region.view_rotation @ Vector((0, 0, 1))
                    name = choose_projection(direction, self._scene.get('m33_projection'))
                    apply_projection(self._scene, name)
        return {'PASS_THROUGH'}

    def cancel(self, context):
        self._state['active'] = False
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None

class M33_OT_stop(bpy.types.Operator):
    bl_idname = 'view3d.m33_stop_switching'
    bl_label = 'M33 Stop Switching'

    def execute(self, context):
        state = bpy.app.driver_namespace.get(KEY)
        if state:
            state['active'] = False
        return {'FINISHED'}

def draw_switching_menu(self, context):
    if context.scene and context.scene.get('m33_material_test'):
        self.layout.separator()
        self.layout.operator('view3d.m33_start_switching')
        self.layout.operator('view3d.m33_stop_switching')


def start():
    if bpy.app.background:
        return None
    if not bpy.context.window or not bpy.context.scene.get('m33_material_test'):
        return None
    bpy.ops.view3d.m33_start_switching()
    return None

if __name__ == '__main__':
    # F3 searches menu entries, not every registered operator. Keep a reference
    # to the old callback so rerunning this text does not duplicate the entries.
    previous_menu = bpy.app.driver_namespace.get(MENU_KEY)
    if previous_menu:
        bpy.types.VIEW3D_MT_view.remove(previous_menu)
    previous = bpy.app.driver_namespace.get(KEY)
    if previous:
        previous['active'] = False
    for cls in (M33_OT_switch, M33_OT_stop):
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_MT_view.append(draw_switching_menu)
    bpy.app.driver_namespace[MENU_KEY] = draw_switching_menu
    if not bpy.app.background:
        bpy.app.timers.register(start, first_interval=0.5)
