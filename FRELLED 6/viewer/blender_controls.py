"""Developer controls are session-only and shared by all viewer windows."""
import bpy
from bpy.props import BoolProperty, PointerProperty, StringProperty
from . import diagnostics, panel_help
from .ui import ViewerPanel

standard_tools = False
live_updates = True
view_updates = True


def set_tools(value):
    global standard_tools
    standard_tools = bool(value)
    for window in bpy.context.window_manager.windows:
        if not window.scene.get('frelled_viewer'):
            continue
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.show_region_header = standard_tools
                space.show_region_tool_header = standard_tools
                if standard_tools:
                    space.show_region_toolbar = True
                area.tag_redraw()


def set_updates(name, value):
    globals()[name] = bool(value)
    if value:
        from . import runtime
        runtime._live_ranges.clear()
        runtime._view_states.clear()


def set_logging(value):
    diagnostics.set_logging(value)


class FRELLED_BlenderControls(bpy.types.PropertyGroup):
    standard_tools: BoolProperty(name='Standard Blender tools', options={'SKIP_SAVE'},
        description='Show Blender\'s standard tool shelves, header and tool settings',
        get=lambda s: standard_tools, set=lambda s, v: set_tools(v))
    live_updates: BoolProperty(name='Live display updates', default=True, options={'SKIP_SAVE'},
        description='Run background updates for appearance, regions, maps, particles and cursor tracking',
        get=lambda s: live_updates, set=lambda s, v: set_updates('live_updates', v))
    view_updates: BoolProperty(name='View and projection updates', default=True, options={'SKIP_SAVE'},
        description='Update axes and switch FITS projections automatically when the view changes',
        get=lambda s: view_updates, set=lambda s, v: set_updates('view_updates', v))
    verbose: BoolProperty(name='Verbose mode', options={'SKIP_SAVE'},
        description='Print newly generated routine FITS header warnings and Blender redraw warnings in the console',
        get=lambda s: diagnostics.verbose, set=lambda s, v: setattr(diagnostics, 'verbose', bool(v)))
    logging: BoolProperty(name='Save console log', options={'SKIP_SAVE'},
        description='Append console messages to the specified file. An empty location uses a dated file in "Jobs/Logs"',
        get=lambda s: diagnostics.logging_enabled(), set=lambda s, v: set_logging(v))
    log_path: StringProperty(name='Log file location', subtype='FILE_PATH', options={'SKIP_SAVE'},
        description='Choose a log filename. Leave empty to use the session start date and time in "Jobs/Logs"',
        get=lambda s: diagnostics.log_path, set=lambda s, v: diagnostics.set_path(v))


class FRELLED_PT_blender_controls(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Blender controls'
    bl_order = 10

    def draw(self, context):
        p, layout = context.window_manager.frelled_blender, self.layout
        panel_help.heading(layout, 'Developer and diagnostic options', 'blender_controls')
        layout.prop(p, 'standard_tools')
        layout.prop(p, 'live_updates')
        layout.prop(p, 'view_updates')
        layout.prop(p, 'verbose')
        layout.prop(p, 'logging')
        layout.prop(p, 'log_path', text='', placeholder='Specify log file location')
        box = layout.box()
        box.label(text='Warning and error messages')
        if diagnostics.last_message:
            from .project_management import panel_lines
            panel_lines(box, context, diagnostics.last_message, inset=35)
        else:
            box.label(text='')


CLASSES = (FRELLED_BlenderControls, FRELLED_PT_blender_controls)


def register():
    bpy.types.WindowManager.frelled_blender = PointerProperty(type=FRELLED_BlenderControls)
    diagnostics.start()
    if not bpy.app.background:
        bpy.app.timers.register(diagnostics.redraw, first_interval=.2, persistent=True)


def unregister():
    set_tools(False)
    diagnostics.stop()
    if bpy.app.timers.is_registered(diagnostics.redraw):
        bpy.app.timers.unregister(diagnostics.redraw)
    del bpy.types.WindowManager.frelled_blender
