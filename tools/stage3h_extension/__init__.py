"""Experimental installed-viewer lifecycle wrapper, without release launchers."""
import sys
import bpy
from bpy.app.handlers import persistent


def activate():
    from . import viewer
    if not viewer._registered:
        viewer.register()
    return None


@persistent
def before_load(_):
    # Register RNA before Blender reads saved properties. Extension register()
    # itself runs with scene data restricted, unlike the source startup script.
    if bpy.app.timers.is_registered(activate):
        bpy.app.timers.unregister(activate)
    activate()


def register():
    previous = sys.modules.get('viewer')
    if previous is not None and getattr(previous, '_registered', False):
        raise RuntimeError('Close the source viewer before enabling the installed prototype.')
    from . import viewer
    if before_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(before_load)
    if not bpy.app.timers.is_registered(activate):
        bpy.app.timers.register(activate, first_interval=0., persistent=True)


def unregister():
    if bpy.app.timers.is_registered(activate):
        bpy.app.timers.unregister(activate)
    if before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(before_load)
    from . import viewer
    viewer.unregister()
