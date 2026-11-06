"""Real Windows-console capture and optional-diagnostic startup failures.

Launch without stdout/stderr redirection, with --start-console and an isolated
existing BLENDER_USER_CONFIG. FRELLED_CHECK_DIR holds the saved-control fixture
from check_stage27_blender_controls.py. No user viewer is opened or saved.
"""
import ctypes
import json
import logging
import os
from pathlib import Path
import sys
import traceback
import warnings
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
for name in ('native-console-checks.json', 'native-console-failure.txt'):
    (BASE/name).unlink(missing_ok=True)
sys.path.insert(0, str(REPO/'FRELLED 6'))
raw_before = {name: type(getattr(sys, name).buffer.raw).__name__ for name in ('stdout', 'stderr')}
original_stdout, original_stderr = sys.stdout, sys.stderr
# Simulate a third-party logger retaining stderr before capture starts.
handler = logging.StreamHandler(sys.stderr)
logger = logging.getLogger('frelled.native-console-check')
logger.addHandler(handler)
logger.propagate = False
logger.setLevel(logging.WARNING)
import viewer
from viewer import blender_controls as controls, diagnostics as diag, saving
from astropy.wcs import FITSFixedWarning

checks = []
def check(label, value):
    assert value, label
    checks.append(label)

def essential_registered():
    return viewer._registered and all(hasattr(bpy.types.Scene, name) for name in
        ('frelled_project', 'frelled_management', 'frelled_safety', 'frelled_particles'))

fixture = BASE/'Persistent/viewer.blend'
bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=True)

