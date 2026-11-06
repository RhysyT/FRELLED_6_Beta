"""Session diagnostics, including native Blender stdout/stderr (not just print)."""
import codecs
import atexit
import ctypes
import io
import json
import logging
from datetime import datetime
import os
from pathlib import Path
import re
import sys
import threading
import warnings

started = datetime.now()
verbose = False
last_message = ''
log_path = ''
active_path = ''
_file = None
_lock = threading.RLock()
_pipes = []
_showwarning = None
_filters = None
_revision = 0
_drawn_revision = 0
_severity = re.compile(r'\b(?:warning|error|exception|failed|traceback|\w+(?:Error|Warning|Exception))\b', re.I)
_barrier = b'\0FRELLED-console-drained\0'
WORKER_WARNING = 'FRELLED_WARNING '
_workers = {}
_streams = []
_logger_streams = []


def record(message):
    global last_message, _revision
    with _lock:
        last_message = str(message).strip()
        _revision += 1


def _write(data):
    global _file
    with _lock:
        if _file is not None:
            try:
                _file.write(data)
                _file.flush()
            except Exception as exc:
                close_log()
                record('Error writing diagnostic log: ' + str(exc))


def close_log():
    global _file
    with _lock:
        stream, _file = _file, None
        if stream is not None:
            try:
                stream.close()
            except Exception as exc:
                record('Error closing diagnostic log: ' + str(exc))


def console(message, *, error=False):
    """Optional diagnostics must not turn a broken output stream into an error."""
    try:
        print(message, file=sys.stderr if error else sys.stdout, flush=True)
        return True
    except Exception as exc:
        _write((str(message) + '\n').encode('utf-8', errors='replace'))
        record('Error writing diagnostic console: ' + str(exc))
        return False


def report_error(message):
    console('FRELLED: ' + message, error=True)
    record(message)


def logging_enabled():
    return _file is not None


def set_logging(enabled):
    try:
        return _set_logging(enabled)
    except Exception as exc:
        if not enabled:
            close_log()
        report_error('Error changing diagnostic log: ' + str(exc))
        return False


def _set_logging(enabled):
    global _file, active_path
    poll_workers()
    drain()
    if not enabled:
        close_log()
        return True
    if not _pipes and not start():
        return False
    from . import work_paths
    try:
        import bpy
        path = Path(bpy.path.abspath(log_path)).expanduser() if log_path.strip() else (
            work_paths.directory('Jobs') / 'Logs' / started.strftime('%y%m%d_%H%M%S_log.txt'))
        path = path.resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = path.open('ab', buffering=0)
    except (OSError, ValueError) as exc:
        report_error('Error opening diagnostic log: ' + str(exc))
        return False
    with _lock:
        close_log()
        _file = stream
        active_path = str(path)
    console('FRELLED: Diagnostic log: ' + active_path)
    return True


def set_path(value):
    global log_path
    previous = log_path
    log_path = value
    if logging_enabled():
        if not set_logging(True):
            # Failed replacement keeps the working file and its matching field.
            log_path = previous


def watch_worker(path):
    _workers[str(path)] = [0, b'']


def poll_workers(path=None):
    """Include existing worker logs and relay their otherwise hidden warnings."""
    for name in [str(path)] if path else list(_workers):
        state = _workers.get(name)
        if state is None:
            continue
        try:
            with open(name, 'rb') as stream:
                stream.seek(state[0])
                chunk = stream.read()
                state[0] = stream.tell()
        except OSError:
            continue
        if not chunk:
            continue
        _write(chunk)
        lines = (state[1] + chunk).split(b'\n')
        state[1] = lines.pop()
        for raw in lines:
            line = raw.decode('utf-8', errors='replace').strip()
            if line.startswith(WORKER_WARNING):
                try:
                    text = json.loads(line[len(WORKER_WARNING):])
                except ValueError:
                    text = line
                record(text)
                if verbose:
                    console(text, error=True)
            elif _severity.search(line):
                record(line)


def finish_worker(path):
    poll_workers(path)
    _workers.pop(str(path), None)


def _quiet(message, category):
    from astropy.wcs import FITSFixedWarning
    from astropy.io.fits.verify import VerifyWarning
    return issubclass(category, FITSFixedWarning) or (
        issubclass(category, VerifyWarning) and str(message).startswith("Invalid 'BLANK' keyword"))


