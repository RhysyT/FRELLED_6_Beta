"""Brief panel status with diagnostic detail in Blender's system console."""
from contextlib import redirect_stdout
from io import StringIO
import re
import bpy

_last_details = {}
_line = None


def finish_line():
    global _line
    if _line is not None:
        print(flush=True)
        _line = None


def console(message):
    finish_line()
    print('FRELLED:', message, flush=True)


def importing(scene, message, projection, complete):
    global _line
    key = (scene.as_pointer(), projection)
    if _line is not None and _line[0] != key: finish_line()
    text = 'FRELLED: '+message
    width = max(len(text), _line[1] if _line is not None else 0)
    print('\r'+text.ljust(width), end='\n' if complete else '', flush=True)
    _line = None if complete else (key, width)


def redraw(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas: area.tag_redraw()


def draw_window():
    """Redraw without Blender's routine timing report. Retain other diagnostics."""
    output = StringIO()
    try:
        with redirect_stdout(output):
            bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
    finally:
        for line in output.getvalue().splitlines():
            from . import diagnostics
            routine = line.startswith('Warning: 1 ') and 'Draw window and swap:' in line
            if routine:
                diagnostics.record(line)
            if diagnostics.verbose or not routine:
                print(line)
            else:
                diagnostics._write((line + '\n').encode('utf-8'))


def status(scene, message, detail=None):
    key = scene.as_pointer()
    if scene.frelled.status != message:
        scene.frelled.status = message
        match = re.fullmatch(r'(?:Importing|Preparing) (XY|XZ|ZY): (\d+)/(\d+)', message)
        export = re.fullmatch(r'Exporting slices: (\d+)/(\d+)(?: \(.*\))?', message)
        if match:
            importing(scene, message, match[1], match[2] == match[3])
        elif export:
            importing(scene, message, 'EXPORT', export[1] == export[2])
        elif message and not message.startswith('Preparing GPU '):
            console(message)
        _last_details.pop(key, None)
        redraw(scene)
    if detail and _last_details.get(key) != (message, detail):
        console(detail)
        _last_details[key] = (message, detail)
