"""Size only this Blender process's help windows on Linux/X11."""
import ctypes as C
from ctypes.util import find_library
from contextlib import contextmanager
import os


class ClientMessage(C.Structure):
    _fields_ = [('type', C.c_int), ('serial', C.c_ulong), ('send_event', C.c_int),
                ('display', C.c_void_p), ('window', C.c_ulong), ('message_type', C.c_ulong),
                ('format', C.c_int), ('data', C.c_long*5)]


class Event(C.Union):
    _fields_ = [('client', ClientMessage), ('padding', C.c_long*24)]


@contextmanager
def connection():
    # Native Wayland windows cannot be resized through XWayland's X11 server.
    # Keep ordinary help available when there is no X11 display/library.
    library = find_library('X11') if os.environ.get('DISPLAY') else None
    if not library:
        yield None
        return
    lib = C.CDLL(library)
    signatures = {
        'XOpenDisplay': ([C.c_char_p], C.c_void_p),
        'XCloseDisplay': ([C.c_void_p], C.c_int),
        'XDefaultRootWindow': ([C.c_void_p], C.c_ulong),
        'XInternAtom': ([C.c_void_p, C.c_char_p, C.c_int], C.c_ulong),
        'XGetWindowProperty': ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_long, C.c_long,
            C.c_int, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_int),
            C.POINTER(C.c_ulong), C.POINTER(C.c_ulong), C.POINTER(C.c_void_p)], C.c_int),
        'XQueryTree': ([C.c_void_p, C.c_ulong, C.POINTER(C.c_ulong), C.POINTER(C.c_ulong),
            C.POINTER(C.POINTER(C.c_ulong)), C.POINTER(C.c_uint)], C.c_int),
        'XFree': ([C.c_void_p], C.c_int),
        'XMoveResizeWindow': ([C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_uint, C.c_uint], C.c_int),
        'XChangeProperty': ([C.c_void_p, C.c_ulong, C.c_ulong, C.c_ulong, C.c_int, C.c_int,
            C.c_char_p, C.c_int], C.c_int),
        'XSendEvent': ([C.c_void_p, C.c_ulong, C.c_int, C.c_long, C.POINTER(Event)], C.c_int),
        'XMapRaised': ([C.c_void_p, C.c_ulong], C.c_int),
        'XFlush': ([C.c_void_p], C.c_int),
        'XSync': ([C.c_void_p, C.c_int], C.c_int),
        'XSetErrorHandler': ([C.c_void_p], C.c_void_p),
    }
    for name, (args, result) in signatures.items():
        function = getattr(lib, name)
        function.argtypes, function.restype = args, result
    display = lib.XOpenDisplay(None)
    # A different application's window can disappear during enumeration. Xlib's
    # default BadWindow handler would otherwise terminate the entire process.
    error_type = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
    previous = None
    @error_type
    def error_handler(source, event):
        if source != display and previous:
            return error_type(previous)(source, event)
        return 0
    if display:
        previous = lib.XSetErrorHandler(C.cast(error_handler, C.c_void_p))
    try:
        yield (lib, display, lib.XDefaultRootWindow(display)) if display else None
    finally:
        if display:
            lib.XSync(display, False)
            lib.XCloseDisplay(display)
            lib.XSetErrorHandler(previous)


def atom(api, name):
    return api[0].XInternAtom(api[1], name.encode(), False)


def property(api, handle, name):
    lib, display, _ = api
    kind, count, after, bits, data = C.c_ulong(), C.c_ulong(), C.c_ulong(), C.c_int(), C.c_void_p()
    status = lib.XGetWindowProperty(display, handle, atom(api, name), 0, 4096, False, 0,
        C.byref(kind), C.byref(bits), C.byref(count), C.byref(after), C.byref(data))
    try:
        if status or not data.value:
            return []
        if bits.value == 32:
            return list(C.cast(data, C.POINTER(C.c_ulong))[:count.value])
        return C.string_at(data, count.value) if bits.value == 8 else []
    finally:
        if data.value:
            lib.XFree(data)


def owned(api):
    lib, display, root = api
    # The WM list finds reparented windows. Root children also find newly
    # created windows before the WM has added them to that list.
    candidates = set(property(api, root, '_NET_CLIENT_LIST'))
    parent, returned, count = C.c_ulong(), C.c_ulong(), C.c_uint()
    children = C.POINTER(C.c_ulong)()
    if lib.XQueryTree(display, root, C.byref(returned), C.byref(parent), C.byref(children), C.byref(count)):
        try:
            candidates.update(children[:count.value])
        finally:
            if children:
                lib.XFree(children)
    return {w for w in candidates if property(api, w, '_NET_WM_PID') == [os.getpid()]}


def handles():
    with connection() as api:
        return owned(api) if api else set()


def message(api, handle, name, values):
    event = Event()
    event.client = ClientMessage(33, 0, True, api[1], handle, atom(api, name), 32,
                                 (C.c_long*5)(*values))
    api[0].XSendEvent(api[1], api[2], False, (1 << 20) | (1 << 19), C.byref(event))


def set_title(handle, text):
    with connection() as api:
        if api and handle in owned(api):
            encoded = text.encode('utf-8')
            if property(api, handle, '_NET_WM_NAME') != encoded:
                api[0].XChangeProperty(api[1], handle, atom(api, '_NET_WM_NAME'), atom(api, 'UTF8_STRING'),
                                      8, 0, encoded, len(encoded))
                api[0].XFlush(api[1])


def show(handle):
    with connection() as api:
        if api and handle in owned(api):
            api[0].XMapRaised(api[1], handle)
            message(api, handle, '_NET_ACTIVE_WINDOW', [1, 0, 0, 0, 0])
            api[0].XFlush(api[1])


def size_new(handle, title, width, height):
    with connection() as api:
        if not api or handle not in owned(api):
            raise RuntimeError('The new Blender help window could not be identified on X11.')
        # Size relative to the calling Blender window, which also works when
        # separate monitors have different resolutions. Respect the WM work area.
        work = property(api, api[2], '_NET_WORKAREA')
        x, y, available_width, available_height = work[:4] if len(work) >= 4 else (0, 0, width, height)
        width, height = min(width, available_width), min(height, available_height)
        message(api, handle, '_NET_WM_STATE', [0, atom(api, '_NET_WM_STATE_MAXIMIZED_HORZ'),
                atom(api, '_NET_WM_STATE_MAXIMIZED_VERT'), 1, 0])
        api[0].XMoveResizeWindow(api[1], handle, x+(available_width-width)//2,
                                 y+(available_height-height)//2, width, height)
        api[0].XFlush(api[1])
    set_title(handle, title)