def showwarning(message, category, filename, lineno, file=None, line=None):
    text = warnings.formatwarning(message, category, filename, lineno, line)
    record(f'{category.__name__}: {message}')
    if not verbose and _quiet(message, category):
        # Keep suppressed diagnostics in an enabled log, without printing them.
        _write(text.encode('utf-8', errors='replace'))
        return
    try:
        _showwarning(message, category, filename, lineno, file, line)
    except Exception:
        _write(text.encode('utf-8', errors='replace'))
        record(f'{category.__name__}: {message}')


def _reader(read_fd, original, ready):
    decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
    kernel = _windows_handles()
    handle = None
    if kernel:
        import msvcrt
        candidate = msvcrt.get_osfhandle(original)
        mode = ctypes.c_ulong()
        if kernel.GetConsoleMode(candidate, ctypes.byref(mode)):
            handle = candidate
    pending = ''
    def consume(data):
        nonlocal pending
        if data:
            text = decoder.decode(data)
            try:
                if handle is not None:
                    # Python's replacement streams write UTF-8 into the pipe.
                    # WriteConsoleW preserves Unicode regardless of the console
                    # code page, including characters outside the BMP.
                    encoded = text.encode('utf-16-le', errors='replace')
                    remaining = memoryview(encoded)
                    while remaining:
                        written = ctypes.c_ulong()
                        part = bytes(remaining[:16384])
                        if not kernel.WriteConsoleW(handle, part, len(part)//2, ctypes.byref(written), None):
                            raise ctypes.WinError(ctypes.get_last_error())
                        if not written.value:
                            break
                        remaining = remaining[written.value*2:]
                else:
                    remaining = memoryview(data)
                    while remaining:
                        remaining = remaining[os.write(original, remaining):]
            except OSError:
                pass  # A detached console must not stop diagnostic collection.
            _write(data)
            pending += text
            lines = re.split(r'[\r\n]', pending)
            pending = lines.pop()[-16384:]
            for line in lines:
                if _severity.search(line):
                    record(line)
    buffer = b''
    try:
        while True:
            data = os.read(read_fd, 65536)
            if not data:
                break
            buffer += data
            while _barrier in buffer:
                before, buffer = buffer.split(_barrier, 1)
                consume(before)
                ready.set()
            # A read can divide the private barrier. Retain only a matching
            # suffix, so ordinary console output is forwarded immediately.
            keep = next((n for n in range(min(len(buffer), len(_barrier)-1), 0, -1)
                         if buffer.endswith(_barrier[:n])), 0)
            consume(buffer[:-keep] if keep else buffer)
            buffer = buffer[-keep:] if keep else b''
        consume(buffer)
        if pending and _severity.search(pending):
            record(pending)
    finally:
        os.close(read_fd)
        os.close(original)


def _flush():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError):
            pass
    if os.name == 'nt':
        ctypes.CDLL('ucrtbase').fflush(None)
    else:
        ctypes.CDLL(None).fflush(None)


def drain():
    """Finish queued output before changing the active diagnostic file."""
    _flush()
    for fd, saved, handle_id, thread, ready in _pipes:
        if not thread.is_alive():
            raise OSError('Console capture reader is no longer running')
        ready.clear()
        os.write(fd, _barrier)
    for *_, ready in _pipes:
        if not ready.wait(timeout=2):
            raise OSError('Console capture did not finish queued output')


def _windows_handles():
    if os.name != 'nt':
        return None
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetStdHandle.argtypes = [ctypes.c_ulong]
    kernel.GetStdHandle.restype = ctypes.c_void_p
    kernel.SetStdHandle.argtypes = [ctypes.c_ulong, ctypes.c_void_p]
    kernel.SetStdHandle.restype = ctypes.c_int
    kernel.GetConsoleMode.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    kernel.GetConsoleMode.restype = ctypes.c_int
    kernel.WriteConsoleW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
                                    ctypes.POINTER(ctypes.c_ulong), ctypes.c_void_p]
    kernel.WriteConsoleW.restype = ctypes.c_int
    return kernel


