"""First-run setup and UI entry for installation through Blender Preferences."""
import importlib
import os
from pathlib import Path
import runpy
import sys

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from . import launch_profile as profile

state = {}
_environment = {}
_preferences = None
_viewer_module = None
_directory_region = None
_registered = False
ISSUES_URL = 'https://github.com/RhysyT/FRELLED_6_Beta/issues'
MANUAL_URL = 'https://RhysyT.github.io/FRELLED_6_Beta/'


def manual_url():
    local = Path(__file__).resolve().parent / 'HTML_Manual/index.html'
    return local.as_uri() if local.is_file() else MANUAL_URL


def settings_directory():
    value = bpy.utils.extension_path_user(__package__, create=True)
    if not value:
        raise OSError('The FRELLED settings folder could not be created.')
    return profile.canonical(value)


def workspace():
    return profile.configured_workspace(settings_directory())


def configure(paths):
    values = dict(os.environ)
    values['FRELLED_MANAGEMENT_SETTINGS'] = str(settings_directory() / 'management.json')
    profile.apply_workspace(values, paths)
    values['FRELLED_BLENDER'] = bpy.app.binary_path
    for key in ('FRELLED_MANAGEMENT_SETTINGS', 'FRELLED_WORK_DIR',
                'FRELLED_IMAGE_REPOSITORY', 'FRELLED_BLENDER'):
        if key not in _environment:
            _environment[key] = os.environ.get(key)
        os.environ[key] = values[key]
    state['workspace'] = str(paths['root'])


def viewer():
    global _viewer_module
    if _viewer_module is None:
        _viewer_module = importlib.import_module(__package__ + '.viewer')
    return _viewer_module


def save_activation_preference():
    # The viewer suspends preference autosaving for its session appearance.
    # Save Blender's enabled-extension choice first, only when autosave is wanted.
    prefs = bpy.context.preferences
    if prefs.use_preferences_save and prefs.is_dirty and __package__ in prefs.addons:
        bpy.ops.wm.save_userpref()


def activate(paths):
    global _preferences
    previous = sys.modules.get('viewer')
    if previous is not None and getattr(previous, '_registered', False):
        raise RuntimeError('Close the source viewer before opening the installed FRELLED interface.')
    configure(paths)
    if _preferences is None:
        save_activation_preference()
        prefs = bpy.context.preferences
        _preferences = dict(keymap=bpy.context.window_manager.keyconfigs.active.name,
            rotation=prefs.view.rotation_angle, textures=prefs.system.texture_time_out,
            stats=prefs.view.show_statusbar_stats, autosave=prefs.use_preferences_save)
    viewer().register()
    state.pop('error', None)


def show_error(exc):
    state['error'] = str(exc)
    print('FRELLED: ' + str(exc), flush=True)


def show_working_folder():
    # Timer callbacks can inherit the main window while installation is taking
    # place in a separate Preferences window. Parent the popup to Preferences
    # so that window cannot cover the setup needed to finish installation.
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'PREFERENCES':
                region = next(r for r in area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=window, area=area, region=region):
                    return bpy.ops.frelled.extension_working_folder('INVOKE_DEFAULT')
    return bpy.ops.frelled.extension_working_folder('INVOKE_DEFAULT')


def open_layout():
    """Native invocation offers Save/Don't Save/Cancel for unsaved Blender work."""
    if not _registered:
        return None
    try:
        paths = workspace()
        if paths is None:
            show_working_folder()
            return None
        activate(paths)
        if not bpy.context.scene.get('frelled_viewer'):
            state['unsaved_before_open'] = bpy.data.is_dirty
            result = bpy.ops.wm.read_homefile('INVOKE_DEFAULT',
                filepath=str(Path(__file__).parent / 'FRELLED_v6.0.0_dev.blend'),
                use_splash=False)
            state['layout_open_result'] = sorted(result)
        if not bpy.app.timers.is_registered(configure_keymap):
            bpy.app.timers.register(configure_keymap, first_interval=.2)
    except Exception as exc:
        show_error(exc)
    return None


def configure_keymap():
    if _registered and bpy.context.scene.get('frelled_viewer'):
        runpy.run_path(str(Path(__file__).parent / 'viewer/launch_keymap.py'))
    return None


def open_after_setup():
    return open_layout()


def startup():
    if not _registered:
        return None
    previous = sys.modules.get('viewer')
    if previous is not None and getattr(previous, '_registered', False):
        return None  # The development launcher's external source remains authoritative.
    try:
        save_activation_preference()
        paths = workspace()
        if paths:
            activate(paths)
            if not bpy.app.background:
                open_layout()
        elif not bpy.app.background:
            state['chooser_shown'] = True
            show_working_folder()
    except (OSError, ValueError) as exc:
        show_error(exc)
        if not bpy.app.background:
            show_working_folder()
    except Exception as exc:
        show_error(exc)
    return None


@persistent
def before_load(_):
    # Saved RNA must be registered before Blender reads a FRELLED project.
    if _registered:
        try:
            paths = workspace()
            if paths:
                activate(paths)
        except Exception as exc:
            show_error(exc)


@persistent
def after_load(_):
    if not bpy.app.background and _registered and _preferences is not None and bpy.context.scene.get('frelled_viewer'):
        if not bpy.app.timers.is_registered(configure_keymap):
            bpy.app.timers.register(configure_keymap, first_interval=.2)


