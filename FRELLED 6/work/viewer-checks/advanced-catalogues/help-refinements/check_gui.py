"""Bounded offline inspection of mapping order and overview/title refinements."""
from pathlib import Path
import json
import sys
import traceback
import bpy

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as h, catalogue_queries as q
viewer.register()
main = bpy.context.window
area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
main.scene['frelled_viewer'] = True
p = main.scene.frelled_catalogues
p.preset = 'CUSTOM'
p.show_columns = False
p.show_mapping = True
names = ['recno', 'RA2000', 'DE2000', 'Zvalue', 'Aband']
q.set_columns(p, [dict(name=n, datatype='double', description=n) for n in names])
assert q.mapping_column_search(p, bpy.context, '') == names
assert q.mapping_column_search(p, bpy.context, 'a') == ['RA2000', 'Zvalue', 'Aband']
report = {'mapping_order': names, 'search_order_checked': True, 'events': []}
pending = []
last = 0
phase = 0

def run():
    global phase, pending, last
    try:
        if phase == 0:
            with bpy.context.temp_override(window=main, area=area, region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            phase = 1
            return 1
        if phase == 1:
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'query.png'))
            phase = 2
        if not pending and (OUT / 'commands.json').exists():
            message = json.loads((OUT / 'commands.json').read_text())
            if message['id'] > last:
                last = message['id']
                pending = message['commands']
        if pending:
            command = pending.pop(0)
            report['events'].append(command)
            kind = command[0]
            window = main if command[1] == 'main' else h.help_window(bpy.context, command[1])[0]
            if kind == 'wait': return command[2]
            if kind == 'event':
                window.event_simulate(type=command[2], value=command[3], x=command[4], y=command[5])
            elif kind == 'shot':
                report['window_size'] = [window.width, window.height]
                with bpy.context.temp_override(window=window):
                    bpy.ops.screen.screenshot(filepath=str(OUT / command[2]))
            elif kind == 'query':
                with bpy.context.temp_override(window=main, area=area, region=region):
                    bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
            elif kind == 'open':
                with bpy.context.temp_override(window=main, area=area, region=region):
                    h.open_help(bpy.context, 'GLOBAL')
            elif kind == 'finish':
                helper = h.help_window(bpy.context, 'GLOBAL')
                if helper:
                    win, help_area = helper
                    with bpy.context.temp_override(window=win, area=help_area):
                        bpy.ops.frelled.catalogue_help_close()
                viewer.unregister()
                viewer.register()
                viewer.unregister()
                report['registration_cycle'] = True
                (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
                with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
                return None
        return .2
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(run, first_interval=2)
