"""Viewer-saved developer controls and session diagnostic resources."""
import bpy
from bpy.props import BoolProperty, PointerProperty, StringProperty
from . import diagnostics, panel_help
from .ui import ViewerPanel

standard_tools = False
live_updates = True
view_updates = True
_applied_standard_tools = False
_restoring = False
STATE_KEY = 'frelled_blender_controls'


def set_tools(value):
    global standard_tools
    standard_tools = bool(value)
    store()
    if bpy.app.background:
        apply_tools()
    elif not bpy.app.timers.is_registered(apply_tools):
        # Never remove UI regions while Blender still owns the clicked button.
        bpy.app.timers.register(apply_tools, first_interval=.05)


def apply_tools():
    global _applied_standard_tools
    _applied_standard_tools = standard_tools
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
    store()
    if value:
        from . import runtime
        runtime._live_ranges.clear()
        runtime._view_states.clear()


def set_logging(value):
    change_logging(value)
    store()


def change_logging(value):
    try:
        return diagnostics.set_logging(value)
    except Exception as exc:
        # The viewer must remain usable even if diagnostic activation itself
        # fails unexpectedly, before diagnostics can report its own failure.
        diagnostics.close_log()
        diagnostics.report_error('Error restoring diagnostic log: ' + str(exc))
        return False


def set_verbose(value):
    diagnostics.verbose = bool(value)
    store()


def set_path(value):
    diagnostics.set_path(value)
    store()


def snapshot():
    return dict(standard_tools=standard_tools, live_updates=live_updates,
                view_updates=view_updates, verbose=diagnostics.verbose,
                logging=diagnostics.logging_enabled(), log_path=diagnostics.log_path)


@bpy.app.handlers.persistent
def store(_=None):
    if not _restoring:
        for scene in bpy.data.scenes:
            if scene.get('frelled_viewer'):
                scene[STATE_KEY] = snapshot()


@bpy.app.handlers.persistent
def restore(_=None):
    global standard_tools, live_updates, view_updates, _restoring
    scene = bpy.context.scene
    if scene is None or not scene.get('frelled_viewer'):
        scene = next((s for s in bpy.data.scenes if s.get('frelled_viewer')), None)
    saved = scene.get(STATE_KEY, {}) if scene else {}
    _restoring = True
    try:
        change_logging(False)
        diagnostics.verbose = bool(saved.get('verbose', False))
        diagnostics.log_path = str(saved.get('log_path', ''))
        live_updates = bool(saved.get('live_updates', True))
        view_updates = bool(saved.get('view_updates', True))
        set_tools(saved.get('standard_tools', False))
        if saved.get('logging', False):
            change_logging(True)
        from . import runtime
        runtime._live_ranges.clear()
        runtime._view_states.clear()
    finally:
        _restoring = False


class FRELLED_OT_toggle_blender_tools(bpy.types.Operator):
    bl_idname = 'frelled.toggle_blender_tools'
    bl_label = 'Standard Blender tools'
    bl_description = 'Show Blender\'s standard tool shelves, header and tool settings'
    bl_options = {'INTERNAL'}

    def execute(self, context):
        # Operator buttons commit on release, avoiding checkbox drag-toggle's
        # reference to a button in a region that this action replaces.
        set_tools(not standard_tools)
        return {'FINISHED'}


class FRELLED_BlenderControls(bpy.types.PropertyGroup):
    # These WindowManager properties proxy the live resources. The explicit
    # Scene snapshot below is the durable per-viewer representation.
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
        get=lambda s: diagnostics.verbose, set=lambda s, v: set_verbose(v))
    logging: BoolProperty(name='Save console log', options={'SKIP_SAVE'},
        description='Append console messages to the specified file. An empty location uses a dated file in "Jobs/Logs"',
        get=lambda s: diagnostics.logging_enabled(), set=lambda s, v: set_logging(v))
    log_path: StringProperty(name='Log file location', subtype='FILE_PATH', options={'SKIP_SAVE'},
        description='Choose a log filename. Leave empty to use the session start date and time in "Jobs/Logs"',
        get=lambda s: diagnostics.log_path, set=lambda s, v: set_path(v))


class FRELLED_PT_blender_controls(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Blender controls'
    bl_order = 10
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p, layout = context.window_manager.frelled_blender, self.layout
        panel_help.heading(layout, 'Developer and diagnostic options', 'blender_controls')
        tools = layout.row(align=True)
        tools.alignment = 'LEFT'
        tools.operator('frelled.toggle_blender_tools', text='Standard Blender tools',
                       depress=p.standard_tools)
        updates = layout.row()
        updates.prop(p, 'live_updates')
        updates.prop(p, 'view_updates')
        diagnostics_row = layout.row()
        diagnostics_row.prop(p, 'verbose')
        diagnostics_row.prop(p, 'logging')
        layout.prop(p, 'log_path', text='', placeholder='Specify log file location')
        box = layout.box()
        box.label(text='Warning and error messages')
        if diagnostics.last_message:
            from .project_management import panel_lines
            panel_lines(box, context, diagnostics.last_message, inset=35)
        else:
            box.label(text='')


CLASSES = (FRELLED_BlenderControls, FRELLED_OT_toggle_blender_tools, FRELLED_PT_blender_controls)


def register():
    bpy.types.WindowManager.frelled_blender = PointerProperty(type=FRELLED_BlenderControls)
    bpy.app.handlers.save_pre.append(store)
    bpy.app.handlers.load_post.append(restore)


def activate():
    """Optional resources start only after essential viewer registration."""
    try:
        diagnostics.start()
    except Exception as exc:
        try:
            diagnostics.stop()
        except Exception:
            pass  # A failed optional cleanup must not interrupt registration.
        diagnostics.report_error('Error starting console diagnostics: ' + str(exc))
    restore()
    if not bpy.app.background:
        bpy.app.timers.register(diagnostics.redraw, first_interval=.2, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(apply_tools):
        bpy.app.timers.unregister(apply_tools)
    for collection, callback in ((bpy.app.handlers.save_pre, store),
                                 (bpy.app.handlers.load_post, restore)):
        if callback in collection:
            collection.remove(callback)
    diagnostics.stop()
    if bpy.app.timers.is_registered(diagnostics.redraw):
        bpy.app.timers.unregister(diagnostics.redraw)
    del bpy.types.WindowManager.frelled_blender