def _replace_console_streams():
    replacements = {}
    for name, fd in (('stdout', 1), ('stderr', 2)):
        stream = getattr(sys, name)
        raw = getattr(getattr(stream, 'buffer', None), 'raw', None)
        if type(raw).__name__ != '_WindowsConsoleIO':
            continue
        replacement = io.TextIOWrapper(io.FileIO(fd, 'wb', closefd=False),
            encoding='utf-8', errors='backslashreplace', line_buffering=True, write_through=True)
        replacements[stream] = replacement
        for alias in (name, '__' + name + '__'):
            if getattr(sys, alias) is stream:
                _streams.append((alias, stream, replacement))
                setattr(sys, alias, replacement)
    # Astropy and other already-imported loggers may have retained stderr.
    loggers = [logging.getLogger(), *list(logging.Logger.manager.loggerDict.values())]
    handlers = {h for logger in loggers if isinstance(logger, logging.Logger) for h in logger.handlers}
    if logging.lastResort:
        handlers.add(logging.lastResort)
    for handler in handlers:
        stream = getattr(handler, 'stream', None)
        replacement = replacements.get(stream)
        if replacement is not None:
            _logger_streams.append((handler, stream, replacement))
            handler.setStream(replacement)


def _restore_console_streams():
    replacements = set()
    for handler, original, replacement in _logger_streams:
        if handler.stream is replacement:
            try:
                handler.setStream(original)
            except Exception:
                handler.stream = original
    _logger_streams.clear()
    for name, original, replacement in _streams:
        if getattr(sys, name) is replacement:
            setattr(sys, name, original)
        replacements.add(replacement)
    _streams.clear()
    for stream in replacements:
        try:
            stream.close()  # closefd=False keeps Blender's descriptors open.
        except Exception:
            pass


def _install_pipe(fd, handle_id, kernel):
    original = saved = read_fd = write_fd = None
    redirected = False
    try:
        original = os.dup(fd)
        saved = os.dup(original)
        read_fd, write_fd = os.pipe()
        if os.name == 'nt':
            import msvcrt
            msvcrt.setmode(write_fd, os.O_BINARY)
        os.dup2(write_fd, fd)
        redirected = True
        if kernel and not kernel.SetStdHandle(handle_id, msvcrt.get_osfhandle(fd)):
            raise ctypes.WinError(ctypes.get_last_error())
        ready = threading.Event()
        thread = threading.Thread(target=_reader, args=(read_fd, original, ready), daemon=True,
                                  name=f'FRELLED-console-{fd}')
        thread.start()
        _pipes.append((fd, saved, handle_id, thread, ready))
    except Exception:
        if redirected:
            os.dup2(saved, fd)
            if kernel:
                kernel.SetStdHandle(handle_id, msvcrt.get_osfhandle(fd))
        for resource in (original, saved, read_fd):
            if resource is not None:
                os.close(resource)
        raise
    finally:
        if write_fd is not None:
            os.close(write_fd)


def start():
    global _showwarning, _filters
    if _showwarning is not None:
        return bool(_pipes)
    _filters = list(warnings.filters)
    _showwarning = warnings.showwarning
    warnings.showwarning = showwarning
    from . import fits_warnings
    fits_warnings.suppress_repairs()
    _flush()
    kernel = _windows_handles()
    try:
        _replace_console_streams()
        for fd, handle_id in ((1, -11), (2, -12)):
            _install_pipe(fd, handle_id, kernel)
    except Exception as exc:
        stop()
        report_error('Error starting console capture: ' + str(exc))
        return False
    atexit.register(stop)
    return True


def stop():
    global _showwarning, _filters
    _flush()
    kernel = _windows_handles()
    for fd, saved, handle_id, thread, ready in _pipes:
        try:
            os.dup2(saved, fd)
            if kernel:
                import msvcrt
                kernel.SetStdHandle(handle_id, msvcrt.get_osfhandle(fd))
        except OSError as exc:
            record('Error restoring diagnostic console: ' + str(exc))
        finally:
            os.close(saved)
    _restore_console_streams()
    for _, _, _, thread, _ in _pipes:
        thread.join(timeout=2)
    _pipes.clear()
    atexit.unregister(stop)
    close_log()
    if _showwarning is not None:
        warnings.showwarning = _showwarning
        warnings.filters[:] = _filters
        _showwarning = _filters = None


def redraw():
    global _drawn_revision
    poll_workers()
    if _drawn_revision != _revision:
        import bpy
        _drawn_revision = _revision
        for window in bpy.context.window_manager.windows:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
    return .2