def directory_changed(self, context):
    global _directory_region
    if _directory_region:
        try:
            _directory_region.tag_refresh_ui()
        except ReferenceError:
            _directory_region = None


class FRELLED_OT_extension_working_folder(bpy.types.Operator):
    bl_idname = 'frelled.extension_working_folder'
    bl_label = 'FRELLED working folder'
    bl_description = 'Choose where FRELLED stores exported cube maps and temporary jobs'

    directory: StringProperty(name='Working folder', subtype='DIR_PATH', update=directory_changed)

    def invoke(self, context, event):
        self.directory = state.get('workspace', str(Path.home() / 'Documents/FRELLED'))
        state['chooser_shown'] = True
        return context.window_manager.invoke_props_dialog(self, width=480, confirm_text='Use this folder')

    def draw(self, context):
        global _directory_region
        _directory_region = context.region_popup
        self.layout.label(text='Choose where FRELLED will store its own working files.')
        self.layout.prop(self, 'directory', text='')
        if state.get('error'):
            self.layout.label(text=state['error'], icon='ERROR')

    def execute(self, context):
        global _directory_region
        _directory_region = None
        try:
            paths = profile.choose_workspace(settings_directory(), self.directory)
            activate(paths)
        except Exception as exc:
            show_error(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        state['chooser_cancelled'] = False
        if not bpy.app.background and not bpy.app.timers.is_registered(open_after_setup):
            bpy.app.timers.register(open_after_setup, first_interval=.1)
        return {'FINISHED'}

    def cancel(self, context):
        global _directory_region
        _directory_region = None
        state['chooser_cancelled'] = True


class FRELLED_OT_open_manual(bpy.types.Operator):
    bl_idname = 'frelled.open_manual'
    bl_label = 'FRELLED manual'
    bl_description = 'Access the complete FRELLED menu.'

    def execute(self, context):
        return bpy.ops.wm.url_open(url=manual_url())


class FRELLED_OT_report_issue(bpy.types.Operator):
    bl_idname = 'frelled.report_issue'
    bl_label = 'Report a FRELLED issue'
    bl_description = 'Report possible bugs and request new features here. General venting also accepted.'

    def execute(self, context):
        return bpy.ops.wm.url_open(url=ISSUES_URL)


class FRELLED_OT_open_interface(bpy.types.Operator):
    bl_idname = 'frelled.open_interface'
    bl_label = 'Open FRELLED interface'
    bl_description = 'Open the FRELLED layout for exploring astronomical FITS cubes (useful in invoking FRELLED in standard Blender windows).'

    def execute(self, context):
        if not bpy.app.timers.is_registered(open_layout):
            bpy.app.timers.register(open_layout, first_interval=.1)
        return {'FINISHED'}


class FRELLED_ExtensionPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    def draw(self, context):
        layout = self.layout
        layout.label(text='Working folder: ' + state.get('workspace', 'Not chosen'))
        layout.operator('frelled.extension_working_folder', text='Choose working folder', icon='FILE_FOLDER')
        layout.operator('frelled.open_interface')
        if state.get('error'):
            layout.label(text=state['error'], icon='ERROR')


def draw_help(self, context):
    layout = self.layout
    layout.label(text='FRELLED')
    layout.operator('frelled.open_manual', icon='HELP')
    layout.operator('frelled.report_issue', icon='URL')
    layout.operator('frelled.open_interface')
    layout.separator()
    layout.label(text='Blender')


CLASSES = (FRELLED_OT_extension_working_folder, FRELLED_OT_open_manual, FRELLED_OT_report_issue,
           FRELLED_OT_open_interface, FRELLED_ExtensionPreferences)


def register():
    global _registered
    if _registered:
        return
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.TOPBAR_MT_help.prepend(draw_help)
    bpy.app.handlers.load_pre.append(before_load)
    bpy.app.handlers.load_post.append(after_load)
    _registered = True
    state.clear()
    bpy.app.timers.register(startup, first_interval=.5, persistent=True)


def unregister():
    global _registered, _preferences, _directory_region, _viewer_module
    _registered = False
    _directory_region = None
    for callback in (startup, open_layout, open_after_setup, configure_keymap):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    for handlers, callback in ((bpy.app.handlers.load_pre, before_load),
                               (bpy.app.handlers.load_post, after_load)):
        if callback in handlers:
            handlers.remove(callback)
    # Failed activation can leave preferences captured without an imported viewer.
    # Cleanup must never retry that import (or load scientific DLLs for teardown).
    module = _viewer_module or sys.modules.get(__package__ + '.viewer')
    if module and getattr(module, '_registered', False):
        module.unregister()
    bpy.types.TOPBAR_MT_help.remove(draw_help)
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    if _preferences is not None:
        prefs = bpy.context.preferences
        # Restore the user's keymap after the viewer's own key bindings are removed.
        preset = bpy.utils.preset_find(_preferences['keymap'], 'keyconfig')
        if preset and bpy.context.window_manager.keyconfigs.active.name != _preferences['keymap']:
            bpy.utils.keyconfig_set(preset)
        prefs.view.rotation_angle = _preferences['rotation']
        prefs.system.texture_time_out = _preferences['textures']
        prefs.view.show_statusbar_stats = _preferences['stats']
        prefs.use_preferences_save = _preferences['autosave']
        _preferences = None
    for key, value in _environment.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    _environment.clear()
    _viewer_module = None
