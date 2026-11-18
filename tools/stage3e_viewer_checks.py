"""Test-only observers around unmodified full-viewer and spectrum implementations."""
import json
import os
from pathlib import Path
import sys
import time
import traceback

JOB = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
BUNDLE = Path(os.environ['FRELLED_STAGE3E_BUNDLE']).resolve()
SOURCE = BUNDLE / 'source/FRELLED 6'
SITE = Path(os.environ['FRELLED_STAGE3E_SITE']) if 'FRELLED_STAGE3E_SITE' in os.environ else None


def write(name, value):
    path = JOB / (name+'.json')
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='ascii')
    temporary.replace(path)


def canonical(path):
    value = os.path.realpath(path)
    return Path(value[4:] if value.startswith('\\\\?\\') else value)


def worker():
    # The real bootstrap has already completed the containment handshake.
    import types
    package = types.ModuleType('viewer')
    package.__path__ = [str(SOURCE / 'viewer')]
    sys.modules['viewer'] = package
    # Importing spectrum_job as a module must share the already-completed gate,
    # exactly as executing its script through the maintained bootstrap does.
    sys.modules['viewer.worker_bootstrap'] = sys.modules['worker_bootstrap']
    case = os.environ['FRELLED_INTEGRATION_CASE']
    if case == 'cancel-extraction':
        # Deterministic cancellation before the first extraction. No timed race.
        write(case, dict(ready=True, pid=os.getpid()))
        while True:
            time.sleep(.1)
    import numpy as np
    from astropy.io import fits
    from PySide6 import QtCore, QtWidgets
    from viewer import spectrum_plot_window as window_module
    original = window_module.SpectrumWindow.__init__

    def observed(self, entries, directory):
        original(self, entries, directory)
        app = QtWidgets.QApplication.instance()
        app.setOrganizationName('FRELLED-Stage3E-Experimental')
        app.setApplicationName('M33-Integration-'+JOB.name)
        QtCore.QSettings.setDefaultFormat(QtCore.QSettings.Format.IniFormat)
        QtCore.QSettings.setPath(QtCore.QSettings.Format.IniFormat, QtCore.QSettings.Scope.UserScope, str(JOB / 'qt-settings'))

        def inspect():
            try:
                assert len(entries) == 1
                result = entries[0].result
                with fits.open(BUNDLE / 'inputs/M33.fits', memmap=True) as hdus:
                    # Independent arithmetic for the selected 3x3 box, all 80 channels.
                    block = np.asarray(hdus[0].data[:, 134:137, 149:152], dtype=np.float64)
                    expected = np.nanmean(block, axis=(1, 2))
                assert np.array_equal(result.channels, np.arange(1, 81))
                error = float(np.max(np.abs(result.extracted-expected)))
                np.testing.assert_allclose(result.extracted, expected, rtol=2e-6, atol=2e-6)
                np.testing.assert_array_equal(result.display, result.extracted)
                self.canvas.draw()
                # This is the actual window created by spectrum_job's graphical route.
                assert self.isVisible()
                assert QtCore.qVersion() == '6.9.3'
                platform_name = app.platformName()
                assert platform_name == ('windows' if os.name == 'nt' else 'xcb'), platform_name
                assert canonical(window_module.__file__) == SOURCE / 'viewer/spectrum_plot_window.py'
                assert canonical(QtCore.__file__).is_relative_to(canonical(SITE))
                assert sys.flags.isolated and 'bpy' not in sys.modules
                cursor_paths = []
                if os.name != 'nt':
                    cursor_paths = sorted({line.split(maxsplit=5)[5] for line in Path('/proc/self/maps').read_text().splitlines()
                                           if 'libxcb-cursor.so' in line})
                    assert cursor_paths and all(Path(p).resolve() == JOB / 'lib/libxcb-cursor.so.0' for p in cursor_paths)
                from viewer.spectrum_plot import save_figure
                save_figure(self.canvas.figure, JOB / (case+'-spectrum.png'))
                assert self.grab().save(str(JOB / (case+'-window.png')))
                write(case, dict(passed=True, qt_platform=platform_name, qt_version=QtCore.qVersion(),
                    channels=len(expected), max_absolute_error=error, weighting='average', box_zero_based=[149, 151, 134, 136],
                    module=str(window_module.__file__), qt_module=str(QtCore.__file__), pid=os.getpid(),
                    private_cursor_paths=cursor_paths))
                if case == 'normal-close':
                    QtCore.QTimer.singleShot(4000, self.close)
            except Exception:
                write(case, dict(passed=False, error=traceback.format_exc()))
                self.close()
        QtCore.QTimer.singleShot(1200, inspect)

    window_module.SpectrumWindow.__init__ = observed
    from viewer import spectrum_job
    sys.argv = [str(SOURCE / 'viewer/spectrum_job.py'), *sys.argv[sys.argv.index('--directory'):]]
    return spectrum_job.main()


