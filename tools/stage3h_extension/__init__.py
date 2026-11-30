"""Experimental installed-viewer lifecycle wrapper, without release launchers."""
import sys
import os
from pathlib import Path
import bpy
from bpy.app.handlers import persistent

activation_error = None
direct_install = False


def activate():
    global activation_error
    from . import viewer
    try:
        if not viewer._registered:
            viewer.register()
    except Exception as exc:
        activation_error = str(exc)
        if before_load in bpy.app.handlers.load_pre:
            bpy.app.handlers.load_pre.remove(before_load)
        print('FRELLED: activation failed: ' + activation_error, flush=True)
        raise
    activation_error = None
    return None


@persistent
def before_load(_):
    # Register RNA before Blender reads saved properties. Extension register()
    # itself runs with scene data restricted, unlike the source startup script.
    if bpy.app.timers.is_registered(activate):
        bpy.app.timers.unregister(activate)
    activate()


def register():
    global activation_error, direct_install
    previous = sys.modules.get('viewer')
    if previous is not None and getattr(previous, '_registered', False):
        raise RuntimeError('Close the source viewer before enabling the installed prototype.')
    direct_install = (os.environ.get('FRELLED_EXTENSION_MODULE') != __package__
                      and Path(__file__).with_name('extension_entry.py').is_file())
    if direct_install:
        from . import extension_entry
        extension_entry.register()
        return
    from . import viewer
    activation_error = None
    if before_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(before_load)
    if not bpy.app.timers.is_registered(activate):
        bpy.app.timers.register(activate, first_interval=0., persistent=True)


def unregister():
    if direct_install:
        from . import extension_entry
        extension_entry.unregister()
        return
    if bpy.app.timers.is_registered(activate):
        bpy.app.timers.unregister(activate)
    if before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(before_load)
    from . import viewer
    viewer.unregister()
