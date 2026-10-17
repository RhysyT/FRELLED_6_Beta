"""Disposable native colour popup inspection via Blender's simulated events.

Run with an isolated config and --enable-event-simulate. A commands.json queue
allows screenshot-derived coordinates to be used without guessing popup bounds.
"""
from pathlib import Path
import json
import sys
import time
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/native-colour/gui'; OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref(); raise SystemExit
import viewer
from viewer import analysis, navigation, regions, runtime
for cls in (analysis.FRELLED_PT_analysis_files, analysis.FRELLED_PT_analysis_coordinates,
            navigation.FRELLED_PT_navigation):
    cls.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
phase = 0; last = 0; pending = []; started = time.monotonic()
report = {'config': bpy.utils.user_resource('CONFIG'), 'events': []}


def event(kind, value, x, y):
    bpy.context.window.event_simulate(type=kind, value=value, x=int(x), y=int(y))


def run():
    global phase, last, pending
    try:
        assert time.monotonic()-started < 420, 'Inspection timeout'
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        ui = next(r for r in area.regions if r.type == 'UI')
        s = bpy.context.scene
        if phase == 0:
            s['frelled_viewer'] = True
            for ob in list(s.objects): bpy.data.objects.remove(ob, do_unlink=True)
            runtime.setup()
            regions.add(bpy.context)
            s.frelled_regions.colour = (.15, .45, .7)
            s.frelled_mapping.product = 'AXES'
            phase = 1; return 2
        if phase == 1:
            ui.active_panel_category = 'FITS Analysis'
            phase = 2; return 2
        if phase == 2:
            x, y = ui.x+ui.width-2, ui.y+ui.height*.6
            pending = [('event','MOUSEMOVE','NOTHING',x,y), ('event','LEFTMOUSE','PRESS',x,y),
                       ('event','MOUSEMOVE','NOTHING',ui.x+570,y), ('event','LEFTMOUSE','RELEASE',ui.x+570,y),
                       ('wait',1), ('shot','layout.png')]
            phase = 3
        if not pending:
            queue = OUT/'commands.json'
            if queue.exists():
                try: message = json.loads(queue.read_text())
                except (OSError, json.JSONDecodeError): return .3  # Writer may be replacing the queue.
                if message['id'] > last:
                    last = message['id']; pending = message['commands']
        if pending:
            cmd = pending.pop(0); report['events'].append(cmd)
            if cmd[0] == 'click':
                x,y = cmd[1:]
                pending = [('event','MOUSEMOVE','NOTHING',x,y), ('event','LEFTMOUSE','PRESS',x,y),
                           ('event','LEFTMOUSE','RELEASE',x,y), ('wait',1)] + pending
            elif cmd[0] == 'event': event(*cmd[1:])
            elif cmd[0] == 'wait': return cmd[1]
            elif cmd[0] == 'shot': bpy.ops.screen.screenshot(filepath=str(OUT/cmd[1]))
            elif cmd[0] == 'quit':
                report['preferences_autosave_disabled'] = not bpy.context.preferences.use_preferences_save
                (OUT/'checks.json').write_text(json.dumps(report, indent=2))
                bpy.ops.wm.quit_blender(); return None
        return .3
    except Exception:
        report['failure'] = traceback.format_exc(); print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender(); return None


bpy.app.timers.register(run, first_interval=2)
