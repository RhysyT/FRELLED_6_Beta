"""External authoritative source for the FRELLED development viewer."""
import bpy
from . import ui, runtime, jobs, saving, modes

_registered = False
_keymaps = []
_panel_polls = []


def filter_panels():
    # Session-only visibility filtering; other scenes retain original behaviour.
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if (isinstance(cls, type) and issubclass(cls, bpy.types.Panel)
                and getattr(cls,'bl_space_type',None) == 'VIEW_3D'
                and getattr(cls,'bl_region_type',None) == 'UI'
                and not name.startswith('FRELLED')):
            original = cls.__dict__.get('poll')
            bound = getattr(cls,'poll',None)
            def make_poll(previous):
                def scoped(klass, context):
                    if context.scene and context.scene.get('frelled_viewer'):
                        return False
                    return previous(context) if previous else True
                return scoped
            _panel_polls.append((cls, original))
            cls.poll = classmethod(make_poll(bound))


def register():
    global _registered
    if _registered:
        runtime.setup()
        return
    for cls in ui.CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.frelled = bpy.props.PointerProperty(type=ui.FRELLED_Settings)
    filter_panels()
    saving.register()
    modes.register()
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        km = config.keymaps.new(name='3D View Generic', space_type='VIEW_3D')
        item = km.keymap_items.new('frelled.toggle_panel','T','PRESS',head=True)
        _keymaps.append((km,item))
    bpy.app.handlers.load_pre.append(runtime.before_load)
    bpy.app.handlers.load_post.append(runtime.after_load)
    _registered = True
    if not bpy.app.background:
        bpy.app.timers.register(runtime.setup,first_interval=.5)


def unregister():
    global _registered
    if not _registered:
        return
    jobs.cancel_job()
    modes.unregister()
    saving.unregister()
    for callback in (runtime.setup, runtime.tick):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    for handlers, callback in ((bpy.app.handlers.load_pre,runtime.before_load),
                               (bpy.app.handlers.load_post,runtime.after_load)):
        if callback in handlers:
            handlers.remove(callback)
    for km,item in _keymaps:
        km.keymap_items.remove(item)
    _keymaps.clear()
    for cls, original in reversed(_panel_polls):
        if original is None:
            del cls.poll
        else:
            cls.poll = original
    _panel_polls.clear()
    del bpy.types.Scene.frelled
    for cls in reversed(ui.CLASSES):
        bpy.utils.unregister_class(cls)
    _registered = False
