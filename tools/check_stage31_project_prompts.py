"""Offline checks for explicit project choice, in background or with --gui."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
from viewer import work_paths

OUT = work_paths.directory('stage31-project-prompts')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import project_assets, project_folder, catalogue_queries, animation_setup
    viewer.register()
    if bpy.app.timers.is_registered(viewer.runtime.setup):
        bpy.app.timers.unregister(viewer.runtime.setup)
    scene = bpy.context.scene
    scene['frelled_viewer'] = True
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    checks = []

    def check(value, message):
        assert value, message
        checks.append(message)

    actions = [('frelled.catalogue_action', dict(action=action)) for action in
               ('PRESET', 'TABLES', 'COLUMNS', 'DOWNLOAD', 'UPDATE', 'APPLY', 'PREVIEW', 'HTML')]
    actions += [('frelled.query_placeholder', dict(action='RUN')),
                ('frelled.prepare_display_animation', {}),
                ('frelled.mapping_placeholder', dict(action='GENERATE'))]
    scene.frelled_mapping.product = 'SURVEY'

    def call(identifier, properties):
        category, name = identifier.split('.')
        return getattr(getattr(bpy.ops, category), name)(**properties)

    def refuses(function, message):
        try:
            function()
        except (ValueError, RuntimeError):
            check(not scene.frelled_project.directory, message)
        else:
            raise AssertionError(message)

    # Test the low-level guard separately from all operator prompt conditions.
    before = set(OUT.parent.rglob('request.json'))
    refuses(lambda: project_assets.ensure_project(scene), 'Low-level project lookup refuses implicit creation')
    refuses(lambda: catalogue_queries.launch(bpy.context, dict(action='DISCOVER')),
            'Direct catalogue launch refuses implicit creation before starting a worker')
    refuses(lambda: animation_setup.prepare(bpy.context, {}),
            'Direct animation preparation refuses implicit creation')
    check(set(OUT.parent.rglob('request.json')) == before and not (OUT.parent/'Projects').exists(),
          'Rejected low-level calls create no requests or fallback Projects folder')
    check(call('frelled.catalogue_action', dict(action='RULE')) == {'FINISHED'},
          'Editing query filters needs no project')
    scene.frelled_catalogues.preset = 'CUSTOM'
    check(call('frelled.catalogue_action', dict(action='PRESET')) == {'FINISHED'},
          'Choosing Custom database needs no project')
    scene.frelled_catalogues.preset = 'RC3'

    def finish():
        (OUT/('gui-checks.json' if '--gui' in sys.argv else 'background-checks.json')).write_text(
            json.dumps(dict(count=len(checks), checks=checks), indent=2))
        print('STAGE31 PROJECT PROMPT CHECKS PASSED:', len(checks), flush=True)

    if '--gui' not in sys.argv:
        for identifier, properties in actions:
            refuses(lambda: call(identifier, properties), identifier+' '+str(properties)+' refuses a missing project')
        check(not project_folder._pending, 'Background refusals leave no UI continuations')
        target = project_folder.set_directory(scene, str(OUT/'explicit-project'), adopt=False)
        check(project_assets.ensure_project(scene) == target, 'Explicitly assigned projects remain usable')
        captured = []
        original = catalogue_queries.launch
        catalogue_queries.launch = lambda context, request, **kwargs: captured.append(request)
        try:
            for action in ('PRESET', 'TABLES', 'COLUMNS'):
                check(call('frelled.catalogue_action', dict(action=action)) == {'FINISHED'},
                      action+' dispatches after explicit project assignment')
        finally:
            catalogue_queries.launch = original
        check(len(captured) == 3, 'Discovery actions dispatch exactly once without network access')
        scene.frelled_project.directory = str(OUT/'unavailable-project')
        refuses_missing = False
        try:
            project_assets.ensure_project(scene)
        except ValueError:
            refuses_missing = True
        check(refuses_missing and not (OUT/'unavailable-project').exists(), 'An unavailable project is not recreated')
        finish()
        viewer.unregister()
    else:
        window = bpy.context.window
        state = dict(index=0, phase='start')
        captured = []
        catalogue_queries.launch = lambda context, request, **kwargs: captured.append(request)

        def tick():
            try:
                area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
                region = next(r for r in area.regions if r.type == 'WINDOW')
                with bpy.context.temp_override(window=window, area=area, region=region):
                    if state['phase'] == 'start':
                        identifier, properties = actions[state['index']]
                        call(identifier, properties)
                        check(len(project_folder._pending) == 1 and not scene.frelled_project.directory,
                              identifier+' '+str(properties)+' opens setup before side effects')
                        state['phase'] = 'cancel'
                    elif state['phase'] == 'cancel':
                        if state['index'] == 1:
                            bpy.ops.screen.screenshot(filepath=str(OUT/'table-search-prompt.png'))
                        window.event_simulate(type='ESC', value='PRESS')
                        window.event_simulate(type='ESC', value='RELEASE')
                        state['phase'] = 'closed'
                    elif state['phase'] == 'closed':
                        check(not project_folder._pending and not scene.frelled_project.directory and not captured,
                              'Cancellation abandons operation '+str(state['index']+1))
                        state['index'] += 1
                        state['phase'] = 'start' if state['index'] < len(actions) else 'resume'
                    elif state['phase'] == 'resume':
                        call('frelled.catalogue_action', dict(action='TABLES'))
                        token = next(iter(project_folder._pending))
                        # Exercise replay after an explicit assignment without automating the native chooser.
                        project_folder.set_directory(scene, str(OUT/'gui-explicit-project'), adopt=False)
                        project_folder.resume(token)
                        window.event_simulate(type='ESC', value='PRESS')
                        window.event_simulate(type='ESC', value='RELEASE')
                        state['phase'] = 'replayed'
                    else:
                        check(not project_folder._pending and len(captured) == 1 and captured[0]['action'] == 'DISCOVER',
                              'Table search resumes exactly once after explicit folder assignment')
                        finish()
                        bpy.ops.wm.quit_blender()
                        return None
                return .4
            except Exception:
                (OUT/'gui-error.txt').write_text(traceback.format_exc())
                traceback.print_exc()
                bpy.ops.wm.quit_blender()
                return None
        bpy.app.timers.register(tick, first_interval=1)