def run():
    check('Probe uses genuine native Windows stdout and stderr', all(t == '_WindowsConsoleIO' for t in raw_before.values()))
    check('Saved logging starts after full viewer registration', essential_registered() and diag.logging_enabled())
    check('Native Python streams replaced by FileIO during capture', all(
        type(getattr(getattr(sys, name).buffer, 'raw', getattr(sys, name).buffer)).__name__ == 'FileIO'
        for name in ('stdout', 'stderr')))
    check('Cached logger stream follows replacement stderr', handler.stream is sys.stderr)
    p = bpy.context.window_manager.frelled_blender
    expected = json.loads((BASE/'expected.json').read_text())
    check('Saved checkboxes and path restore in native-console launch', controls.snapshot() == expected)
    native_log = BASE/'Native/console.txt'
    p.log_path = str(native_log)
    print('NATIVE_PYTHON_STDOUT', flush=True)
    print('Warning: NATIVE_PYTHON_STDERR', file=sys.stderr, flush=True)
    logger.warning('CACHED_LOGGER_MARKER')
    os.write(1, b'NATIVE_DESCRIPTOR_MARKER\n')
    kernel = diag._windows_handles()
    kernel.WriteFile.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
    payload = b'NATIVE_WIN32_MARKER\n'
    written = ctypes.c_ulong()
    assert kernel.WriteFile(kernel.GetStdHandle(-11), payload, len(payload), ctypes.byref(written), None)
    crt = ctypes.CDLL('ucrtbase')
    crt.__acrt_iob_func.argtypes = [ctypes.c_uint]
    crt.__acrt_iob_func.restype = ctypes.c_void_p
    crt.fwrite.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_void_p]
    payload = b'NATIVE_C_STDIO_MARKER\n'
    crt.fwrite(payload, 1, len(payload), crt.__acrt_iob_func(1))
    p.verbose = False
    warnings.warn('QUIET_NATIVE_HEADER', FITSFixedWarning)
    p.verbose = True
    warnings.warn('VERBOSE_NATIVE_HEADER', FITSFixedWarning)
    warnings.warn('GENERIC_NATIVE_WARNING', UserWarning)
    unicode_marker = 'UNICODE_MARKER: M33 Ω Ж 漢 🌟'
    print(unicode_marker, flush=True)
    diag.drain()
    content = native_log.read_text(encoding='utf-8')
    check('All Python, cached logger, descriptor, Win32 and C output captured', all(marker in content for marker in (
        'NATIVE_PYTHON_STDOUT', 'NATIVE_PYTHON_STDERR', 'CACHED_LOGGER_MARKER',
        'NATIVE_DESCRIPTOR_MARKER', 'NATIVE_WIN32_MARKER', 'NATIVE_C_STDIO_MARKER')))
    check('Quiet, verbose and generic native-console warnings captured', all(marker in content for marker in (
        'QUIET_NATIVE_HEADER', 'VERBOSE_NATIVE_HEADER', 'GENERIC_NATIVE_WARNING')))
    check('UTF-8 log preserves non-ASCII and non-BMP characters', unicode_marker in content)
    check('Native capture has no broken stderr or logger traceback', all(marker not in content for marker in (
        'lost sys.stderr', 'Incorrect function', '--- Logging error ---')))

    # Read the actual console buffer, verifying Unicode forwarding as well as
    # the separate UTF-8 log. The console window need not be visible.
    import msvcrt
    class Coord(ctypes.Structure):
        _fields_ = [('X', ctypes.c_short), ('Y', ctypes.c_short)]
    class Rect(ctypes.Structure):
        _fields_ = [(name, ctypes.c_short) for name in ('Left', 'Top', 'Right', 'Bottom')]
    class Info(ctypes.Structure):
        _fields_ = [('size', Coord), ('cursor', Coord), ('attributes', ctypes.c_ushort),
                    ('window', Rect), ('maximum', Coord)]
    kernel.GetConsoleScreenBufferInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Info)]
    kernel.ReadConsoleOutputCharacterW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                                  Coord, ctypes.POINTER(ctypes.c_ulong)]
    console_handle = msvcrt.get_osfhandle(diag._pipes[0][1])
    info = Info()
    assert kernel.GetConsoleScreenBufferInfo(console_handle, ctypes.byref(info))
    start_y = max(0, info.cursor.Y - 15)
    count = info.size.X * (info.cursor.Y - start_y + 1)
    buffer = ctypes.create_unicode_buffer(count + 1)
    assert kernel.ReadConsoleOutputCharacterW(console_handle, buffer, count, Coord(0, start_y), ctypes.byref(written))
    console_text = buffer.value.encode('utf-16-le', errors='surrogatepass').decode('utf-16-le', errors='replace')
    check('Native console buffer receives Unicode correctly', unicode_marker in console_text)

    p.logging = False
    print('NATIVE_LOGGING_OFF', flush=True)
    diag.drain()
    check('Native logging off stops file output', 'NATIVE_LOGGING_OFF' not in native_log.read_text())
    p.logging = True
    print('NATIVE_LOGGING_RESUMED', flush=True)
    diag.drain()
    check('Native logging can resume', 'NATIVE_LOGGING_RESUMED' in native_log.read_text())

    class BrokenConsole:
        def write(self, text):
            raise OSError('injected output failure')
        def flush(self):
            pass
    p.logging = False
    with patch.object(sys, 'stdout', BrokenConsole()):
        check('Diagnostic announcement failure is contained', diag.set_logging(True))
    check('Announcement failure leaves essential controls registered', essential_registered() and
          'injected output failure' in diag.last_message)
    controls.store()

    # Registration remains usable if the diagnostic implementation itself raises.
    viewer.unregister()
    check('Unregister restores original native Python streams', sys.stdout is original_stdout and sys.stderr is original_stderr)
    check('Unregister restores cached logger stream', handler.stream is original_stderr)
    print('ORIGINAL_NATIVE_STREAM_RESTORED', flush=True)
    with patch.object(diag, 'start', side_effect=OSError('injected capture startup failure')):
        viewer.register()
    check('Capture startup failure cannot interrupt essential registration', essential_registered())
    check('Capture startup failure reaches warning box', 'injected capture startup failure' in diag.last_message)
    check('Other saved checkbox states survive capture failure', controls.live_updates == expected['live_updates'] and
          controls.view_updates == expected['view_updates'] and controls.standard_tools == expected['standard_tools'])
    viewer.unregister()
    with patch.object(diag, 'start', side_effect=OSError('injected capture and cleanup failure')), \
         patch.object(diag, 'stop', side_effect=OSError('injected cleanup failure')):
        viewer.register()
    check('Optional capture cleanup failure cannot interrupt registration', essential_registered() and
          'injected capture and cleanup failure' in diag.last_message)
    viewer.unregister()

    real_set_logging = diag.set_logging
    def failed_activation(enabled):
        if enabled:
            assert essential_registered(), 'Logging was restored before essential viewer registration'
            raise OSError('injected log activation failure')
        return real_set_logging(False)
    with patch.object(diag, 'set_logging', side_effect=failed_activation):
        viewer.register()
        check('Logging activation failure cannot interrupt essential registration', essential_registered())
        check('Logging activation failure disables file and records warning', not diag.logging_enabled() and
              'injected log activation failure' in diag.last_message)
        bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=True)
        check('Load-post logging failure leaves complete registration', essential_registered())
        check('Load-post logging failure remains visible', 'injected log activation failure' in diag.last_message)

    # A partial OS capture installation must restore the first descriptor,
    # Python streams and warning hooks when the second pipe cannot be created.
    diag.stop()
    pipe = diag.os.pipe
    calls = 0
    def second_pipe_failure():
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError('injected second pipe failure')
        return pipe()
    with patch.object(diag.os, 'pipe', side_effect=second_pipe_failure):
        check('Partial capture startup reports failure', not diag.start())
    check('Partial startup restores streams, pipes and warning hooks', not diag._pipes and not diag._streams and
          diag._showwarning is None and sys.stdout is original_stdout and sys.stderr is original_stderr)
    print('PARTIAL_CAPTURE_ROLLBACK_OUTPUT_OK', flush=True)
    check('Capture can restart after partial failure', diag.start())
    check('Logging can recover after activation failure', diag.set_logging(True))
    print('RECOVERED_NATIVE_LOGGING', flush=True)
    diag.drain()
    check('Recovered log contains new output', 'RECOVERED_NATIVE_LOGGING' in Path(diag.active_path).read_text())
    viewer.unregister()
    check('Final cleanup releases capture resources', not diag._pipes and not diag._streams and not diag.logging_enabled())
    logger.removeHandler(handler)
    handler.close()
    (BASE/'native-console-checks.json').write_text(json.dumps(dict(raw_before=raw_before, checks=checks,
        count=len(checks), success=True), indent=2), encoding='utf-8')
    print(f'NATIVE_CONSOLE_STARTUP_OK {len(checks)}', flush=True)

def begin():
    try:
        run()
    except Exception:
        (BASE/'native-console-failure.txt').write_text(traceback.format_exc(), encoding='utf-8')
        try:
            diag.stop()
        except Exception:
            pass
    bpy.ops.wm.quit_blender()
    return None
bpy.app.timers.register(begin, first_interval=1.)
