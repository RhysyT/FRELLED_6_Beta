"""Prepare a first-run folder before opening a trusted source viewer."""
import importlib.util
import os
from pathlib import Path
import runpy
import sys
import bpy
from bpy.props import StringProperty

SOURCE = Path(os.environ['FRELLED_LAUNCH_SOURCE']).resolve()
PROFILE = Path(os.environ['FRELLED_PROFILE_DIR']).resolve()
spec = importlib.util.spec_from_file_location('_frelled_launch_profile', SOURCE / 'launch_profile.py')
profile = importlib.util.module_from_spec(spec); spec.loader.exec_module(profile)
state = dict(chooser_shown=False, opened=False)
# Observers and future setup integrations can inspect state without importing viewer.
bpy.app.driver_namespace['frelled_profile_state'] = state


def report_startup(error=None):
    if error is not None:
        state['error'] = str(error)
        print('FRELLED: startup stopped: ' + str(error), flush=True)
    bpy.app.driver_namespace['frelled_profile_state'] = state
    destination = os.environ.get('FRELLED_STARTUP_RESULT')
    if destination:
        profile.atomic_json(Path(destination), {key:state[key] for key in ('opened','error') if key in state})


def try_open(paths):
    try:
        open_viewer(paths)
    except Exception as exc:
        report_startup(exc)
        if not bpy.app.background:
            def draw(self, context):
                self.layout.label(text='FRELLED could not finish starting.')
                self.layout.label(text='Details are in the launch log. Restart Blender before retrying.')
            bpy.context.window_manager.popup_menu(draw, title='FRELLED startup failed', icon='ERROR')


def open_viewer(paths):
    profile.apply_workspace(os.environ, paths)
    module = os.environ.get('FRELLED_EXTENSION_MODULE')
    if module:
        import addon_utils
        extension = addon_utils.enable(module, default_set=False)
        if extension is None or profile.canonical(extension.__file__).parent != SOURCE:
            raise RuntimeError('The installed FRELLED extension could not be enabled from this installation.')
        # addon_utils.enable runs under Blender's restricted registration context.
        # We are outside it now. Install the viewer's load handlers before
        # open_mainfile starts its handler/timer lifecycle, rather than first
        # adding them from within that same load's pre-handler dispatch.
        extension.before_load(None)
    for cls in reversed(CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
    bpy.ops.wm.open_mainfile(filepath=os.environ['FRELLED_LAUNCH_FILE'], use_scripts=True)
    runpy.run_path(str(SOURCE / 'viewer/launch_keymap.py'))
    state['opened'] = True
    report_startup()


def directory_changed(self, context):
    region = state.get('directory_region')
    if region:
        try:
            region.tag_refresh_ui()
        except ReferenceError:
            state.pop('directory_region', None)


class FRELLED_OT_setup_working_folder(bpy.types.Operator):
    bl_idname = 'frelled.setup_working_folder'
    bl_label = 'FRELLED working folder'
    bl_description = 'Choose the folder for exported cube maps and temporary jobs'
    directory: StringProperty(name='Working folder', subtype='DIR_PATH', update=directory_changed)

    def draw(self, context):
        # The popup has its own temporary region, outside the area's regions.
        state['directory_region'] = context.region_popup
        layout = self.layout
        layout.label(text='Choose where FRELLED will store its own working files.')
        layout.prop(self, 'directory', text='')

    def invoke(self, context, event):
        state.pop('directory_region', None)
        self.directory = os.environ.get('FRELLED_WORKSPACE_SUGGESTION', str(Path.home() / 'Documents/FRELLED'))
        state['chooser_shown'] = True
        return context.window_manager.invoke_props_dialog(self, width=460, confirm_text='Use this folder')

    def execute(self, context):
        state.pop('directory_region', None)
        try:
            paths = profile.choose_workspace(PROFILE, self.directory)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        pending = state.get('choose_timer')
        if pending and bpy.app.timers.is_registered(pending):
            bpy.app.timers.unregister(pending)
        def proceed():
            try_open(paths)
            return None
        bpy.app.timers.register(proceed, first_interval=.1)
        return {'FINISHED'}

    def cancel(self, context):
        state.pop('directory_region', None)
        state['cancelled'] = True


class FRELLED_PT_launch_setup(bpy.types.Panel):
    bl_label = 'FRELLED setup'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FRELLED'

    def draw(self, context):
        self.layout.label(text='Choose a working folder to start FRELLED.')
        self.layout.operator('frelled.setup_working_folder', text='Choose working folder')


CLASSES = (FRELLED_OT_setup_working_folder, FRELLED_PT_launch_setup)


def start():
    actual = os.path.realpath(bpy.utils.user_resource('CONFIG'))
    if actual.startswith('\\\\?\\'):
        actual = actual[4:]
    assert Path(actual) == PROFILE / 'resources/config'
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    try:
        paths = profile.configured_workspace(PROFILE)
    except (OSError, ValueError) as exc:
        print('FRELLED: '+str(exc), flush=True)
        paths = None
    if paths:
        try_open(paths)
        return
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.show_region_ui = True
                try:
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FRELLED'
                except (StopIteration, RuntimeError, AttributeError):
                    pass
    def choose():
        bpy.ops.frelled.setup_working_folder('INVOKE_DEFAULT')
        return None
    state['choose_timer'] = choose
    bpy.app.timers.register(choose, first_interval=.5)


if __name__ == '__main__':
    if '--prepare-profile' in sys.argv:
        assert profile.canonical(bpy.utils.user_resource('CONFIG')) == PROFILE / 'resources/config'
        bpy.context.preferences.use_preferences_save = False
        bpy.context.preferences.view.show_splash = False
        bpy.ops.wm.save_userpref()
    else:
        start()
