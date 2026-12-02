"""Blender-side checks of the actual Preferences installation operator and viewer."""
import importlib
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import addon_utils
import bpy
from bpy.app.handlers import persistent

JOB = Path(os.environ['FRELLED_STAGE45_JOB'])
MODE = sys.argv[sys.argv.index('--') + 1]
MODULE = 'bl_ext.user_default.frelled'
checks = {}
started = time.monotonic()
active_jobs = []


def check(name, condition):
    assert condition, name
    checks[name] = True


def finish(error=None):
    for handle in active_jobs:
        if not handle.done:
            handle.cancel()
    entry = sys.modules.get(MODULE + '.extension_entry')
    detail = dict(state=entry.state, registered=entry._registered,
                  pending_startup=bpy.app.timers.is_registered(entry.startup),
                  pending_open=bpy.app.timers.is_registered(entry.open_layout),
                  pending_setup=bpy.app.timers.is_registered(entry.open_after_setup)) if entry else None
    (JOB / (MODE + '.json')).write_text(json.dumps(dict(passed=error is None, checks=checks,
        error=error, entry=detail), indent=2)+'\n', encoding='utf-8')
    if error:
        addon_utils.disable(MODULE, default_set=False)
        key('ESC')
    def quit_test():
        bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(quit_test, first_interval=.5)


def view():
    window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    return dict(window=window, area=area, region=next(r for r in area.regions if r.type == 'WINDOW'))


def key(kind):
    bpy.context.window.event_simulate(type=kind, value='PRESS')
    bpy.context.window.event_simulate(type=kind, value='RELEASE')


def capture(name):
    bpy.ops.screen.screenshot(filepath=str(JOB / (name + '.png')))


def retained_files():
    return [JOB / 'Project/Science.blend', JOB / 'plain-extensions/.user/user_default/frelled/workspace.json']


def retained_hashes(settings=True):
    files = retained_files() if settings else retained_files()[:1]
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def retained_reference(settings=True):
    reference = json.loads((JOB / 'retained-files.json').read_text())
    return reference if settings else {p:h for p,h in reference.items() if not p.endswith('workspace.json')}


def save_enabled_preferences():
    # Persist the enabled add-on after restoring its temporary theme/keymap changes.
    addon_utils.disable(MODULE, default_set=False)
    check('enabled preference retained when restoring session appearance', MODULE in bpy.context.preferences.addons)
    bpy.ops.wm.save_userpref()


def wait_until(predicate, message, timeout=30):
    deadline = time.monotonic()+timeout
    while not predicate():
        assert time.monotonic() < deadline, message
        yield .2


def viewer_ready():
    return getattr(sys.modules.get(MODULE + '.viewer'), '_registered', False)


