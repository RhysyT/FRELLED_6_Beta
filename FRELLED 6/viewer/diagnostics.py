"""Session diagnostics, including native Blender stdout/stderr (not just print)."""
import codecs
import atexit
import ctypes
import json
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
            except OSError as exc:
                _file.close()
                _file = None
                record('Error writing diagnostic log: ' + str(exc))


def logging_enabled():
    return _file is not None


def set_logging(enabled):
    global _file, active_path
    poll_workers()
    drain()
    if not enabled:
        with _lock:
            if _file is not None:
                _file.close()
                _file = None
        return True
    from . import work_paths
    try:
        import bpy
        path = Path(bpy.path.abspath(log_path)).expanduser() if log_path.strip() else (
            work_paths.directory('Jobs') / 'Logs' / started.strftime('%y%m%d_%H%M%S_log.txt'))
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = path.open('ab', buffering=0)
    except (OSError, ValueError) as exc:
        record('Error opening diagnostic log: ' + str(exc))
        print('FRELLED:', last_message, file=sys.stderr, flush=True)
        return False
    with _lock:
        previous, _file = _file, stream
        active_path = str(path.resolve())
        if previous is not None:
            previous.close()
    print('FRELLED: Diagnostic log: ' + active_path, flush=True)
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
                    print(text, file=sys.stderr, flush=True)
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
    _showwarning(message, category, filename, lineno, file, line)


def _reader(read_fd, original, ready):
    decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
    pending = ''
    def consume(data):
        nonlocal pending
        if data:
            try:
                remaining = memoryview(data)
                while remaining:
                    remaining = remaining[os.write(original, remaining):]
            except OSError:
                pass  # A detached console must not stop diagnostic collection.
            _write(data)
            pending += decoder.decode(data)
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
        ready.clear()
        os.write(fd, _barrier)
    for *_, ready in _pipes:
        ready.wait(timeout=2)


def _windows_handles():
    if os.name != 'nt':
        return None
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetStdHandle.argtypes = [ctypes.c_ulong]
    kernel.GetStdHandle.restype = ctypes.c_void_p
    kernel.SetStdHandle.argtypes = [ctypes.c_ulong, ctypes.c_void_p]
    kernel.SetStdHandle.restype = ctypes.c_int
    return kernel


def start():
    global _showwarning, _filters
    if _showwarning is not None:
        return
    _filters = list(warnings.filters)
    _showwarning = warnings.showwarning
    warnings.showwarning = showwarning
    from . import fits_warnings
    fits_warnings.suppress_repairs()
    _flush()
    kernel = _windows_handles()
    for fd, handle_id in ((1, -11), (2, -12)):
        original = os.dup(fd)
        read_fd, write_fd = os.pipe()
        if os.name == 'nt':
            import msvcrt
            msvcrt.setmode(write_fd, os.O_BINARY)
        os.dup2(write_fd, fd)
        if kernel:
            kernel.SetStdHandle(handle_id, msvcrt.get_osfhandle(fd))
        os.close(write_fd)
        # The main thread owns a separate saved descriptor for restoration.
        saved = os.dup(original)
        ready = threading.Event()
        thread = threading.Thread(target=_reader, args=(read_fd, original, ready), daemon=True,
                                  name=f'FRELLED-console-{fd}')
        _pipes.append((fd, saved, handle_id, thread, ready))
        thread.start()
    atexit.register(stop)


def stop():
    global _showwarning, _filters
    _flush()
    kernel = _windows_handles()
    for fd, saved, handle_id, thread, ready in _pipes:
        os.dup2(saved, fd)
        os.close(saved)
        if kernel:
            import msvcrt
            kernel.SetStdHandle(handle_id, msvcrt.get_osfhandle(fd))
    for _, _, _, thread, _ in _pipes:
        thread.join(timeout=2)
    _pipes.clear()
    atexit.unregister(stop)
    set_logging(False)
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
