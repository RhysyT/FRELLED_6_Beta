"""Fault injection against the installed viewer, without loading science data."""
import importlib
import json
import os
from pathlib import Path
import sys
import traceback

import addon_utils
import bpy

JOB = Path(os.environ['FRELLED_H_JOB'])
MODULE = 'bl_ext.frelled_h.frelled_stage3h'
checks = {}


def check(name, value):
    assert value, name
    checks[name] = True


def inventory(viewer):
    handlers = {name: tuple(value) for name in dir(bpy.app.handlers)
                if isinstance(value := getattr(bpy.app.handlers, name), list)}
    props = {owner.__name__: tuple(p.identifier for p in owner.bl_rna.properties)
             for owner in (bpy.types.Scene, bpy.types.Camera, bpy.types.Object,
                           bpy.types.WindowManager, bpy.types.Screen)}
    classes = {value for module in list(sys.modules.values())
               if getattr(module, '__name__', '').startswith(viewer.__name__)
               for value in vars(module).values()
               if isinstance(value, type) and value.__module__.startswith(viewer.__name__)
               and getattr(value, 'is_registered', False)}
    polls = {getattr(bpy.types, name): getattr(bpy.types, name).__dict__.get('poll')
             for name in dir(bpy.types) if isinstance(getattr(bpy.types, name), type)
             and issubclass(getattr(bpy.types, name), bpy.types.Panel)
             and getattr(getattr(bpy.types, name), 'is_registered', False)}
    config = bpy.context.window_manager.keyconfigs.addon
    items = {item.as_pointer() for km in config.keymaps for item in km.keymap_items} if config else set()
    handles = tuple(getattr(module, attribute) for module, attribute in (
        (viewer.flux_sum, '_handle'), (viewer.region_selection, '_handle'),
        (importlib.import_module(viewer.__name__+'.particle_runtime'), 'handle'),
        (importlib.import_module(viewer.__name__+'.vector_runtime'), 'handle')))
    return handlers, props, classes, bpy.types.TOPBAR_MT_file.draw, polls, items, handles


def run():
    bpy.context.preferences.use_preferences_save = False
    extension = addon_utils.enable(MODULE, default_set=False)
    viewer = extension.viewer
    if bpy.app.timers.is_registered(extension.activate):
        bpy.app.timers.unregister(extension.activate)
    if extension.before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(extension.before_load)
    baseline = inventory(viewer)
    # Main class loop, an early RNA/handler module, native panel filtering,
    # saved-file hooks, and the final activation stage.
    cases = [('class', bpy.utils, 'register_class'),
             ('early', viewer.particles, 'register'),
             ('panels', viewer, 'filter_panels'),
             ('save hooks', viewer.saving, 'register'),
             ('late', viewer.blender_controls, 'activate')]
    for name, owner, attribute in cases:
        original = getattr(owner, attribute)
        fired = False
        def fail(*args, **kwargs):
            nonlocal fired
            if fired:
                return original(*args, **kwargs)
            fired = True
            result = original(*args, **kwargs)
            raise RuntimeError('Stage3M injected ' + name)
        setattr(owner, attribute, fail)
        try:
            try:
                extension.before_load(None)
            except RuntimeError as exc:
                check(name+' failure propagated', 'Stage3M injected' in str(exc))
            else:
                raise AssertionError('Activation unexpectedly succeeded')
        finally:
            setattr(owner, attribute, original)
        check(name+' inactive', not viewer._registered)
        check(name+' resources restored', inventory(viewer) == baseline)
        check(name+' runtime timers absent', not any(bpy.app.timers.is_registered(fn)
              for fn in (viewer.runtime.setup, viewer.runtime.tick)))
        check(name+' wrapper stopped', extension.before_load not in bpy.app.handlers.load_pre
              and not bpy.app.timers.is_registered(extension.activate))
        check(name+' clean retry allowed', viewer._registration_error is None)
        extension.register()
        extension.before_load(None)
        check(name+' retry registered', viewer._registered and extension.activation_error is None)
        extension.unregister()
        check(name+' retry teardown restored', inventory(viewer) == baseline)
    # An unexpected cleanup exception must not stop remaining cleanup or permit
    # another activation in a possibly dirty process.
    original_start, original_stop = viewer.saving.register, viewer.saving.unregister
    def broken_start():
        original_start()
        raise RuntimeError('Stage3M injected cleanup case')
    def broken_stop():
        original_stop()
        raise RuntimeError('Stage3M injected cleanup failure')
    viewer.saving.register, viewer.saving.unregister = broken_start, broken_stop
    try:
        try:
            extension.before_load(None)
        except RuntimeError:
            pass
    finally:
        viewer.saving.register, viewer.saving.unregister = original_start, original_stop
    check('cleanup error leaves viewer inactive', not viewer._registered)
    check('cleanup continues after error', inventory(viewer) == baseline)
    check('cleanup error retained', 'cleanup failure' in viewer._registration_error)
    try:
        viewer.register()
    except RuntimeError as exc:
        check('dirty process refuses retry', 'Restart Blender' in str(exc))
    else:
        raise AssertionError('Dirty activation retry was allowed')


try:
    run()
    result = dict(passed=True, checks=checks)
except Exception:
    result = dict(passed=False, checks=checks, error=traceback.format_exc())
name = 'recovery' if bpy.app.background else 'recovery-gui'
(JOB/(name+'.json')).write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
if not result['passed']:
    raise RuntimeError(result['error'])
if not bpy.app.background:
    bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.5)
