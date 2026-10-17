"""Offline busy-state input/recovery and Conditions help appearance check."""
from pathlib import Path
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/advanced-catalogues/conditions-help-busy'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as h, catalogue_queries as q, help_window_geometry as g
draw_states = []
original_draw = q.FRELLED_OT_catalogue_dialog.draw
def audited_draw(self, context):
    draw_states.append({'busy': bool(q.active), 'status': context.scene.frelled_catalogues.status})
    original_draw(self, context)
q.FRELLED_OT_catalogue_dialog.draw = audited_draw
viewer.register()
main = bpy.context.window
area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
main.scene['frelled_viewer'] = True
p = main.scene.frelled_catalogues
p.tab = 'CONDITIONS'
q.set_columns(p, [dict(name='T', datatype='int')])
q.add_rule(p, column='T', op='IN', value='1,3,7')
phase = 0
report = {'checks': {}, 'fixture': 'Controlled job state, no worker/network/FITS'}

def check(name, value):
    assert value, name
    report['checks'][name] = True

def run():
    global phase
    try:
        if phase == 0:
            q.active = {'scene': main.scene, 'directory': OUT}
            p.status = q.QUERY_PROGRESS
            with bpy.context.temp_override(window=main, area=area, region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
        elif phase == 1:
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'busy.png'))
            # Coordinates verified against the isolated 1920x1001 busy screenshot.
            main.event_simulate(type='MOUSEMOVE', value='NOTHING', x=430, y=716)
            main.event_simulate(type='LEFTMOUSE', value='PRESS', x=430, y=716)
            main.event_simulate(type='LEFTMOUSE', value='RELEASE', x=430, y=716)
        elif phase == 2:
            check('disabled_tab_ignores_click', p.tab == 'CONDITIONS')
            # Direct help action here permits inspection independently of its disabled button.
            with bpy.context.temp_override(window=main, area=area, region=region):
                h.open_help(bpy.context, 'CONDITIONS')
        elif phase == 3:
            window, help_area = h.help_window(bpy.context, 'CONDITIONS')
            check('conditions_title', g.title(h.native_handle(window)) == 'Advanced query : conditions and filters')
            with bpy.context.temp_override(window=window, area=help_area):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'conditions.png'))
                bpy.ops.frelled.catalogue_help_close()
            # End the fixture operation and redraw the existing dialogue.
            with bpy.context.temp_override(window=main, area=area, region=region):
                check('cancel_available', bpy.ops.frelled.catalogue_action(action='CANCEL') == {'FINISHED'})
            check('job_cleared', q.active is None)
            q.redraw()
        elif phase == 4:
            with bpy.context.temp_override(window=main):
                bpy.ops.screen.screenshot(filepath=str(OUT / 'ready.png'))
            check('dialogue_refreshes_after_cancel', any(not s['busy'] and 'cancelled' in s['status'] for s in draw_states))
            check('filter_state_preserved', len(p.rules) == 1 and p.rules[0].value == '1,3,7')
            check('default_stage_post', p.rules[0].stage == 'POST')
            main.event_simulate(type='ESC', value='PRESS', x=430, y=716)
            main.event_simulate(type='ESC', value='RELEASE', x=430, y=716)
        elif phase == 5:
            check('popup_references_cleaned', not q._DIALOG_REGIONS)
            viewer.unregister()
            viewer.register()
            viewer.unregister()
            check('registration_cycle', True)
            report['draw_states'] = draw_states
            (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
            print('BUSY_HELP', len(report['checks']), 'checks passed', flush=True)
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 1.5
    except Exception:
        q.active = None
        report['failure'] = traceback.format_exc()
        (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
        print(report['failure'], flush=True)
        with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(run, first_interval=2)
