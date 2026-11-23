"""Size only FRELLED help windows through native Windows or Linux/X11 APIs."""
import ctypes as C
from ctypes import wintypes as W
import os
import sys


def api():
    user = C.WinDLL('user32', use_last_error=True)
    callback = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    signatures = {
        'EnumWindows': ([callback, W.LPARAM], W.BOOL),
        'GetWindowThreadProcessId': ([W.HWND, C.POINTER(W.DWORD)], W.DWORD),
        'GetClassNameW': ([W.HWND, W.LPWSTR, C.c_int], C.c_int),
        'SetWindowTextW': ([W.HWND, W.LPCWSTR], W.BOOL),
        'GetWindowTextW': ([W.HWND, W.LPWSTR, C.c_int], C.c_int),
        'MonitorFromWindow': ([W.HWND, W.DWORD], W.HANDLE),
        'GetMonitorInfoW': ([W.HANDLE, C.c_void_p], W.BOOL),
        'GetWindowRect': ([W.HWND, C.POINTER(W.RECT)], W.BOOL),
        'SetWindowPos': ([W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT], W.BOOL),
        'ShowWindow': ([W.HWND, C.c_int], W.BOOL),
        'SetForegroundWindow': ([W.HWND], W.BOOL),
    }
    for name, (args, result) in signatures.items():
        function = getattr(user, name)
        function.argtypes = args
        function.restype = result
    return user, callback


def handles():
    if sys.platform.startswith('linux'):
        from . import help_window_x11
        return help_window_x11.handles()
    if sys.platform != 'win32':
        return set()
    user, callback = api()
    result = set()

    @callback
    def visit(handle, _):
        process = W.DWORD()
        user.GetWindowThreadProcessId(handle, C.byref(process))
        if process.value == os.getpid():
            name = C.create_unicode_buffer(128)
            user.GetClassNameW(handle, name, len(name))
            if name.value == 'GHOST_WindowClass':
                result.add(int(handle))
        return True

    if not user.EnumWindows(visit, 0):
        raise C.WinError(C.get_last_error())
    return result


def show(handle):
    if sys.platform.startswith('linux'):
        from . import help_window_x11
        return help_window_x11.show(handle)
    if handle not in handles():
        return
    user, _ = api()
    user.ShowWindow(handle, 9)  # SW_RESTORE, also restores a minimised help window.
    user.SetForegroundWindow(handle)


def title(handle):
    user, _ = api()
    text = C.create_unicode_buffer(1024)
    user.GetWindowTextW(handle, text, len(text))
    return text.value


def set_title(handle, text):
    if sys.platform.startswith('linux'):
        from . import help_window_x11
        return help_window_x11.set_title(handle, text)
    if title(handle) != text:
        user, _ = api()
        if not user.SetWindowTextW(handle, text):
            raise C.WinError(C.get_last_error())


def dimensions(handle):
    user, _ = api()

    class MonitorInfo(C.Structure):
        _fields_ = [('size', W.DWORD), ('monitor', W.RECT), ('work', W.RECT), ('flags', W.DWORD)]

    monitor = MonitorInfo()
    monitor.size = C.sizeof(monitor)
    if not user.GetMonitorInfoW(user.MonitorFromWindow(handle, 2), C.byref(monitor)):
        raise C.WinError(C.get_last_error())
    rect = W.RECT()
    if not user.GetWindowRect(handle, C.byref(rect)):
        raise C.WinError(C.get_last_error())
    return monitor, rect


def size_new(handle, title, width=None, height=None):
    if sys.platform.startswith('linux'):
        from . import help_window_x11
        return help_window_x11.size_new(handle, title, width, height)
    # Never identify the target by foreground state: another application may have focus.
    if handle not in handles():
        raise RuntimeError('The new Blender help window could not be identified.')
    user, _ = api()
    monitor, _ = dimensions(handle)
    width = min((monitor.monitor.right - monitor.monitor.left) // 3,
                monitor.work.right - monitor.work.left)
    height = min((monitor.monitor.bottom - monitor.monitor.top) // 2,
                 monitor.work.bottom - monitor.work.top)
    x = monitor.work.left + (monitor.work.right - monitor.work.left - width) // 2
    y = monitor.work.top + (monitor.work.bottom - monitor.work.top - height) // 2
    user.ShowWindow(handle, 9)
    if not user.SetWindowPos(handle, None, x, y, width, height, 0x0044):  # SHOWWINDOW | NOZORDER
        raise C.WinError(C.get_last_error())
    if not user.SetWindowTextW(handle, title):
        raise C.WinError(C.get_last_error())
    user.SetForegroundWindow(handle)
