"""Native review of all object-type choices at the existing dialog width."""
from pathlib import Path
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'FRELLED 6/work/object-type-grid'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
p = scene.frelled_queries
p.types.clear(); p.type_search = ''; p.type_tab = 'NED'
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
checks = []
state = {'step': 0}

def check(condition, message):
    assert condition, message
    checks.append(message)

def escape():
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')

def click(name):
    path = OUT/(name+'.json')
    if not path.exists(): return False
    point = json.loads(path.read_text()); path.unlink()
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', **point)
    window.event_simulate(type='LEFTMOUSE', value='PRESS', **point)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', **point)
    return True

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def tick():
    try:
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            step = state['step']
            if step == 0:
                viewer.runtime.setup()
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=800, y=800)
            elif step == 1:
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 2:
                screenshot('ned')
            elif step == 3:
                if not click('click-ned-other'): return 1
            elif step == 4:
                check('NED:Other' in {item.key for item in p.types}, 'Last NED type can be selected from the third column')
                screenshot('ned-selected')
                escape()
            elif step == 5:
                p.type_tab = 'SIMBAD'
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 6:
                screenshot('simbad')
            elif step == 7:
                if not click('click-simbad-x'): return 1
            elif step == 8:
                check({item.key for item in p.types} == {'NED:Other', 'SIMBAD:X'}, 'Last SIMBAD type can be selected and NED choice is retained')
                screenshot('simbad-selected')
                escape()
            elif step == 9:
                p.type_search = 'source'
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 10:
                screenshot('search')
                check(len(viewer.query_types.choices('SIMBAD', p.type_search)) == 2, 'Name search retains both source matches')
                escape()
            elif step == 11:
                p.type_search = 'no-such-type'
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 12:
                screenshot('no-matches')
                check(not viewer.query_types.choices('SIMBAD', p.type_search), 'Unmatched search leaves a clear empty result')
                escape()
            elif step == 13:
                p.type_search = ''; p.type_tab = 'GROUPS'
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 14:
                screenshot('basic-categories')
                escape()
            elif step == 15:
                p.type_tab = 'NED'
                for key, _, _ in viewer.query_types.choices('NED'):
                    if key not in {item.key for item in p.types}:
                        bpy.ops.frelled.query_type(key=key)
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            elif step == 16:
                screenshot('ned-all-selected')
                check(len(p.types) == 32, 'All NED types and the existing SIMBAD choice remain selectable')
                escape()
            elif step == 17:
                bpy.ops.frelled.query_type(key='')
                check(not p.types, 'Clear all retains its existing behaviour')
                (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks), checks=checks), indent=2))
                bpy.ops.wm.quit_blender()
                return None
            state['step'] += 1
            (OUT/'state.json').write_text(json.dumps(state))
        return 1.5
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(tick, first_interval=3)