def preferences():
    import bpy
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()


def preload():
    import bpy
    import site
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    site.addsitedir(str(SITE))


def driver():
    sys.path.insert(0, str(SOURCE / 'viewer'))
    from process_tree import ProcessTree
    tree = ProcessTree(8)
    argv = [sys.argv[-1], '--offline-mode', '--enable-autoexec', '--window-geometry', '60', '60', '1400', '1000',
            '--python-exit-code', '1', '--python', str(BUNDLE / 'viewer_checks.py'),
            str(SOURCE / 'FRELLED_v6.0.0_dev.blend'),
            '--python', str(BUNDLE / 'viewer_checks.py'), '--']
    result = {}
    with (JOB / 'viewer.log').open('w', encoding='utf-8') as log:
        try:
            process = tree.start(argv, log)
            result['viewer_exit_code'] = process.wait(timeout=300)
            tree.stop()
            result['outer_tree_empty'] = tree.counts()[0] == 0
        finally:
            tree.close()
            write('outer-tree', result)
    return 0 if result.get('viewer_exit_code') == 0 and result.get('outer_tree_empty') else 1


def viewer_check():
    import bpy
    import site
    import numpy as np
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    # Experimental wrapper: expose the fresh extension-like private site for
    # Blender imports. This does not implement the future installed extension.
    site.addsitedir(str(SITE))
    assert not bpy.app.background
    assert Path(bpy.data.filepath).resolve() == SOURCE / 'FRELLED_v6.0.0_dev.blend'
    startup = bpy.data.texts['FRELLED_startup.py'].as_string()
    assert startup.strip() == (SOURCE / 'viewer/startup.py').read_text(encoding='utf-8').strip()
    assert 'viewer' in sys.modules, 'The trusted embedded startup did not run'
    import viewer
    from viewer import jobs, modes, regions, runtime, spectrum_ui as ui, spectrum_job, project_folder, runtime_locations
    assert viewer._registered
    assert Path(viewer.__file__).resolve() == SOURCE / 'viewer/__init__.py'
    scene = bpy.context.scene
    assert scene.get('frelled_viewer') and not scene.objects
    assert not scene.frelled_project.directory and not scene.frelled.filepath
    # A source-viewer experiment has no registered dependency extension. Keep
    # wheels outside Blender's managed .local tree, which it prunes at shutdown.
    # Supply the explicit test site through the maintained worker bootstrap.
    assert runtime_locations.dependency_sites() == ()
    runtime_locations.dependency_sites = lambda: (SITE,)
    import astropy
    assert canonical(astropy.__file__).is_relative_to(canonical(SITE))
    project_folder.set_directory(scene, str(JOB / 'Project'), adopt=False)
    scene.frelled.filepath = str(BUNDLE / 'inputs/M33.fits')
    scene.frelled_analysis.filepath = scene.frelled.filepath
    scene.frelled_analysis.convention = 'FELO'
    scene.frelled_analysis.rest_frequency = '1420.40575 MHz'
    # Keep this integration run small. Multiprocessing was covered in Stage 3C.
    jobs.default_workers = lambda: 1
    runtime.setup()
    report = dict(passed=False, checks={'full_viewer_startup': True}, source=str(SOURCE),
                  startup='Exact embedded template startup, trusted auto-execution after private-site setup')
    original_command = runtime_locations.worker_command
    original_tree = ui.ProcessTree
    processes = []
    trees = []
    case = 'normal-close'

    def command(script, *args, **kwargs):
        if script == 'spectrum_job.py':
            script = BUNDLE / 'viewer_checks.py'
            args = ('--worker', *args)
        return original_command(script, *args, **kwargs)

    class ObservedTree(original_tree):
        def stop(self):
            super().stop()
            self.stopped_empty = self.counts()[0] == 0

        def start(self, argv, log, **kwargs):
            parent = kwargs.pop('env', os.environ)
            env = {k:v for k,v in parent.items() if not k.startswith(('QT_', 'QML'))}
            env.update(QT_API='pyside6', FRELLED_INTEGRATION_CASE=case,
                       QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'xcb')
            if os.name != 'nt':
                prior = env.get('LD_LIBRARY_PATH', '')
                env['LD_LIBRARY_PATH'] = str(JOB / 'lib')+(':'+prior if prior else '')
            process = super().start(argv, log, env=env, **kwargs)
            processes.append(process)
            trees.append(self)
            return process

    runtime_locations.worker_command = command
    ui.ProcessTree = ObservedTree
    started = time.monotonic()
    state = 'load'
    directory = None

    def check(name, value):
        assert value, name
        report['checks'][name] = True

    def launch(next_case):
        nonlocal case, directory
        case = next_case
        check('operator_'+case, bpy.ops.frelled.spectrum_run(save_mode='full') == {'FINISHED'})
        directory = Path(scene.frelled_spectrum.directory)

    def finish(error=None):
        if error:
            report['error'] = error
        try:
            if ui.active:
                ui.cancel()
            if jobs.active:
                jobs.cancel_job()
            check('no_worker_left', all(p.poll() is not None for p in processes))
            check('no_qt_in_blender', not any(n.startswith(('PySide6', 'shiboken6')) for n in sys.modules))
            viewer.unregister()
        except Exception:
            report['cleanup_error'] = traceback.format_exc()
        report['passed'] = not report.get('error') and not report.get('cleanup_error')
        write('integration', report)
        bpy.ops.wm.quit_blender()

    def tick():
        nonlocal state
        try:
            assert time.monotonic()-started < 240, ('Integration timeout', state)
            if state == 'load':
                if jobs.active or modes.active_build:
                    return .2
                check('M33_preview_loaded', bool(scene.get('frelled_dataset')) and len(scene.objects) > 0)
                images = [im for im in bpy.data.images if im.get('frelled_owner')
                          and not im.get('frelled_palette') and im.filepath]
                report['image_paths'] = [str(canonical(im.filepath)) for im in images]
                check('preview_images_private', bool(images) and all(canonical(im.filepath).is_relative_to(JOB) for im in images))
                region = regions.create(bpy.context, 'M33_001', 'CUBOID', (150.5, 20., 135.5), np.diag([3., 30., 3.]))
                for ob in scene.objects:
                    ob.select_set(False)
                region.select_set(True)
                bpy.context.view_layer.objects.active = region
                p = scene.frelled_spectrum
                p.weighting = 'average'; p.width = 3; p.baseline_selection = 'NONE'
                p.x_axis = 'CHANNEL'; p.x_auto = False; p.x_min = 1; p.x_max = 80
                p.mask_auto = False; p.position_fit = False; p.hanning = '0'; p.pre_hanning = 0
                p.plot_mode = 'graphical'
                launch('normal-close')
                state = 'normal'
            elif state in ('normal', 'blender'):
                observer = JOB / (case+'.json')
                if observer.is_file():
                    check(case+'_real_spectrum_matches_FITS', json.loads(observer.read_text())['passed'])
                    if state == 'normal' and not (JOB / 'viewer-startup.png').exists():
                        bpy.ops.screen.screenshot(filepath=str(JOB / 'viewer-startup.png'))
                    if state == 'blender':
                        check('close_plot_operator', bpy.ops.frelled.spectrum_cancel() == {'FINISHED'})
                        check('closed_plot_process_stopped', processes[-1].poll() is not None and ui.active is None)
                        check('closed_plot_tree_empty', trees[-1].stopped_empty)
                        check('closed_plot_retains_science', spectrum_job.read_status(directory)['status'] == 'complete')
                        launch('cancel-extraction')
                        state = 'cancel'
                        return .2
                if state == 'normal' and ui.active is None:
                    check('normal_window_observed', observer.is_file() and json.loads(observer.read_text())['passed'])
                    check('normal_worker_exit_zero', processes[-1].returncode == 0)
                    check('normal_preview_closed', json.loads((directory / 'plot-preview-status.json').read_text())['status'] == 'closed')
                    check('full_science_saved', any((JOB / 'Project/Mbspect/M33_001/Results').glob('*_logspec.txt')))
                    launch('blender-close')
                    state = 'blender'
                elif state == 'blender' and ui.active is None:
                    raise AssertionError('Spectrum worker exited before the Blender close action. See worker.log.')
            elif state == 'cancel':
                if not (JOB / 'cancel-extraction.json').is_file():
                    return .2
                check('cancel_operator', bpy.ops.frelled.spectrum_cancel() == {'FINISHED'})
                check('cancel_worker_stopped', processes[-1].poll() is not None and ui.active is None)
                check('cancel_tree_empty', trees[-1].stopped_empty)
                check('cancel_status', spectrum_job.read_status(directory)['status'] == 'cancelled')
                check('cancel_no_pending_products', not list(directory.glob('.pending-*')))
                finish()
                return None
        except Exception:
            finish(traceback.format_exc())
            return None
        return .2

    jobs.start_job(scene, 'preview')
    bpy.app.timers.register(tick, first_interval=1.)


if __name__ == '__main__':
    if '--driver' in sys.argv:
        raise SystemExit(driver())
    elif '--worker' in sys.argv:
        if os.name != 'nt':
            import resource
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        raise SystemExit(worker())
    elif '--preferences' in sys.argv:
        preferences()
    else:
        try:
            import bpy
            if not bpy.data.filepath:
                preload()
            else:
                viewer_check()
        except Exception:
            write('integration', dict(passed=False, error=traceback.format_exc()))
            raise
