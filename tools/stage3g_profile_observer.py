"""Test-only user-startup observer for the unmodified isolated launch chain."""
import importlib.util
import json
import os
from pathlib import Path
import site
import sys
import time
import traceback


def register(context_path):
    import bpy
    context = json.loads(Path(context_path).read_text())
    job, source, profile, workspace = [Path(context[k]) for k in ('job','source','profile','workspace')]
    phase = context['phase']
    site.addsitedir(context['site'])
    os.environ['FRELLED_WORKSPACE_SUGGESTION'] = str(workspace)
    started = time.monotonic()
    observed_cancel = False
    api_confirmed = False

    def canonical(path):
        value = os.path.realpath(path)
        return Path(value[4:] if value.startswith('\\\\?\\') else value)

    def write(name, value):
        (job / (name+'.json')).write_text(json.dumps(value, indent=2)+'\n', encoding='ascii')

    def tick():
        nonlocal observed_cancel, api_confirmed
        try:
            assert time.monotonic()-started < 550, 'Waiting for the first-run folder choice timed out'
            state = bpy.app.driver_namespace.get('frelled_profile_state', {})
            if state.get('chooser_shown') and not (job / 'chooser.png').exists():
                bpy.ops.screen.screenshot(filepath=str(job / 'chooser.png'))
            if state.get('cancelled') and not observed_cancel:
                assert not (profile / 'workspace.json').exists() and 'viewer' not in sys.modules
                assert not workspace.exists()
                observed_cancel = True
                write('cancel', dict(passed=True, no_choice_persisted=True, no_viewer_started=True))
            if phase == 'first' and state and context.get('api_confirm') and not api_confirmed:
                assert not (profile / 'workspace.json').exists() and 'viewer' not in sys.modules
                api_confirmed = True
                window = bpy.context.window_manager.windows[0]
                area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
                region = next(r for r in area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.frelled.setup_working_folder('EXEC_DEFAULT', directory=str(workspace))
            if not state.get('opened'):
                return .5
            import viewer
            from viewer import work_paths, image_repository, runtime_locations, project_folder, saving
            checks = {}
            def check(name, value):
                assert value, name
                checks[name] = True
            check('full viewer trusted startup', viewer._registered and not bpy.app.autoexec_fail)
            check('source authority', canonical(viewer.__file__) == source / 'viewer/__init__.py')
            check('private config', canonical(bpy.utils.user_resource('CONFIG')) == profile / 'resources/config')
            check('session keymap', bpy.context.window_manager.keyconfigs.active.name == 'Blender_27x')
            check('preference autosave disabled', not bpy.context.preferences.use_preferences_save)
            check('working folder persisted', json.loads((profile / 'workspace.json').read_text())['workspace'] == str(workspace))
            check('disposable jobs root', work_paths.root() == workspace / 'Work')
            check('durable image root', image_repository.root() == workspace / 'Image Repository')
            check('no Qt in Blender', not any(n.startswith(('PySide6','shiboken6')) for n in sys.modules))
            check('isolated profile identity', os.environ['FRELLED_PROFILE_DIR'] == str(profile) and os.environ['FRELLED_ISOLATED'] == '1')
            target = job / "Project/Profile's 50% & sky \u03b1.blend"
            if phase == 'first':
                check('working folder is not an implicit project', not bpy.context.scene.frelled_project.directory)
                check('first-run choice confirmed', state['chooser_shown'] or api_confirmed)
                for relative in ('Image Repository/keep.txt', 'Work/Jobs/keep.txt'):
                    (workspace / relative).write_text('retain this fixture', encoding='utf-8')
                bpy.context.scene['stage3g_marker'] = job.name
                project_folder.set_directory(bpy.context.scene, str(job / 'Project'), adopt=False)
                check('supported save', saving.save_project(str(target), show_save_modified_images_dialog=False) == {'FINISHED'})
            else:
                check('no repeated first-run choice', not state['chooser_shown'])
                check('saved project marker', bpy.context.scene['stage3g_marker'] == job.name)
                check('project can live outside working folder', project_folder.directory(bpy.context.scene) == job / 'Project')
                check('data and old jobs retained', all((workspace / p).read_text() == 'retain this fixture' for p in ('Image Repository/keep.txt','Work/Jobs/keep.txt')))
            suffix = '.cmd' if os.name == 'nt' else '.sh'
            launcher = target.with_name('Open_'+target.stem+suffix)
            content = launcher.read_text(encoding='utf-8')
            check('saved launcher remembers profile', 'FRELLED_PROFILE_DIR' in content and 'FRELLED_ISOLATED' in content)
            if phase == 'first':
                from viewer.process_tree import ProcessTree
                tree = ProcessTree(1)
                with (job / 'worker.log').open('w', encoding='utf-8') as log:
                    try:
                        p = tree.start(runtime_locations.worker_command(Path(context['bundle']) / 'profile_worker.py',
                            '--source', source, '--result', job / 'worker.json'), log)
                        code = p.wait(timeout=20)
                        tree.stop()  # Allow the ownership backend to settle exit accounting.
                        check('owned worker exits cleanly', code == 0 and tree.counts()[0] == 0)
                    finally:
                        tree.close()
                worker = json.loads((job / 'worker.json').read_text())
                check('worker inherits workspace and profile', worker['work'] == str(workspace / 'Work') and worker['profile'] == str(profile))
                check('worker products stay in working folder', all(canonical(worker[k]).is_relative_to(workspace / 'Work') for k in ('job','log')))
            bpy.ops.screen.screenshot(filepath=str(job / (phase+'-viewer.png')))
            write(phase, dict(passed=True, checks=checks, target=str(target), launcher=str(launcher),
                             cancelled_before_choice=observed_cancel, api_confirmation=api_confirmed))
            viewer.unregister()
            bpy.ops.wm.quit_blender()
            return None
        except Exception:
            write(phase, dict(passed=False, error=traceback.format_exc()))
            bpy.ops.wm.quit_blender()
            return None
    bpy.app.timers.register(tick, first_interval=.1 if context.get('api_confirm') else 1., persistent=True)
