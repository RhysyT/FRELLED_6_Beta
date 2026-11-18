"""Rollback resources created during one synchronous viewer activation."""
import sys

import bpy


class Transaction:
    def __init__(self, package):
        self.package = package
        self.undos = []
        self.errors = []
        self.handlers = [(value, tuple(value)) for name in dir(bpy.app.handlers)
                         if isinstance(value := getattr(bpy.app.handlers, name), list)]
        self.owners = (bpy.types.Scene, bpy.types.WindowManager, bpy.types.Camera,
                       bpy.types.Object, bpy.types.Screen)
        self.properties = {owner: {p.identifier for p in owner.bl_rna.properties}
                           for owner in self.owners}
        # Panel filtering re-registers native classes. Keep every original before
        # any can be removed, including classes not yet reached by a failed loop.
        self.panels = [getattr(bpy.types, name) for name in dir(bpy.types)
                       if isinstance(getattr(bpy.types, name), type)
                       and issubclass(getattr(bpy.types, name), bpy.types.Panel)
                       and getattr(getattr(bpy.types, name), 'is_registered', False)]
        by_id = {getattr(cls, 'bl_idname', '') or cls.__name__: cls for cls in self.panels}
        def depth(cls):
            parent = by_id.get(getattr(cls, 'bl_parent_id', ''))
            return 1 + depth(parent) if parent else 0
        self.panels.sort(key=depth)
        self.polls = {cls: cls.__dict__.get('poll') for cls in self.panels}
        self.menu_draw = bpy.types.TOPBAR_MT_file.draw
        config = bpy.context.window_manager.keyconfigs.addon
        self.keymaps = config.keymaps if config else ()
        self.items = {km.as_pointer(): {item.as_pointer() for item in km.keymap_items}
                      for km in self.keymaps}

    def step(self, start, stop):
        # Include the failing step: it may already own resources.
        self.undos.append(stop)
        return start()

    def module(self, module):
        return self.step(module.register, module.unregister)

    def attempt(self, action):
        try:
            action()
        except Exception as exc:
            self.errors.append(type(exc).__name__ + ': ' + str(exc))

    def rollback(self):
        for stop in reversed(self.undos):
            self.attempt(stop)
        # Continue resource cleanup even if a module's partial teardown raises.
        # Such a failure still blocks in-process retry: opaque resources (e.g.
        # GPU draw handles) cannot be proved absent by an RNA inventory.
        for handlers, before in self.handlers:
            handlers[:] = before
        for owner, before in self.properties.items():
            for prop in list(owner.bl_rna.properties):
                if prop.identifier.startswith('frelled') and prop.identifier not in before:
                    self.attempt(lambda o=owner, n=prop.identifier: delattr(o, n))
        for module in list(sys.modules.values()):
            if not getattr(module, '__name__', '').startswith(self.package + '.'):
                continue
            for value in list(vars(module).values()):
                if callable(value) and getattr(value, '__module__', '').startswith(self.package):
                    if bpy.app.timers.is_registered(value):
                        self.attempt(lambda v=value: bpy.app.timers.unregister(v))
            # Internal register() functions may own classes outside CLASSES.
            for value in reversed(list(vars(module).values())):
                if (isinstance(value, type) and value.__module__.startswith(self.package)
                        and getattr(value, 'is_registered', False)):
                    self.attempt(lambda v=value: bpy.utils.unregister_class(v))
        for km in self.keymaps:
            before = self.items.get(km.as_pointer(), set())
            for item in list(km.keymap_items):
                if item.as_pointer() not in before:
                    self.attempt(lambda k=km, i=item: k.keymap_items.remove(i))
        bpy.types.TOPBAR_MT_file.draw = self.menu_draw
        changed = [cls for cls in self.panels
                   if not cls.is_registered or cls.__dict__.get('poll') is not self.polls[cls]]
        for cls in reversed(changed):
            if cls.is_registered:
                self.attempt(lambda c=cls: bpy.utils.unregister_class(c))
        for cls in changed:
            original = self.polls[cls]
            if original is None:
                if 'poll' in cls.__dict__:
                    del cls.poll
            else:
                cls.poll = original
            self.attempt(lambda c=cls: bpy.utils.register_class(c))
        return self.errors
