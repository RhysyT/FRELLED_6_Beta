"""Exercise native dialog confirmation in an isolated visible Blender test.

Run with --enable-event-simulate. This tests Blender's event lifecycle, which
background draw checks cannot cover. No data cube or network is used.
"""
from pathlib import Path
import json
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/query-accept'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(ROOT))

import viewer
from viewer import queries

completed = []
original_execute = queries.FRELLED_OT_query_types.execute


def execute(self, context):
    completed.append([item.key for item in context.scene.frelled_queries.types])
    return original_execute(self, context)


queries.FRELLED_OT_query_types.execute = execute
viewer.register()
bpy.context.scene['frelled_viewer'] = True
phase = 0
round_number = 0
report = {}
mouse = '--' in sys.argv and 'mouse' in sys.argv[sys.argv.index('--')+1:]


def step():
    global phase, round_number
    try:
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        if phase == 0:
            # Real scene choices, varied across reopen cycles.
            bpy.ops.frelled.query_type(key='')
            bpy.ops.frelled.query_type(key=('GROUPS:GALAXIES' if round_number % 2 == 0 else 'SIMBAD:PN'))
            window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=0, y=0)
            phase = .5
            return .2
        if phase == .5:
            with bpy.context.temp_override(area=area, region=region):
                bpy.ops.frelled.query_types('INVOKE_DEFAULT')
            phase = 1
            return .6
        if phase == 1:
            if round_number == 0:
                bpy.ops.screen.screenshot(filepath=str(OUT / 'native-dialog.png'))
            if mouse:
                # Fixture coordinates from native-dialog.png, with the popup
                # anchored at (0, 0). Blender's window Y starts at the bottom.
                assert window.width == 1920 and window.height == 1001
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=150, y=31)
                window.event_simulate(type='LEFTMOUSE', value='PRESS', x=150, y=31)
                window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=150, y=31)
            else:
                window.event_simulate(type='RET', value='PRESS')
                window.event_simulate(type='RET', value='RELEASE')
            phase = 2
            return .6
        expected = ['GROUPS:GALAXIES' if round_number % 2 == 0 else 'SIMBAD:PN']
        assert len(completed) == round_number + 1, ('Confirmation did not execute', completed)
        assert completed[-1] == expected
        assert [item.key for item in bpy.context.scene.frelled_queries.types] == expected
        round_number += 1
        if round_number < 10:
            phase = 0
            return .3
        report.update(native_confirm_cycles=round_number, choices_preserved=True,
                      completed=completed, preferences_autosave=False, mouse=mouse)
        bpy.ops.screen.screenshot(filepath=str(OUT / 'after-confirmation.png'))
    except Exception:
        report['failure'] = traceback.format_exc()
        print(report['failure'], flush=True)
    (OUT / ('mouse-checks.json' if mouse else 'checks.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('QUERY_ACCEPT', report, flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(step, first_interval=2)
