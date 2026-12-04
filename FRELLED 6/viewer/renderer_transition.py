"""Keep renderer-menu transitions isolated until the new viewport is ready."""
import time
import bpy
from bpy.app.handlers import persistent

_active = None


def busy():
    return _active is not None


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def drawn():
    try:
        _drawn()
    except Exception as exc:
        if _active is not None:
            _active._failed = True
        print('FRELLED renderer transition:', str(exc), flush=True)


def _drawn():
    active = _active
    context = bpy.context
    if active is None or active._failed or active._phase != 'waiting' or context.scene != active._scene:
        return
    from . import direct_gpu
    if context.scene.frelled_encoding.renderer == 'GPU':
        if direct_gpu._pending_fallbacks.get(context.scene.as_pointer()):
            active._failed = True
            return
        ob, _, reason = direct_gpu.eligible(context.scene)
        if reason == 'Preparing FITS display uses Eevee':
            return
        if not reason and ob.visible_get(view_layer=context.view_layer, viewport=context.space_data):
            sources = direct_gpu.projection_objects(context.scene)
            if any(direct_gpu.entry_key(context, source) not in direct_gpu._entries for _, source in sources):
                return
            if not direct_gpu.status(context.scene).startswith('Direct GPU'):
                return
    active._drawn.add((context.window.as_pointer(), context.area.as_pointer(), context.region.as_pointer()))


class Transition:
    @classmethod
    def poll(cls, context):
        from . import operations
        return bool(context.scene and context.scene.get('frelled_viewer')
                    and hasattr(context.scene, 'frelled_encoding') and not operations.busy())

    def start_transition(self, context, *, renderer=None, method=None, approximate_colour=False, force=False):
        global _active
        from . import operations
        if operations.busy():
            self.report({'WARNING'}, 'Another FRELLED operation is still running')
            return {'CANCELLED'}
        self._scene = context.scene
        self._target = (renderer, method, approximate_colour)
        if bpy.app.background or context.window is None:
            self._apply_transition()
            return {'FINISHED'}
        if (not force and not approximate_colour and (renderer is None or renderer == context.scene.frelled_encoding.renderer)
                and (method is None or method == context.scene.frelled.intensity_shading)):
            return {'FINISHED'}
        self._window, self._wm = context.window, context.window_manager
        self._phase, self._failed, self._done = 'painting', False, False
        self._completion, self._ready_since = 'FINISHED', None
        self._drawn = set()
        self._previous_message = operations.message
        operations.message = 'Changing intensity shading...' if method is not None else 'Switching renderer...'
        self._timer = self._handle = None
        self._cursor = False
        _active = self
        try:
            self._timer = self._wm.event_timer_add(.05, window=self._window)
            self._handle = bpy.types.SpaceView3D.draw_handler_add(drawn, (), 'WINDOW', 'POST_PIXEL')
            self._window.cursor_modal_set('WAIT')
            self._cursor = True
            self._wm.modal_handler_add(self)
            redraw()
        except Exception:
            self._finish_transition('CANCELLED')
            raise
        return {'RUNNING_MODAL'}

    def _apply_transition(self):
        renderer, method, approximate = self._target
        if approximate:
            self._scene['frelled_gpu_approximate_colour'] = True
        if renderer is not None:
            self._scene.frelled_encoding.renderer = renderer
        if method is not None:
            if self._scene.frelled.velocity_enabled and method != self._scene.frelled.intensity_shading:
                self._scene.frelled.velocity_enabled = False
            self._scene.frelled.intensity_shading = method

    def _finish_transition(self, result='FINISHED'):
        global _active
        if self._done:
            return {self._completion}
        self._done = True
        self._completion = result
        cleanups = []
        if self._handle is not None:
            cleanups.append(lambda: bpy.types.SpaceView3D.draw_handler_remove(self._handle, 'WINDOW'))
        if self._timer is not None:
            cleanups.append(lambda: self._wm.event_timer_remove(self._timer))
        if self._cursor:
            cleanups.append(lambda: self._window.cursor_modal_restore())
        for cleanup in cleanups:
            try:
                cleanup()
            except (ReferenceError, RuntimeError, ValueError):
                pass
        if _active == self:
            from . import operations
            _active = None
            operations.message = self._previous_message
        redraw()
        return {result}

    def modal(self, context, event):
        if self._done:
            return {self._completion}
        if event.type != 'TIMER':
            if self._phase == 'painting' and event.type in {'ESC', 'RIGHTMOUSE'}:
                return self._finish_transition('CANCELLED')
            return {'PASS_THROUGH'} if event.type.startswith('TIMER') else {'RUNNING_MODAL'}
        try:
            if self._phase == 'painting':
                # The old renderer can safely paint the disabled controls before
                # changing properties releases or prepares any GPU resources.
                from . import progress
                progress.draw_window()
                self._apply_transition()
                self._phase = 'waiting'
                redraw()
                return {'RUNNING_MODAL'}
            expected = {(w.as_pointer(), a.as_pointer(), r.as_pointer())
                        for w in self._wm.windows if w == self._window and w.scene == self._scene
                        for a in w.screen.areas if a.type == 'VIEW_3D'
                        for r in a.regions if r.type == 'WINDOW'}
            if self._failed or not expected:
                return self._finish_transition()
            if expected <= self._drawn:
                # Consume queued clicks as well as events during preparation.
                if self._ready_since is None:
                    self._ready_since = time.monotonic()
                elif time.monotonic()-self._ready_since >= .1:
                    return self._finish_transition()
            redraw()
            return {'RUNNING_MODAL'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return self._finish_transition('CANCELLED')

    def cancel(self, context):
        if not getattr(self, '_done', True):
            self._finish_transition('CANCELLED')


class FRELLED_OT_renderer_guard(Transition, bpy.types.Operator):
    bl_idname = 'frelled.renderer_guard'
    bl_label = 'Switching renderer'
    bl_options = {'BLOCKING', 'INTERNAL'}

    def execute(self, context):
        return self.start_transition(context, force=True)


def guard(context):
    from . import operations
    if not bpy.app.background and context.window and not operations.busy():
        bpy.ops.frelled.renderer_guard('EXEC_DEFAULT')


@persistent
def cancel(_=None):
    if _active is not None:
        _active._finish_transition('CANCELLED')


def register():
    if cancel not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(cancel)


def unregister():
    cancel()
    if cancel in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(cancel)
