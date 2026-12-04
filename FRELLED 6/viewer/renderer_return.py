"""Offer an explicit return after a temporary half/shading/VR Eevee choice."""
import time
import uuid
import bpy
from bpy.app.handlers import persistent

KEY = 'frelled_gpu_return'
_requests = {}
_watching = {}
_timers = set()


def clear(scene):
    scene.pop(KEY, None)
    _requests.pop(scene.as_pointer(), None)
    _watching.pop(scene.as_pointer(), None)


def available(scene):
    from . import direct_gpu, modes, volumes
    pending = scene.get(KEY)
    return bool(pending and scene.get('frelled_viewer') and scene.frelled_encoding.renderer == 'EEVEE'
        and modes.current(scene) == '3D' and not direct_gpu.settings_reason(scene)
        and sum(bool(v['visible']) for v in volumes.entries(scene)) <= 1
        and (not direct_gpu.colour_reason(scene) or pending.get('approximate', False)))


def schedule(callback, interval=.1):
    def run():
        try:
            delay = callback()
        except ReferenceError:
            live = {s.as_pointer():(s.get(KEY) or {}).get('token') for s in bpy.data.scenes}
            for cache in (_requests, _watching):
                for pointer, token in list(cache.items()):
                    if live.get(pointer) != token:
                        cache.pop(pointer, None)
            delay = None
        if delay is None:
            _timers.discard(run)
        return delay
    _timers.add(run)
    bpy.app.timers.register(run, first_interval=interval)


def remember(scene, reason, approximate=False):
    scene[KEY] = dict(reason=reason, approximate=bool(approximate), token=uuid.uuid4().hex)
    if reason == 'vr':
        watch_vr(scene)


def request(scene, interval=.1):
    """Queue outside RNA callbacks. Other blockers leave the return intent intact."""
    if not available(scene) or scene.as_pointer() in _requests:
        return
    pointer = scene.as_pointer()
    request_id = scene[KEY]['token']
    _requests[pointer] = request_id
    def prompt():
        from . import direct_gpu, operations
        if _requests.get(pointer) != request_id:
            return None
        if not available(scene):
            _requests.pop(pointer, None)
            return None
        if operations.busy():
            return .1
        views = direct_gpu.scene_views(scene)
        if not views:
            _requests.pop(pointer, None)
            return None
        window, area = views[0]
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            bpy.ops.frelled.restore_gpu('INVOKE_DEFAULT', request_id=request_id)
        return None
    schedule(prompt, interval)


def matches(scene, request_id):
    pending = scene.get(KEY)
    return bool(pending and pending.get('token') == request_id
        and _requests.get(scene.as_pointer()) == request_id)


def valid(scene, request_id):
    return matches(scene, request_id) and available(scene)


def watch_vr(scene):
    """Also notice sessions ended by the native XR control or server disconnect."""
    pointer = scene.as_pointer()
    token = scene[KEY]['token']
    if _watching.get(pointer) == token:
        return
    _watching[pointer] = token
    from . import vr_view
    seen = [vr_view.running()]
    deadline = time.monotonic()+20
    def poll():
        from . import vr_view
        if _watching.get(pointer) != token:
            return None
        if not scene.get(KEY) or scene[KEY].get('token') != token:
            _watching.pop(pointer, None)
            return None
        if vr_view.running():
            seen[0] = True
            return .25
        if not seen[0] and time.monotonic() < deadline:
            return .1
        _watching.pop(pointer, None)
        request(scene)
        return None
    schedule(poll)


@persistent
def reset(_=None):
    for timer in list(_timers):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    _timers.clear()
    _requests.clear()
    _watching.clear()


def register():
    reset()
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        handlers.append(reset)


def unregister():
    reset()
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if reset in handlers:
            handlers.remove(reset)
