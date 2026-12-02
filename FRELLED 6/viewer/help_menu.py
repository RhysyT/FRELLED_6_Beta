"""FRELLED Help entries for the ordinary source launcher."""
import bpy

from . import runtime, runtime_locations

MANUAL_URL = 'https://RhysyT.github.io/FRELLED_6_Beta/'
ISSUES_URL = 'https://github.com/RhysyT/FRELLED_6_Beta/issues'
_registered = False


def manual_url():
    local = runtime_locations.resource('docs', 'HTML_manual', 'index.html')
    return local.as_uri() if local.is_file() else MANUAL_URL


def open_layout():
    if bpy.context.scene.get('frelled_viewer'):
        runtime.setup()
    else:
        bpy.ops.wm.open_mainfile('INVOKE_DEFAULT',
            filepath=str(runtime_locations.resource('FRELLED_v6.0.0_dev.blend')),
            display_file_selector=False, use_scripts=True)
    return None


class FRELLED_OT_source_manual(bpy.types.Operator):
    bl_idname = 'frelled.source_manual'
    bl_label = 'FRELLED manual'
    bl_description = 'Access the complete FRELLED menu.'

    def execute(self, context):
        return bpy.ops.wm.url_open(url=manual_url())


class FRELLED_OT_source_issue(bpy.types.Operator):
    bl_idname = 'frelled.source_issue'
    bl_label = 'Report a FRELLED issue'
    bl_description = 'Report possible bugs and request new features here. General venting also accepted.'

    def execute(self, context):
        return bpy.ops.wm.url_open(url=ISSUES_URL)


class FRELLED_OT_source_interface(bpy.types.Operator):
    bl_idname = 'frelled.source_interface'
    bl_label = 'Open FRELLED interface'
    bl_description = 'Open the FRELLED layout for exploring astronomical FITS cubes (useful in invoking FRELLED in standard Blender windows).'

    def execute(self, context):
        if not bpy.app.timers.is_registered(open_layout):
            bpy.app.timers.register(open_layout, first_interval=.1)
        return {'FINISHED'}


CLASSES = (FRELLED_OT_source_manual, FRELLED_OT_source_issue, FRELLED_OT_source_interface)


def draw_help(self, context):
    layout = self.layout
    layout.label(text='FRELLED')
    layout.operator('frelled.source_manual', icon='HELP')
    layout.operator('frelled.source_issue', icon='URL')
    layout.operator('frelled.source_interface')
    layout.separator()
    layout.label(text='Blender')


def register():
    global _registered
    # The installed entry point owns its menu before viewer activation/setup.
    if _registered or __package__.startswith('bl_ext.'):
        return
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.TOPBAR_MT_help.prepend(draw_help)
    _registered = True


def unregister():
    global _registered
    if bpy.app.timers.is_registered(open_layout):
        bpy.app.timers.unregister(open_layout)
    if not _registered:
        return
    bpy.types.TOPBAR_MT_help.remove(draw_help)
    for cls in reversed(CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
    _registered = False
