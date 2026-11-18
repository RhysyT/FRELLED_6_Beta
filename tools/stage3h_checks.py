"""Blender-side installed namespace/lifecycle checks, with private test dependencies."""
import importlib
import json
import os
from pathlib import Path
import runpy
import site
import sys
import traceback
import bpy
import addon_utils

JOB = Path(os.environ['FRELLED_H_JOB'])
BUNDLE = Path(os.environ['FRELLED_H_BUNDLE'])
MODULE = 'bl_ext.frelled_h.frelled_stage3h'
MODE = sys.argv[sys.argv.index('--') + 1]
checks = {}


def check(name, value):
    assert value, name
    checks[name] = True


def canonical(path):
    value = os.path.realpath(path)
    return Path(value[4:] if value.startswith('\\\\?\\') else value)


def finish(error=None):
    (JOB / (MODE+'.json')).write_text(json.dumps(dict(passed=error is None, checks=checks,
        error=error), indent=2)+'\n', encoding='ascii')


def enable():
    errors = []
    module = addon_utils.enable(MODULE, default_set=False, handle_error=lambda exc: errors.append(traceback.format_exc()))
    assert module is not None and not errors, errors
    return module.viewer


def main():
    check('isolated config', canonical(bpy.utils.user_resource('CONFIG')) == JOB/'p/resources/config')
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    if MODE == 'setup':
        prefs = bpy.context.preferences
        for repo in list(prefs.extensions.repos):
            prefs.extensions.repos.remove(repo)
        folder = canonical(bpy.utils.user_resource('EXTENSIONS')) / 'frelled_h'
        folder.mkdir(parents=True, exist_ok=True)
        repo = prefs.extensions.repos.new(name='FRELLED H', module='frelled_h', custom_directory=str(folder))
        repo.use_custom_directory = True
        repo.use_remote_url = False
        bpy.ops.wm.save_userpref()
        finish()
        return
    if MODE == 'removed':
        check('extension removed', not (canonical(bpy.utils.user_resource('EXTENSIONS'))/'frelled_h/frelled_stage3h').exists())
        check('registration absent after removal', not hasattr(bpy.types.Scene, 'frelled'))
        finish()
        return
    if MODE == 'chooser':
        os.environ.update(FRELLED_LAUNCH_SOURCE=str(BUNDLE),
            FRELLED_LAUNCH_FILE=str(BUNDLE/'extension_source/FRELLED_v6.0.0_dev.blend'),
            FRELLED_WORKSPACE_SUGGESTION=str(JOB/'w'))
        setup = runpy.run_path(str(BUNDLE/'extension_source/viewer/profile_bootstrap.py'))
        setup['start']()
        def capture():
            try:
                check('chooser displayed without confirming folder', setup['state']['chooser_shown'] and
                    not (JOB/'p/workspace.json').exists())
                bpy.ops.screen.screenshot(filepath=str(JOB/'chooser.png'))
                finish()
            except Exception:
                finish(traceback.format_exc())
            bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=.5)
            return None
        bpy.app.timers.register(capture, first_interval=2.)
        return
    site.addsitedir(os.environ['FRELLED_H_SITE'])
    viewer = enable()
    if MODE == 'timer':
        extension = sys.modules[MODULE]
        check('activation deferred during extension registration', not viewer._registered and bpy.app.timers.is_registered(extension.activate))
        addon_utils.disable(MODULE, default_set=False)
        check('disable before activation cancels pending work', not bpy.app.timers.is_registered(extension.activate) and
            extension.before_load not in bpy.app.handlers.load_pre and not hasattr(bpy.types.Scene, 'frelled'))
        enable()
        def inspect():
            try:
                check('event loop activates installed viewer', viewer._registered and hasattr(bpy.types.Scene, 'frelled'))
                check('ordinary scene keeps viewer panels hidden', not viewer.ui.FRELLED_PT_main.poll(bpy.context))
                addon_utils.disable(MODULE, default_set=False)
                check('disable removes activation hooks', extension.before_load not in bpy.app.handlers.load_pre and
                    not bpy.app.timers.is_registered(extension.activate) and not viewer._registered)
                finish()
            except Exception:
                finish(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None
        bpy.app.timers.register(inspect, first_interval=2.)
        return
    installation = canonical(viewer.__file__).parents[1]
    if MODE == 'prepare-layout':
        bpy.ops.wm.open_mainfile(filepath=str(installation/'FRELLED_v6.0.0_dev.blend'), use_scripts=False)
        for text in list(bpy.data.texts):
            if text.use_module:
                bpy.data.texts.remove(text)
        for scene in bpy.data.scenes:
            if 'frelled_code_root' in scene:
                del scene['frelled_code_root']
        # This is a disposable layout fixture, not a user project. Installed
        # project launchers are a separate stage. Suppress only their save hook.
        bpy.app.handlers.save_post.remove(viewer.saving.after_save)
        try:
            check('script-free layout fixture saved', viewer.saving.save_project(str(JOB/'layout.blend'),
                show_save_modified_images_dialog=False) == {'FINISHED'})
        finally:
            bpy.app.handlers.save_post.append(viewer.saving.after_save)
        finish()
        return
    check('installed code authority', installation == canonical(bpy.utils.user_resource('EXTENSIONS'))/'frelled_h/frelled_stage3h')
    check('no global viewer or animation aliases', 'viewer' not in sys.modules and 'frelled_animation' not in sys.modules)
    check('no source path injection', not any(canonical(p) == installation or canonical(p) == BUNDLE/'extension_source' for p in sys.path if p))
    check('animation sibling namespace', viewer.display_animation.recipe.__name__ == MODULE+'.frelled_animation.recipe')
    check('ordinary scene hides viewer panels', not viewer.ui.FRELLED_PT_main.poll(bpy.context))
    bpy.ops.wm.open_mainfile(filepath=str(JOB/'layout.blend'), use_scripts=True)
    check('load handler retained', viewer.runtime.after_load in bpy.app.handlers.load_post)
    check('marked scene shows viewer panels', viewer.ui.FRELLED_PT_main.poll(bpy.context))
    check('source startup never executed', 'viewer' not in sys.modules)
    check('no embedded startup or source locator', not any(t.use_module for t in bpy.data.texts) and
          all('frelled_code_root' not in s for s in bpy.data.scenes))
    check('no blocked-script warning', not bpy.app.autoexec_fail)
    # Exercise the load lifecycle again without embedded startup or source paths.
    bpy.ops.wm.open_mainfile(filepath=str(JOB/'layout.blend'), use_scripts=True)
    if bpy.app.background:
        cycles(viewer)
        finish()
        return
    def settled():
        try:
            cycles(viewer)
            bpy.app.timers.register(visible, first_interval=3.)
        except Exception:
            finish(traceback.format_exc())
            bpy.ops.wm.quit_blender()
        return None
    def visible():
        try:
            check('viewer stays registered after settling', viewer._registered)
            check('runtime timer active', bpy.app.timers.is_registered(viewer.runtime.tick))
            check('viewer toolbar layout retained', all(a.spaces.active.show_region_toolbar and
                a.spaces.active.show_region_ui and not a.spaces.active.show_region_header
                for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type == 'VIEW_3D'))
            bpy.ops.screen.screenshot(filepath=str(JOB/'installed-viewer.png'))
            finish()
        except Exception:
            finish(traceback.format_exc())
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None, first_interval=4.)
        return None
    bpy.app.timers.register(settled, first_interval=2.)


def cycles(viewer):
    for i in range(3):
        addon_utils.disable(MODULE, default_set=False)
        check(f'disable {i+1} removes registration', not viewer._registered and not hasattr(bpy.types.Scene, 'frelled'))
        check(f'disable {i+1} removes handlers and timers', viewer.runtime.after_load not in bpy.app.handlers.load_post and
              not bpy.app.timers.is_registered(viewer.runtime.tick) and not bpy.app.timers.is_registered(viewer.runtime.setup))
        enable()
        bpy.ops.wm.open_mainfile(filepath=str(JOB/'layout.blend'), use_scripts=True)
        check(f'enable {i+1} restores registration once', viewer._registered and hasattr(bpy.types.Scene, 'frelled') and
              bpy.app.handlers.load_post.count(viewer.runtime.after_load) == 1)
    check('Qt remains outside Blender', not any(n.startswith(('PySide6','shiboken6')) for n in sys.modules))
    check('preference autosaving stays disabled', not bpy.context.preferences.use_preferences_save)


try:
    main()
except Exception:
    finish(traceback.format_exc())
    raise
