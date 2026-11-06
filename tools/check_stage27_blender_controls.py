"""Bounded Blender-control integration and optional native GUI review."""
import ctypes
import json
import os
from pathlib import Path
import sys
import time
import warnings
from io import StringIO
from contextlib import redirect_stderr
from unittest.mock import patch
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import blender_controls as controls, diagnostics as diag, runtime, jobs, modes, navigation, axes
from astropy.wcs import FITSFixedWarning

checks = []
def check(label, value):
    assert value, label
    checks.append(label)

def drain():
    diag.drain()

bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=not bpy.app.background)
def run_checks():
    exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
    bpy.context.preferences.use_preferences_save = False
    p = bpy.context.window_manager.frelled_blender
    check('Requested session defaults', not p.standard_tools and p.live_updates and p.view_updates and
          not p.verbose and not p.logging and p.log_path == '' and diag.last_message == '')
    check('Logging off creates no Logs directory', not (BASE/'Scratch/Jobs/Logs').exists())
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    p.standard_tools = True
    controls.apply_tools()
    check('Native headers and toolbar restored', area.spaces.active.show_region_header and
          area.spaces.active.show_region_tool_header and area.spaces.active.show_region_toolbar)
    from bl_ui.space_view3d import VIEW3D_PT_view3d_properties
    with bpy.context.temp_override(area=area):
        check('Native sidebar panel restored', VIEW3D_PT_view3d_properties.poll(bpy.context))
    p.standard_tools = False
    controls.apply_tools()
    with bpy.context.temp_override(area=area):
        check('Native sidebar hidden again', not VIEW3D_PT_view3d_properties.poll(bpy.context))
    check('FRELLED headers restored', not area.spaces.active.show_region_header and not area.spaces.active.show_region_tool_header)

    scene = bpy.context.scene
    scene['frelled_axes_token'] = 'diagnostic-test'
    for live, view in ((False, False), (True, False), (False, True), (True, True)):
        p.live_updates, p.view_updates = live, view
        with patch.object(jobs, 'poll_job') as job, patch.object(modes, 'poll') as mode, \
             patch.object(navigation, 'sync_cursor') as cursor, patch.object(axes, 'set_view') as orientation:
            runtime.tick()
            check(f'Independent background controls {live}/{view}', cursor.called == live and orientation.called == view)
            check(f'Job completion remains active {live}/{view}', job.called and mode.called)
    del scene['frelled_axes_token']
    scene['frelled_dataset'] = 'diagnostic-test'
    p.live_updates = False
    for enabled in (False, True):
        p.view_updates = enabled
        with patch.object(modes, 'manifest', return_value={'projections': {'XY': []}}), \
             patch.object(modes, 'project') as project, patch.object(axes, 'set_view'):
            runtime.tick()
            check(f'Projection switching obeys control {enabled}', project.called == enabled)
    del scene['frelled_dataset']

    capture = StringIO()
    with redirect_stderr(capture):
        warnings.warn('quiet header test', FITSFixedWarning)
    check('Quiet warning captured without console output', 'quiet header test' in diag.last_message and capture.getvalue() == '')
    p.verbose = True
    with redirect_stderr(capture):
        warnings.warn('verbose header test', FITSFixedWarning)
    check('Verbose restores newly generated warning', 'verbose header test' in capture.getvalue())
    p.verbose = False

    p.logging = True
    default_log = BASE/'Scratch/Jobs/Logs'/diag.started.strftime('%y%m%d_%H%M%S_log.txt')
    check('Dated default log path and empty field', p.logging and Path(diag.active_path) == default_log and not p.log_path)
    print('PYTHON_STDOUT_MARKER', flush=True)
    print('Warning: stderr diagnostic marker', file=sys.stderr, flush=True)
    os.write(1, b'NATIVE_FD_MARKER\n')
    kernel = diag._windows_handles()
    kernel.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
    payload = b'WINDOWS_HANDLE_MARKER\n'
    written = ctypes.c_ulong()
    assert kernel.WriteFile(kernel.GetStdHandle(-11), payload, len(payload), ctypes.byref(written), None)
    crt = ctypes.CDLL('ucrtbase')
    crt.__acrt_iob_func.argtypes = [ctypes.c_uint]
    crt.__acrt_iob_func.restype = ctypes.c_void_p
    crt.fwrite.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p]
    crt.fwrite(b'C_STDIO_MARKER\n', 1, 15, crt.__acrt_iob_func(1))
    warnings.warn('logged quiet header test', FITSFixedWarning)
    drain()
    content = default_log.read_text(encoding='utf-8')
    check('Python, descriptor, Windows handle and C stdio logged', all(x in content for x in (
        'PYTHON_STDOUT_MARKER', 'stderr diagnostic marker', 'NATIVE_FD_MARKER', 'WINDOWS_HANDLE_MARKER', 'C_STDIO_MARKER')))
    check('Suppressed warnings included in log', 'logged quiet header test' in content)
    class FRELLED_OT_diagnostic_probe(bpy.types.Operator):
        bl_idname = 'frelled.diagnostic_probe'
        bl_label = 'Diagnostic test warning'
        def execute(self, context):
            self.report({'WARNING'}, 'native operator warning probe')
            return {'FINISHED'}
    bpy.utils.register_class(FRELLED_OT_diagnostic_probe)
    try:
        bpy.ops.frelled.diagnostic_probe()
        drain()
        check('Native Blender operator warning logged and displayed',
              'native operator warning probe' in default_log.read_text() and
              'native operator warning probe' in diag.last_message)
    finally:
        bpy.utils.unregister_class(FRELLED_OT_diagnostic_probe)
    # Exercise the real contained standalone-worker warning route.
    from viewer.process_tree import ProcessTree
    python = Path(bpy.app.binary_path).parent/'5.2/python/bin/python.exe'
    def worker_warning(marker):
        path = BASE/(marker+'.log')
        code = ('import sys; sys.stdin.readline(); sys.path.insert(0, ' + repr(str(REPO/'FRELLED 6/viewer')) +
                '); import fits_warnings, warnings; from astropy.wcs import FITSFixedWarning; '
                'warnings.warn(' + repr(marker) + ', FITSFixedWarning)')
        tree = ProcessTree(1)
        try:
            with path.open('w', encoding='utf-8') as stream:
                process = tree.start([str(python), '-B', '-c', code], stream)
                assert process.wait(timeout=30) == 0
                diag.poll_workers()
        finally:
            tree.close()
    capture = StringIO()
    with redirect_stderr(capture):
        worker_warning('quiet-worker-warning')
    check('Standalone worker warning captured quietly', 'quiet-worker-warning' in diag.last_message and not capture.getvalue())
    check('Existing worker logs included', 'quiet-worker-warning' in default_log.read_text())
    p.verbose = True
    with redirect_stderr(capture):
        worker_warning('verbose-worker-warning')
    check('Verbose restores standalone worker warnings', 'verbose-worker-warning' in capture.getvalue())
    p.verbose = False
    os.write(2, b'Error: last native diagnostic\n')
    drain()
    check('Last native error captured', diag.last_message == 'Error: last native diagnostic')
    custom = BASE/'Custom/diagnostic.txt'
    p.log_path = str(custom)
    print('CUSTOM_PATH_MARKER', flush=True)
    drain()
    check('File location switches live', p.logging and 'CUSTOM_PATH_MARKER' in custom.read_text())
    p.log_path = str(BASE)  # Existing directory is not a valid filename.
    drain()
    check('Invalid replacement preserves active log', p.logging and p.log_path == str(custom) and 'Error opening' in diag.last_message)
    p.logging = False
    size = custom.stat().st_size
    print('AFTER_LOGGING_OFF', flush=True)
    drain()
    check('Disabling logging stops file writes', custom.stat().st_size == size)
    p.logging = True
    print('IMMEDIATE_DISABLE_MARKER', flush=True)
    p.logging = False
    check('Logging boundary drains queued output', 'IMMEDIATE_DISABLE_MARKER' in custom.read_text())
    p.log_path = ''
    p.live_updates = p.view_updates = True

    if bpy.app.background:
        from viewer import saving
        p.standard_tools = True
        p.live_updates = p.view_updates = False
        p.verbose = True
        p.log_path = str(BASE/'Persistent/console.txt')
        p.logging = True
        saved_path = BASE/'Persistent/viewer.blend'
        expected = controls.snapshot()
        saving.save_project(str(saved_path))
        check('All controls captured in saved viewer', dict(bpy.context.scene[controls.STATE_KEY]) == expected)
        bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
        p = bpy.context.window_manager.frelled_blender
        check('New viewer uses original defaults', not p.standard_tools and p.live_updates and p.view_updates and
              not p.verbose and not p.logging and not p.log_path)
        bpy.ops.wm.open_mainfile(filepath=str(saved_path), use_scripts=False)
        check('Saved viewer restores every checkbox and filename', controls.snapshot() == expected)
        print('PERSISTENT_LOG_MARKER', flush=True)
        diag.drain()
        check('Saved logging option resumes file output', 'PERSISTENT_LOG_MARKER' in Path(expected['log_path']).read_text())
        (BASE/'expected.json').write_text(json.dumps(expected))
        viewer.unregister()
        check('Unregister restores streams and warning hook', not diag._pipes and diag._showwarning is None)
        viewer.register()
        check('Register after unregister works', len(diag._pipes) == 2)
        viewer.unregister()
        (BASE/'checks.json').write_text(json.dumps(checks, indent=2))
        print(f'PASS: {len(checks)} Blender-control checks', flush=True)
    else:
        # Native draw verifies real RNA, the placeholder and panel-help integration.
        errors = []
        original = controls.FRELLED_PT_blender_controls.draw
        def audited(self, context):
            try:
                original(self, context)
            except Exception as exc:
                errors.append(str(exc))
                raise
        controls.FRELLED_PT_blender_controls.draw = audited
        def scenario():
            yield 1.5
            bpy.ops.frelled.open_management()
            yield .5
            # Scroll to the last panel in the Management tab.
            region = next(r for r in area.regions if r.type == 'UI')
            with bpy.context.temp_override(area=area, region=region):
                for _ in range(20):
                    bpy.ops.view2d.scroll_down()
            diag.last_message = ''
            yield .7
            bpy.ops.screen.screenshot(filepath=str(BASE/'controls-defaults.png'))
            p.standard_tools = True
            p.live_updates = p.view_updates = False
            p.verbose = p.logging = True
            warnings.warn('Example FITS header warning for the diagnostic message box. This long message should wrap inside the panel without extending beyond the right edge.', FITSFixedWarning)
            yield .4  # Let the panel measure its new warning-box height.
            with bpy.context.temp_override(area=area, region=region):
                for _ in range(20):
                    bpy.ops.view2d.scroll_down()
            yield .7
            bpy.ops.screen.screenshot(filepath=str(BASE/'controls-enabled.png'))
            check('Native panel draws without errors', not errors)
            check('Help route resolves placeholder', (REPO/'FRELLED 6/docs/help/management-blender.md').exists())
            from viewer import panel_help
            help_window, help_area = panel_help.open_help(bpy.context, 'blender_controls')
            yield .5
            with bpy.context.temp_override(window=help_window, area=help_area):
                bpy.ops.screen.screenshot(filepath=str(BASE/'controls-help.png'))
                bpy.ops.wm.window_close()
            check('Native placeholder help window opens', True)
            (BASE/'gui-checks.json').write_text(json.dumps(checks, indent=2))
            viewer.unregister()
            # Restored Win32 handles must remain valid after descriptor replacement.
            written = ctypes.c_ulong()
            payload = b'RESTORED_HANDLE_MARKER\n'
            check('Native stdout handle restored', bool(kernel.WriteFile(kernel.GetStdHandle(-11), payload,
                  len(payload), ctypes.byref(written), None)))
            bpy.ops.wm.quit_blender()
        steps = scenario()
        def advance():
            try:
                return next(steps)
            except StopIteration:
                return None
            except Exception:
                import traceback
                (BASE/'gui-failure.txt').write_text(traceback.format_exc())
                bpy.ops.wm.quit_blender()
        bpy.app.timers.register(advance, first_interval=.5)


if bpy.app.background:
    run_checks()
else:
    def begin():
        try:
            run_checks()
        except Exception:
            import traceback
            (BASE/'gui-failure.txt').write_text(traceback.format_exc())
            bpy.ops.wm.quit_blender()
        return None
    bpy.app.timers.register(begin, first_interval=1.)
