"""Qt candidate probes using unchanged Stage 3C plotting source."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
import types

JOB = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
BASE = Path(os.environ['FRELLED_STAGE3C_BUNDLE']).resolve()
BUNDLE = Path(os.environ['FRELLED_STAGE3D_BUNDLE']).resolve()
MANIFEST = json.loads((BUNDLE / 'manifest.json').read_text())
SOURCE = BASE / 'source/FRELLED 6'
SITE = Path(os.environ['BLENDER_USER_EXTENSIONS']) / '.local/lib/python3.13/site-packages'


def base_helper():
    spec = importlib.util.spec_from_file_location('base_checks', BASE / 'checks.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def write(name, value):
    base_helper().write(JOB / name, value)


def prepare():
    helper = base_helper()
    helper.prepare()
    shutil.copyfile(JOB / 'wheel-extraction.json', JOB / 'base-wheel-extraction.json')
    helper.BUNDLE = BUNDLE
    helper.MANIFEST = MANIFEST
    helper.prepare()
    shutil.copyfile(JOB / 'wheel-extraction.json', JOB / 'qt-wheel-extraction.json')


def imports():
    from importlib import metadata
    from PySide6 import QtCore, QtGui, QtWidgets
    import PySide6, shiboken6
    helper = base_helper()
    observed = {name: metadata.version(name) for name in MANIFEST['packages']}
    assert all(v == MANIFEST['candidate_qt'] for v in observed.values()), observed
    assert QtCore.qVersion() == MANIFEST['candidate_qt']
    assert 'bpy' not in sys.modules and sys.flags.isolated
    for module in (PySide6, shiboken6, QtCore, QtGui, QtWidgets):
        assert helper.canonical(module.__file__).is_relative_to(helper.canonical(SITE)), module.__file__
    info = dict(passed=True, versions=observed, runtime_qt=QtCore.qVersion(),
        module_origins={m.__name__:m.__file__ for m in (PySide6, shiboken6, QtCore, QtGui, QtWidgets)},
        plugin_path=QtCore.QLibraryInfo.path(QtCore.QLibraryInfo.LibraryPath.PluginsPath), ldd={})
    if sys.platform.startswith('linux') and shutil.which('ldd'):
        for name, path in [('QtCore', Path(QtCore.__file__).parent / 'Qt/lib/libQt6Core.so.6'),
                           ('xcb', Path(info['plugin_path']) / 'platforms/libqxcb.so')]:
            result = subprocess.run(['ldd', str(path)], text=True, capture_output=True, timeout=15)
            text = result.stdout + result.stderr
            info['ldd'][name] = dict(returncode=result.returncode, text=text,
                missing=[line.strip() for line in text.splitlines() if 'not found' in line])
    write('imports.json', info)


def gui(mode):
    # A failed native plugin should yield a small diagnostic report, not a core.
    if os.name == 'posix':
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    from PySide6 import QtCore, QtWidgets
    import numpy as np
    helper = base_helper(); helper.namespace()
    from viewer.spectrum_plot import PlotEntry, PlotOptions, save_figure
    from viewer.spectrum_plot_window import SpectrumWindow
    output = helper.owned(JOB / mode); output.mkdir(exist_ok=True)
    app = QtWidgets.QApplication([])
    app.setOrganizationName('FRELLEDStage3DExperiment'); app.setApplicationName('QtCandidateProbe')
    QtCore.QSettings.setDefaultFormat(QtCore.QSettings.Format.IniFormat)
    QtCore.QSettings.setPath(QtCore.QSettings.Format.IniFormat, QtCore.QSettings.Scope.UserScope, str(output / 'settings'))
    x = np.linspace(-100, 100, 101)
    result = types.SimpleNamespace(coordinates=x, display=np.exp(-.5*(x/25)**2), baseline=np.zeros_like(x),
        measurements=dict(available=False, coordinate_unit='km/s'), position_fit=dict(enabled=False),
        metadata=dict(intensity_unit='Jy/beam', coordinate_unit='km/s', spectral_kind='VRAD',
            spectral_type='VRAD', kind='VRAD', convention='radio', initial_sky_degrees=(23.,31.),
            job_label='Isolated Qt candidate ' + MANIFEST['candidate_qt'], request=dict(
                baseline_enabled=False, subtract_for_display=True, masks=[], profile=None,
                spectral_range=None, weighting='point')))
    entries = [PlotEntry('Demonstration region A', result, PlotOptions()),
               PlotEntry('Demonstration region B', result, PlotOptions())]
    window = SpectrumWindow(entries, output)
    window.show()
    state = dict(passed=False, mode=mode, qt_platform=app.platformName(),
        screenshot=str(output / 'spectrum-window.png'), native_file_dialog_tested=False)

    def inspect():
        try:
            app.processEvents(); assert window.isVisible()
            if mode == 'native':
                assert app.platformName() in ('windows', 'xcb', 'wayland'), app.platformName()
            else:
                assert app.platformName() == 'offscreen'
            window.toggles['legend'].setChecked(False)
            window.regions.setCurrentIndex(1); assert window.toggles['legend'].isChecked()
            window.regions.setCurrentIndex(0); assert not window.toggles['legend'].isChecked()
            window.ymin.setText('0'); window.ymax.setText('1.2'); window.set_limits()
            assert np.allclose(window.axes.get_ylim(), [0, 1.2/window.scale])
            window.clear_limits()
            window.automatic_aspect.setChecked(False); window.aspect.setValue(1.8)
            assert window.options[0].aspect_ratio == 1.8
            window.automatic_aspect.setChecked(True)
            window.internal_ticks.setChecked(True)
            window.canvas.draw()
            save_figure(window.canvas.figure, output / 'spectrum-export.png', overwrite=True)
            save_figure(window.canvas.figure, output / 'spectrum-export.pdf', overwrite=True)
            # Exercise the real Save As code path while replacing only its
            # blocking file-choice return. OS-native dialogs remain unverified.
            original = QtWidgets.QFileDialog.getSaveFileName
            try:
                QtWidgets.QFileDialog.getSaveFileName = lambda *a, **k: (str(output / 'save-as.png'), 'PNG (*.png)')
                window.save_as()
            finally:
                QtWidgets.QFileDialog.getSaveFileName = original
            assert (output / 'save-as.png').is_file()
            dialog = QtWidgets.QFileDialog(window, 'Isolated Qt file chooser')
            dialog.setOption(QtWidgets.QFileDialog.Option.DontUseNativeDialog, True)
            dialog.setDirectory(str(output)); dialog.show(); app.processEvents()
            assert dialog.isVisible(); dialog.reject(); dialog.close()
            window.canvas.draw(); assert window.grab().save(str(output / 'spectrum-window.png'))
            state.update(passed=True, controls=True, region_state=True, y_limits=True, aspect=True,
                png_export=True, pdf_export=True, actual_save_as_with_stubbed_choice=True,
                qt_managed_dialog_show_cancel=True, canvas=type(window.canvas).__name__)
        except Exception:
            state['error'] = traceback.format_exc()
        finally:
            write(mode + '.json', state)
            QtCore.QTimer.singleShot(6000 if mode == 'native' else 200, finish)

    def finish():
        window.close(); app.quit()

    QtCore.QTimer.singleShot(1200, inspect)
    QtCore.QTimer.singleShot(20000, finish)
    app.exec()
    assert state['passed'], state


def driver():
    import bpy
    sys.dont_write_bytecode = True
    helper = base_helper(); helper.namespace()
    assert helper.canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    from runtime_locations import worker_command
    from process_tree import ProcessTree
    baseline_path, baseline_modules = list(sys.path), dict(sys.modules)
    result = dict(passed=False, modes={}, errors={})
    modes = [('imports', '--imports', None), ('offscreen', '--gui', 'offscreen'), ('native', '--gui', None)]
    for name, flag, platform in modes:
        env = os.environ.copy()
        if name == 'offscreen':
            env['QT_QPA_PLATFORM'] = 'offscreen'
        elif name == 'native':
            env.pop('QT_QPA_PLATFORM', None)
            if os.name != 'nt':
                if env.get('DISPLAY'): env['QT_QPA_PLATFORM'] = 'xcb'
                elif env.get('WAYLAND_DISPLAY'): env['QT_QPA_PLATFORM'] = 'wayland'
            env['QT_DEBUG_PLUGINS'] = '1'
        log = (JOB / (name + '.log')).open('w', encoding='utf-8')
        tree = ProcessTree(4)
        try:
            args = (flag, name) if flag == '--gui' else (flag,)
            process = tree.start(worker_command(BUNDLE / 'qt_checks.py', *args), log, env=env)
            code = process.wait(timeout=50); tree.stop()
            assert tree.counts()[0] == 0
            assert code == 0, (name, code)
            result['modes'][name] = dict(exit_code=code)
        except Exception:
            result['errors'][name] = traceback.format_exc()
        finally:
            tree.close(); log.close()
    result['blender_import_state_preserved'] = (sys.path == baseline_path and
        all(sys.modules.get(n) is m for n, m in baseline_modules.items()) and 'PySide6' not in sys.modules)
    result['passed'] = not result['errors'] and result['blender_import_state_preserved']
    write('qt-driver.json', result); print(json.dumps(result, indent=2))
    if not result['passed']:
        raise RuntimeError('Qt compatibility checks failed; see report.')


if __name__ == '__main__':
    if '--prepare' in sys.argv: prepare()
    elif '--imports' in sys.argv: imports()
    elif '--gui' in sys.argv: gui(sys.argv[sys.argv.index('--gui')+1])
    elif '--driver' in sys.argv: driver()
    else: raise SystemExit('Use RUN_QT_TESTS.py')
