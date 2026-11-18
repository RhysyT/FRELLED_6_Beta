"""Blender-side checks for source startup and generated project reopen launchers."""
import json
import os
from pathlib import Path
import traceback

JOB = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
SOURCE = Path(os.environ['FRELLED_STAGE3F_SOURCE']).resolve()
SITE = Path(os.environ['FRELLED_STAGE3F_SITE'])


def canonical(path):
    value = os.path.realpath(path)
    return Path(value[4:] if value.startswith('\\\\?\\') else value)


def preload():
    import bpy
    import site
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    site.addsitedir(str(SITE))


def verify():
    import sys
    import bpy
    import viewer
    from viewer import project_folder, saving
    phase = os.environ['FRELLED_STAGE3F_PHASE']
    result = dict(passed=False, phase=phase, checks={}, file=bpy.data.filepath)

    def check(name, value):
        assert value, name
        result['checks'][name] = True

    try:
        check('Blender version', bpy.app.version == (5, 2, 1) and sys.version_info[:2] == (3, 13))
        check('isolated config', canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config')
        check('trusted startup', viewer._registered and not bpy.app.autoexec_fail)
        check('authoritative copied viewer', canonical(viewer.__file__) == SOURCE / 'viewer/__init__.py')
        check('session keymap', bpy.context.window_manager.keyconfigs.active.name == 'Blender_27x')
        check('preference autosave disabled', not bpy.context.preferences.use_preferences_save)
        check('no Qt in Blender', not any(n.startswith(('PySide6', 'shiboken6')) for n in sys.modules))
        import astropy
        check('borrowed private dependencies', canonical(astropy.__file__).is_relative_to(canonical(SITE)))
        scene = bpy.context.scene
        target = JOB / "Project/Saved viewer's 50% & sky \u03b1.blend"
        if phase == 'save':
            project_folder.set_directory(scene, str(JOB / 'Project'), adopt=False)
            scene['stage3f_marker'] = JOB.name
            check('supported save entry point', saving.save_project(str(target), show_save_modified_images_dialog=False) == {'FINISHED'})
        else:
            check('saved marker survives reopen', scene['stage3f_marker'] == JOB.name)
            check('saved path literal', Path(bpy.data.filepath).resolve() == target)
            check('project folder survives reopen', project_folder.directory(scene) == JOB / 'Project')
        suffix = '.cmd' if os.name == 'nt' else '.sh'
        launcher = target.with_name('Open_'+target.stem+suffix)
        check('platform launcher exists', launcher.is_file() and saving.LAUNCHER_MARKER in launcher.read_text(encoding='utf-8'))
        result['launcher'] = str(launcher)
        result['target'] = str(target)
        if not bpy.app.background:
            bpy.ops.screen.screenshot(filepath=str(JOB / (phase+'-viewer.png')))
        result['passed'] = True
    except Exception:
        result['error'] = traceback.format_exc()
    finally:
        try:
            viewer.unregister()
        except Exception:
            result['passed'] = False
            result['cleanup_error'] = traceback.format_exc()
        (JOB / (phase+'.json')).write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
    return result['passed']


if __name__ == '__main__':
    import bpy
    if not bpy.data.filepath:
        preload()
    elif bpy.app.background:
        if not verify():
            raise RuntimeError('Save/reopen checks failed. See phase JSON.')
    else:
        def finish():
            verify()
            bpy.ops.wm.quit_blender()
            return None
        bpy.app.timers.register(finish, first_interval=2.)
