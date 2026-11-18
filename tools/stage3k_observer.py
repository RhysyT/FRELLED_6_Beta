"""Observe installed startup without injecting scientific dependency paths."""
import importlib
import json
import os
from pathlib import Path
import sys
import time
import traceback


def register(context_path):
    import bpy
    c = json.loads(Path(context_path).read_text())
    job, installation, profile = [Path(c[k]) for k in ('job','installation','profile')]
    checks = {}
    started = time.monotonic()
    ready = None
    runtime_observations = []
    delay_applied = False
    def check(name, value):
        assert value, name
        checks[name] = True
    def tick():
        nonlocal ready, delay_applied
        try:
            state = bpy.app.driver_namespace.get('frelled_profile_state',{})
            if not state.get('opened'):
                assert time.monotonic()-started < 45, 'Installed startup timed out'
                return .5
            if ready is None:
                ready = time.monotonic()
            if time.monotonic()-ready < 3:
                return .5
            viewer = importlib.import_module(c['module']+'.viewer')
            if c.get('delay_setup') and not delay_applied:
                # Test-only slow-start fixture. Do not call setup manually: the
                # real Blender event loop must complete it before checks run.
                for callback in (viewer.runtime.setup, viewer.runtime.tick):
                    if bpy.app.timers.is_registered(callback):
                        bpy.app.timers.unregister(callback)
                bpy.app.timers.register(viewer.runtime.setup, first_interval=6.)
                delay_applied = True
            runtime_observations.append(dict(elapsed=round(time.monotonic()-ready,2),
                setup=bpy.app.timers.is_registered(viewer.runtime.setup),
                tick=bpy.app.timers.is_registered(viewer.runtime.tick),
                load_handler=viewer.runtime.after_load in bpy.app.handlers.load_post))
            observation = runtime_observations[-1]
            if observation['setup'] or not observation['tick']:
                assert time.monotonic()-ready < 60, 'Viewer runtime did not become ready within 60 seconds'
                return .5
            check('installed registration', viewer._registered and Path(viewer.__file__).resolve() == installation/'viewer/__init__.py')
            check('no source module aliases', 'viewer' not in sys.modules and 'frelled_animation' not in sys.modules)
            check('no embedded startup or source locator', not any(t.use_module for t in bpy.data.texts) and
                  all('frelled_code_root' not in s for s in bpy.data.scenes))
            check('no blocked scripts', not bpy.app.autoexec_fail)
            check('profile retained', os.environ['FRELLED_PROFILE_DIR'] == str(profile))
            check('private config', Path(bpy.utils.user_resource('CONFIG')).resolve() == profile/'resources/config')
            work = importlib.import_module(c['module']+'.viewer.work_paths')
            check('working folder retained', work.root() == job/'w/Work')
            from importlib import import_module
            images = import_module(c['module']+'.viewer.image_repository')
            check('durable image root', images.root() == job/'w/Image Repository')
            check('session keymap', bpy.context.window_manager.keyconfigs.active.name == 'Blender_27x')
            check('preferences autosaving disabled', not bpy.context.preferences.use_preferences_save)
            check('no repeated folder chooser', not state['chooser_shown'])
            check('runtime active before save or reopen verification', bpy.app.timers.is_registered(viewer.runtime.tick))
            check('load handler installed', viewer.runtime.after_load in bpy.app.handlers.load_post)
            check('expected installed build active',sys.modules[c['module']].STAGE3K_BUILD==c['build'])
            import importlib.metadata as metadata
            locations=importlib.import_module(c['module']+'.viewer.runtime_locations')
            def canonical(value):
                value=os.path.realpath(value)
                return Path(value[4:] if value.startswith('\\\\?\\') else value)
            managed=canonical(profile/'resources/extensions/.local/lib/python3.13/site-packages')
            check('managed worker discovery', tuple(map(canonical,locations.dependency_sites()))==(managed,))
            for name,row in c['packages'].items():
                distribution=metadata.distribution(name)
                origin=canonical(distribution.locate_file(''))
                stock=canonical(Path(sys.prefix)/('Lib/site-packages' if os.name=='nt' else 'lib/python3.13/site-packages'))
                check('managed pin '+name,distribution.version==row['version'] and
                    (origin==managed or (name=='packaging' and origin==stock)))
            if c['phase']=='first' or c['label']=='reinstalled':
                process_tree=importlib.import_module(c['module']+'.viewer.process_tree')
                tree=process_tree.ProcessTree(1)
                with (job/'managed-worker.log').open('w',encoding='utf-8') as log:
                    try:
                        p=tree.start(locations.worker_command(Path(c['bundle'])/'managed_worker.py',str(job/'worker.json')),log)
                        code=p.wait(timeout=30);tree.stop()
                        check('managed worker owned exit',code==0 and tree.counts()[0]==0)
                    finally:tree.close()
                worker=json.loads((job/'worker.json').read_text())
                check('worker uses managed scientific site',all(canonical(path).is_relative_to(managed) for path in worker['origins'].values()))
                check('worker has no Qt',worker['no_qt'])
            target = job/"Project/Installed's 50% & sky \u03b1.blend"
            if c['phase'] == 'first':
                check('workspace is not implicit project', not bpy.context.scene.frelled_project.directory)
                bpy.context.scene['stage3i_marker'] = job.name
                viewer.project_folder.set_directory(bpy.context.scene,str(target.parent),adopt=False)
                check('supported installed save', viewer.saving.save_project(str(target),show_save_modified_images_dialog=False) == {'FINISHED'})
                (job/'w/Work/keep.txt').write_text('keep')
            else:
                check('saved marker restored', bpy.context.scene['stage3i_marker'] == job.name)
                check('saved project outside workspace', viewer.project_folder.directory(bpy.context.scene) == target.parent)
                check('existing work retained', (job/'w/Work/keep.txt').read_text() == 'keep')
            launcher = target.with_name('Open_'+target.stem+('.cmd' if os.name=='nt' else '.sh'))
            content = launcher.read_text(encoding='utf-8')
            check('installed launcher identity', '--extension-module' in content and c['module'] in content and 'launch_profile.py' in content)
            check('launcher remembers profile', str(profile) in content)
            check('runtime remains active', bpy.app.timers.is_registered(viewer.runtime.tick))
            check('Qt stays outside Blender', not any(n.startswith(('PySide6','shiboken6')) for n in sys.modules))
            bpy.ops.screen.screenshot(filepath=str(job/(c['label']+'-viewer.png')))
            result = dict(passed=True, checks=checks, target=str(target),launcher=str(launcher),runtime_observations=runtime_observations)
        except Exception:
            result = dict(passed=False,checks=checks,error=traceback.format_exc(),
                runtime_observations=runtime_observations,
                project_directory=str(bpy.context.scene.frelled_project.directory))
        (job/(c['label']+'.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
        bpy.app.timers.register(lambda: bpy.ops.wm.quit_blender() and None,first_interval=2.)
        return None
    bpy.app.timers.register(tick,first_interval=.5,persistent=True)