def exercise():
    check('configuration isolated', Path(bpy.utils.user_resource('CONFIG')).resolve() == JOB / 'p/resources/config')
    check('ordinary extension path', not bpy.utils.user_resource('EXTENSIONS').startswith('\\\\?\\'))
    if MODE == 'upgrade-cleanup':
        old = Path(__file__).resolve().parents[2] / 'Beta Release Testing/B4/d46/packages/frelled-6.0.0-beta.20261130.1-windows-x64.zip'
        check('original review ZIP retained for real upgrade check', old.is_file())
        check('install original review version', bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
            filepath=str(old), repo='user_default', enable_on_install=True) == {'FINISHED'})
        entry = importlib.import_module(MODULE + '.extension_entry')
        yield from wait_until(lambda: entry.state.get('chooser_shown'), 'Original first-run setup did not appear')
        key('ESC')
        yield .3
        bpy.ops.frelled.extension_working_folder('EXEC_DEFAULT', directory=str(JOB / 'w'))
        yield from wait_until(viewer_ready, 'Original viewer did not activate')
        yield from wait_until(lambda: bpy.context.scene.get('frelled_viewer'), 'Original viewer did not open')
        check('original loaded module lacks cleanup cache', not hasattr(entry, '_viewer_module'))
        old_unregister = entry.unregister
        setting = entry.settings_directory() / 'workspace.json'
        saved_setting = setting.read_bytes()
        check('upgrade using actual fixed ZIP', bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
            filepath=os.environ['FRELLED_STAGE45_ARCHIVE'], repo='user_default', enable_on_install=True) == {'FINISHED'})
        yield from wait_until(lambda: hasattr(sys.modules.get(MODULE + '.extension_entry'), '_viewer_module')
                              and viewer_ready(), 'Fixed entry point was not reloaded on update')
        fixed = importlib.import_module(MODULE + '.extension_entry')
        check('actual code update reloads cleanup function', fixed.unregister is not old_unregister)
        check('actual code update retains workspace bytes', setting.read_bytes() == saved_setting)
        check('actual code update avoids repeated setup', not fixed.state.get('chooser_shown'))
        check('actual code update retains loaded viewer reference', fixed._viewer_module is sys.modules[MODULE + '.viewer'])
        save_enabled_preferences()
    elif MODE == 'failed-activation':
        check('native install for failed-activation check', bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
            filepath=os.environ['FRELLED_STAGE45_ARCHIVE'], repo='user_default', enable_on_install=True) == {'FINISHED'})
        entry = importlib.import_module(MODULE + '.extension_entry')
        yield from wait_until(lambda: entry.state.get('chooser_shown'), 'First-run setup did not appear')
        key('ESC')
        yield .3
        entry.profile.choose_workspace(entry.settings_directory(), str(JOB / 'w'))
        original_import = importlib.import_module
        attempts = []
        errors = []
        message = 'DLL load failed while importing _fblas: The specified module could not be found.'
        def unavailable_viewer(name, *args, **kwargs):
            if name == MODULE + '.viewer':
                attempts.append(name)
                raise ImportError(message)
            return original_import(name, *args, **kwargs)
        importlib.import_module = unavailable_viewer
        try:
            entry.startup()
            check('activation failure retained for diagnosis', entry.state.get('error') == message)
            check('failure happened before viewer module loaded', MODULE + '.viewer' not in sys.modules)
            check('partial activation captured session preferences', entry._preferences is not None)
            addon_utils.disable(MODULE, default_set=False, handle_error=lambda exc: errors.append(str(exc)))
        finally:
            importlib.import_module = original_import
        try:
            check('disable does not re-import failed viewer', len(attempts) == 1)
            check('disable after import failure reports no new error', not errors)
            check('partial-activation preferences cleaned', entry._preferences is None and not entry._environment)
            check('partial-activation entry classes removed', not any(cls.is_registered for cls in entry.CLASSES))
            check('partial-activation callbacks removed', entry.before_load not in bpy.app.handlers.load_pre
                  and entry.after_load not in bpy.app.handlers.load_post)
        finally:
            # The old-package negative control leaks entry classes. Restore the fixture.
            if any(cls.is_registered for cls in entry.CLASSES):
                entry.unregister()
        addon_utils.enable(MODULE, default_set=False)
        yield from wait_until(viewer_ready, 'Viewer did not recover after removing controlled import failure')
        check('re-enable recovers after dependency failure is removed', viewer_ready())
        check('re-enable keeps working-folder choice', not entry.state.get('chooser_shown'))
        check('successful activation retains viewer for cleanup', entry._viewer_module is sys.modules[MODULE + '.viewer'])
        attempts.clear()
        errors.clear()
        importlib.import_module = unavailable_viewer
        try:
            addon_utils.disable(MODULE, default_set=False, handle_error=lambda exc: errors.append(str(exc)))
        finally:
            importlib.import_module = original_import
        check('successful viewer cleanup also avoids importing', not attempts and not errors)
        check('successful viewer cleanup releases retained reference', entry._viewer_module is None and not hasattr(bpy.types.Scene, 'frelled'))
        addon_utils.enable(MODULE, default_set=False)
        yield from wait_until(viewer_ready, 'Viewer did not reactivate after cached cleanup')
        save_enabled_preferences()
    elif MODE in ('persistence', 'verify-persistence'):
        if MODE == 'persistence':
            prefs_file = JOB / 'p/resources/config/userpref.blend'
            previous_time = prefs_file.stat().st_mtime_ns
            # Deliberately exercise Blender's default autosave in this asserted isolated profile.
            bpy.context.preferences.use_preferences_save = True
            check('native installation for persistence check', bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
                filepath=os.environ['FRELLED_STAGE45_ARCHIVE'], repo='user_default', enable_on_install=True) == {'FINISHED'})
            deadline = time.monotonic()+15
            while prefs_file.stat().st_mtime_ns == previous_time and time.monotonic()<deadline:
                yield .3
            check('Blender automatically saves enabled extension', prefs_file.stat().st_mtime_ns > previous_time)
        yield 1.5
        check('enabled extension preference survives without manual save', MODULE in bpy.context.preferences.addons)
        entry = importlib.import_module(MODULE + '.extension_entry')
        if MODE == 'persistence':
            yield from wait_until(lambda: entry.state.get('chooser_shown'), 'First-run setup did not appear')
            key('ESC')
            yield .3
            bpy.ops.frelled.extension_working_folder('EXEC_DEFAULT', directory=str(JOB / 'w'))
        yield from wait_until(viewer_ready, 'Saved enabled extension did not activate')
        yield from wait_until(lambda: bpy.context.scene.get('frelled_viewer'), 'Saved enabled extension did not open FRELLED')
        check('working folder persisted without scripted preference save', entry.state.get('workspace') == str(JOB / 'w'))
        if MODE == 'verify-persistence':
            check('restart does not repeat setup after automatic preference save', not entry.state.get('chooser_shown'))
    elif MODE == 'quick-install':
        check('native direct install for focused lifecycle checks', bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
            filepath=os.environ['FRELLED_STAGE45_ARCHIVE'], repo='user_default', enable_on_install=True) == {'FINISHED'})
        yield 1.5
        entry = importlib.import_module(MODULE + '.extension_entry')
        yield from wait_until(lambda: entry.state.get('chooser_shown'), 'First-run chooser did not appear')
        key('ESC')
        yield .3
        check('workspace selected through setup operator', bpy.ops.frelled.extension_working_folder('EXEC_DEFAULT', directory=str(JOB / 'w')) == {'FINISHED'})
        yield from wait_until(lambda: bpy.context.scene.get('frelled_viewer'), 'FRELLED did not open after setup')
        yield .5
        check('FRELLED opens after setup', bpy.context.scene.get('frelled_viewer'))
        viewer = importlib.import_module(MODULE + '.viewer')
        viewer.project_folder.set_directory(bpy.context.scene, str(JOB / 'Project'), adopt=False)
        check('focused saved project created', viewer.saving.save_project(str(JOB / 'Project/Science.blend'), show_save_modified_images_dialog=False) == {'FINISHED'})
        save_enabled_preferences()
        (JOB / 'retained-files.json').write_text(json.dumps(retained_hashes()), encoding='utf-8')
    elif MODE == 'install':
        bpy.context.scene['stage45_unsaved'] = 'preserve me'
        with bpy.context.temp_override(**view()):
            bpy.ops.mesh.primitive_cube_add()
            bpy.ops.ed.undo_push(message='Stage 45 unsaved Blender work')
        yield .2
        check('pre-existing unsaved scene', bpy.data.is_dirty)
        result = bpy.ops.extensions.package_install_files('EXEC_DEFAULT',
            filepath=os.environ['FRELLED_STAGE45_ARCHIVE'], repo='user_default', enable_on_install=True)
        check('Preferences Install from Disk operator succeeded', result == {'FINISHED'})
        yield 1.5
        extension = importlib.import_module(MODULE)
        entry = importlib.import_module(MODULE + '.extension_entry')
        check('direct lifecycle selected', extension.direct_install)
        if (Path(entry.__file__).parent / 'HTML_Manual/index.html').is_file():
            from types import SimpleNamespace
            from unittest.mock import patch
            local_manual = Path(entry.__file__).resolve().parent / 'HTML_Manual/index.html'
            check('Help manual uses installed offline entry', entry.manual_url() == local_manual.as_uri())
            with patch.object(Path, 'is_file', return_value=False):
                check('Help manual falls back to public online manual', entry.manual_url() == 'https://RhysyT.github.io/FRELLED_6_Beta/')
            links, labels = {}, []
            class MenuLayout:
                def label(self, *, text):
                    labels.append(text)
                def operator(self, name, **kwargs):
                    result = SimpleNamespace(operator=name)
                    links[kwargs.get('text', name)] = result
                    return result
                def separator(self):
                    pass
            entry.draw_help(SimpleNamespace(layout=MenuLayout()), bpy.context)
            if hasattr(entry, 'FRELLED_OT_open_manual'):
                check('Help menu uses FRELLED manual operator', 'frelled.open_manual' in links)
                check('Help menu uses FRELLED issue operator', 'frelled.report_issue' in links)
                check('Open interface is last in FRELLED group', list(links)[-1] == 'frelled.open_interface')
            else:
                check('Help menu links to offline FRELLED manual', links['FRELLED manual'].url == local_manual.as_uri())
                check('Report FRELLED issue links to FRELLED GitHub', links['Report a FRELLED issue'].url == 'https://github.com/RhysyT/FRELLED_6_Beta/issues')
            check('Help keeps separate FRELLED and Blender groups', labels == ['FRELLED', 'Blender'])
        deadline = time.monotonic()+10
        while not entry.state.get('chooser_shown') and time.monotonic()<deadline:
            yield .3
        check('first activation asks for a working folder', entry.state.get('chooser_shown'))
        check('viewer not initialised before workspace confirmation', not hasattr(bpy.types.Scene, 'frelled'))
        capture('first-folder-dialog')
        key('ESC')
        yield .5
        check('folder cancellation handled', entry.state.get('chooser_cancelled'))
        check('cancel did not save a workspace', not (entry.settings_directory() / 'workspace.json').exists())
        check('cancel retains unsaved scene', bpy.context.scene.get('stage45_unsaved') == 'preserve me')
        entry.state['workspace'] = str(JOB / 'w')
        bpy.ops.frelled.open_interface()
        yield .8
        key('RET')
        deadline = time.monotonic()+15
        while not entry.state.get('layout_open_result') and time.monotonic()<deadline:
            yield .3
        check('native folder confirmation saved workspace', (entry.settings_directory() / 'workspace.json').is_file())
        check('layout replacement requested native unsaved confirmation', entry.state.get('unsaved_before_open')
              and entry.state.get('layout_open_result') in (['RUNNING_MODAL'], ['INTERFACE']))
        check('unsaved scene retained while native replacement prompt is open', bpy.context.scene.get('stage45_unsaved') == 'preserve me')
        yield .5
        capture('unsaved-work-dialog')
        key('ESC')
        yield .8
        check('cancelling layout replacement retains Blender work', bpy.context.scene.get('stage45_unsaved') == 'preserve me')
        bpy.ops.wm.save_as_mainfile(filepath=str(JOB / 'ordinary.blend'), check_existing=False)
        yield .5
        bpy.ops.frelled.open_interface()
        yield 2
        check('FRELLED layout opened', bpy.context.scene.get('frelled_viewer'))
        check('new viewer has no installation save path', not bpy.data.filepath)
        check('Blender 2.7 keymap selected', bpy.context.window_manager.keyconfigs.active.name == 'Blender_27x')
        viewer = importlib.import_module(MODULE + '.viewer')
        check('production viewer registered', viewer._registered)
        check('no source namespace aliases', 'viewer' not in sys.modules and 'frelled_animation' not in sys.modules)
        check('working paths selected', Path(os.environ['FRELLED_WORK_DIR']) == JOB / 'w/Work')
        check('durable image repository selected', Path(os.environ['FRELLED_IMAGE_REPOSITORY']) == JOB / 'w/Image Repository')
        import astropy
        import scipy
        import numpy as np
        from astropy.io import fits
        check('scientific libraries managed by Blender', all('plain-extensions' in m.__file__ for m in (astropy, scipy)))
        scene = bpy.context.scene
        # Small real FITS cube: independent numerical map reference and fast workers.
        z,y,x = np.mgrid[:6,:10,:12]
        data = (10*np.exp(-((x-5.5)**2/10+(y-4.5)**2/8+(z-2.5)**2/3))).astype('f4')
        header = fits.Header({'CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CTYPE3':'VRAD',
            'CUNIT1':'deg','CUNIT2':'deg','CUNIT3':'m/s','CRPIX1':6.,'CRPIX2':5.,'CRPIX3':1.,
            'CRVAL1':12.,'CRVAL2':30.,'CRVAL3':1000.,'CDELT1':-.01,'CDELT2':.01,'CDELT3':100.,
            'BUNIT':'Jy/beam','BMAJ':.02,'BMIN':.02,'RESTFRQ':1420405750.})
        fits.writeto(JOB / 'cube.fits', data, header)
        viewer.project_folder.set_directory(scene, str(JOB / 'Project'), adopt=False)
        scene.frelled.filepath = str(JOB / 'cube.fits')
        scene.frelled.data_min, scene.frelled.data_max = 0.,10.
        scene.frelled.opacity = .4
        viewer.jobs.default_workers = lambda: 1
        viewer.jobs.start_job(scene, 'auto', reuse_location='KEEP')
        while viewer.jobs.active:
            yield .15
        check('FITS loaded by installed scientific worker', bool(scene.get('frelled_dataset')))
        scene.frelled_regions.shape = 'WHOLE_CUBE'
        with bpy.context.temp_override(**view()):
            owner = viewer.regions.add(bpy.context)
            maps = importlib.import_module(MODULE + '.viewer.maps')
            check('peak map generated', maps.generate(bpy.context, 'PEAK') == 1)
        ob = maps.objects(scene, 'PEAK')[0]
        image = ob.data.materials[0].node_tree.nodes['Map'].image
        stats = json.loads(ob['frelled_map_stats'])
        low,high = stats['low'],stats['high']
        expected = data[low[2]:high[2],low[1]:high[1],low[0]:high[0]].max(axis=0)
        actual = np.array(image.pixels[:], dtype='f4').reshape(image.size[1],image.size[0],4)[:,:,0]
        actual = actual*stats['texture_scale']+stats['texture_origin']
        np.testing.assert_allclose(actual, expected, rtol=2e-6, atol=2e-6)
        check('peak map agrees with independent FITS maximum', True)
        scene['stage45_saved'] = 'direct install'
        check('ordinary project save succeeds', viewer.saving.save_project(str(JOB / 'Project/Science.blend'),
              show_save_modified_images_dialog=False) == {'FINISHED'})
        check('direct saves do not generate scripted launchers', not list((JOB / 'Project').glob('Open_*.cmd')))
        check('saved project has no startup scripts', not list(bpy.data.texts))
        capture('installed-viewer')
        bpy.ops.wm.call_menu(name='TOPBAR_MT_help')
        yield .4
        capture('help-menu')
        key('ESC')
        yield .3
        # Prove installed animation workers receive the running Blender executable.
        client = importlib.import_module(MODULE + '.frelled_animation.client')
        check('animation discovers current Blender', client.blender_binary() == Path(bpy.app.binary_path).resolve())
        config = dict(viewer=str(JOB / 'Project/Science.blend'), project=str(JOB / 'Project'), region=owner.name,
            product=None, image=dict(width=160,height=120),
            start=dict(frame=1, display=dict(opacity=.1,base_colour=[.2,.5,1.])),
            end=dict(frame=2, display=dict(opacity=.8,base_colour=[1.,.3,.1])),
            output=dict(path=str(JOB / 'Project/Movies/tiny.png'),format='PNG'))
        handle = client.Job(dict(operation='prepare', config=config, destination=str(JOB / 'Project/Animations/A')))
        active_jobs.append(handle)
        while handle.poll() is None:
            yield .2
        check('animation preparation through direct install', handle.result.get('success'))
        handle = client.run(handle.result['package'])
        active_jobs.append(handle)
        while handle.poll() is None:
            yield .2
        check('two-frame installed animation succeeds', handle.result.get('success') and handle.result['frames'] == 2)
        check('animation retains installed namespace', handle.result['runtime']['viewer_module'] == MODULE + '.viewer')
        check('animation workers clean their transient resources', all(not (h.directory / 'transient').exists() for h in active_jobs))
        save_enabled_preferences()
        (JOB / 'retained-files.json').write_text(json.dumps(retained_hashes()), encoding='utf-8')
    elif MODE == 'reopen':
        yield 1.5
        entry = importlib.import_module(MODULE + '.extension_entry')
        yield from wait_until(viewer_ready, 'Viewer did not activate after restart')
        check('restart does not ask for working folder', not entry.state.get('chooser_shown'))
        check('restart restores configured workspace', entry.state.get('workspace') == str(JOB / 'w'))
        bpy.ops.wm.open_mainfile(filepath=str(JOB / 'Project/Science.blend'), use_scripts=False)
        yield 2
        scene = bpy.context.scene
        check('ordinary File Open restores project', scene.get('stage45_saved') == 'direct install' and scene.get('frelled_dataset'))
        check('saved scientific settings restored', scene.frelled.opacity > 0)
        maps = importlib.import_module(MODULE + '.viewer.maps')
        check('saved map restored', len(maps.objects(scene, 'PEAK')) == 1)
        images = [im for im in bpy.data.images if im.get('frelled_owner') and im.filepath]
        check('saved cube images resolve', bool(images) and all(Path(bpy.path.abspath(im.filepath)).is_file() and len(im.pixels)>0 for im in images))
        capture('reopened-project')
    elif MODE == 'lifecycle':
        yield 1.5
        entry = importlib.import_module(MODULE + '.extension_entry')
        yield from wait_until(viewer_ready, 'Viewer did not activate for lifecycle checks')
        workspace = entry.settings_directory() / 'workspace.json'
        saved = workspace.read_bytes()
        viewer = importlib.import_module(MODULE + '.viewer')
        for iteration in range(3):
            original_keymap = entry._preferences['keymap']
            original_environment = dict(entry._environment)
            addon_utils.disable(MODULE, default_set=False)
            yield .3
            check('disable removes viewer RNA ' + str(iteration), not hasattr(bpy.types.Scene, 'frelled') and not viewer._registered)
            check('disable removes entry RNA ' + str(iteration), not hasattr(bpy.types, 'FRELLED_OT_open_interface'))
            check('disable restores previous keymap ' + str(iteration), bpy.context.window_manager.keyconfigs.active.name == original_keymap)
            check('disable restores environment ' + str(iteration), all(os.environ.get(k) == v for k,v in original_environment.items()))
            addon_utils.enable(MODULE, default_set=False)
            yield from wait_until(viewer_ready, 'Viewer did not reactivate')
            check('re-enable registers viewer ' + str(iteration), viewer._registered)
            check('re-enable does not show folder prompt ' + str(iteration), not entry.state.get('chooser_shown'))
            check('workspace setting preserved ' + str(iteration), workspace.read_bytes() == saved)
        save_enabled_preferences()
    elif MODE == 'source':
        yield 1.5
        source = sys.modules.get('viewer')
        check('development blend activates external source', source is not None and source._registered)
        check('source path remains authoritative', Path(source.__file__).resolve() == Path(__file__).resolve().parents[1] / 'FRELLED 6/viewer/__init__.py')
        installed = sys.modules.get(MODULE + '.viewer')
        check('installed viewer does not take over source', installed is None or not installed._registered)
        check('source viewer has FRELLED layout', bpy.context.scene.get('frelled_viewer'))
    elif MODE == 'legacy':
        yield 1.5
        yield from wait_until(viewer_ready, 'Legacy viewer did not activate')
        extension = importlib.import_module(MODULE)
        check('isolated launcher keeps original lifecycle', not extension.direct_install)
        check('isolated launcher registers production viewer', extension.viewer._registered)
        check('isolated launcher keeps pre-load handler', extension.before_load in bpy.app.handlers.load_pre)
        check('direct first-run entry is not activated', MODULE + '.extension_entry' not in sys.modules)
    elif MODE in ('update', 'reinstall'):
        yield 1.5
        if MODE == 'update':
            yield from wait_until(viewer_ready, 'Viewer did not activate before update')
        archive = os.environ['FRELLED_STAGE45_UPDATE' if MODE == 'update' else 'FRELLED_STAGE45_ARCHIVE']
        result = bpy.ops.extensions.package_install_files('EXEC_DEFAULT', filepath=archive,
            repo='user_default', enable_on_install=True)
        check(MODE + ' through Preferences operator', result == {'FINISHED'})
        yield 2
        entry = importlib.import_module(MODULE + '.extension_entry')
        if MODE == 'reinstall':
            deadline = time.monotonic()+10
            while not entry.state.get('chooser_shown') and time.monotonic()<deadline:
                yield .3
            check('reinstall is a new first run after Blender removes extension settings', entry.state.get('chooser_shown'))
            key('ESC')
            yield .3
            bpy.ops.frelled.extension_working_folder('EXEC_DEFAULT', directory=str(JOB / 'w'))
            yield 2
        deadline = time.monotonic()+15
        while not importlib.import_module(MODULE + '.viewer')._registered and time.monotonic()<deadline:
            yield .3
        if MODE == 'update':
            check('update does not repeat folder setup', not entry.state.get('chooser_shown'))
        check(MODE + ' restores viewer', importlib.import_module(MODULE + '.viewer')._registered)
        check(MODE + ' preserves project and workspace', retained_hashes() == json.loads((JOB / 'retained-files.json').read_text()))
        save_enabled_preferences()
    elif MODE == 'verify-update':
        yield 1.5
        yield from wait_until(viewer_ready, 'Updated viewer did not activate after restart')
        import tomllib
        extension = importlib.import_module(MODULE)
        manifest = Path(extension.__file__).with_name('blender_manifest.toml')
        check('updated version installed after fresh restart', tomllib.loads(manifest.read_text())['version'] == os.environ['FRELLED_STAGE45_NEXT_VERSION'])
        check('updated viewer activates', extension.viewer._registered)
        check('update retains project and workspace bytes', retained_hashes() == json.loads((JOB / 'retained-files.json').read_text()))
    elif MODE == 'remove':
        yield 1.5
        yield from wait_until(viewer_ready, 'Viewer did not activate before removal')
        index = next(i for i,r in enumerate(bpy.context.preferences.extensions.repos) if r.module == 'user_default')
        check('uninstall through Preferences operator', bpy.ops.extensions.package_uninstall('EXEC_DEFAULT',
              repo_index=index, pkg_id='frelled') == {'FINISHED'})
        check('uninstall removes viewer RNA', not hasattr(bpy.types.Scene, 'frelled'))
        check('uninstall retains project', retained_hashes(False) == retained_reference(False))
        check('native uninstall removes extension settings', not retained_files()[1].exists())
        check('native uninstall retains working directory', (JOB / 'w/Work').is_dir() and (JOB / 'w/Image Repository').is_dir())
        bpy.ops.wm.save_userpref()
    elif MODE == 'verify-remove':
        yield 1
        from importlib.metadata import distributions
        managed = JOB / 'plain-extensions/.local/lib/python3.13/site-packages'
        check('extension absent after removal restart', not (JOB / 'plain-extensions/user_default/frelled').exists())
        check('loaded native dependencies cleaned on fresh restart', not list(distributions(path=[str(managed)])))
        check('removal preserves project', retained_hashes(False) == retained_reference(False))
        check('removal preserves working directory', (JOB / 'w/Work').is_dir() and (JOB / 'w/Image Repository').is_dir())


if MODE == 'setup':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == JOB / 'p/resources/config'
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    check('default local extension repository exists', any(r.module == 'user_default' and not r.use_remote_url for r in bpy.context.preferences.extensions.repos))
    bpy.ops.wm.save_userpref()
    (JOB / 'setup.json').write_text(json.dumps(dict(passed=True, checks=checks)), encoding='utf-8')
else:
    bpy.context.preferences.use_preferences_save = False
    flow = exercise()

    @persistent
    def tick():
        try:
            assert time.monotonic()-started < 420, 'Direct installation check timed out'
            return next(flow)
        except StopIteration:
            return finish()
        except Exception:
            return finish(traceback.format_exc())

    bpy.app.timers.register(tick, first_interval=.5, persistent=True)
