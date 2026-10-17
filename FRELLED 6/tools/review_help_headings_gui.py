"""Isolated native help-window checks driven by a small command queue."""
from pathlib import Path
import json
import sys
import time
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/help-headings/20261016'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    sys.path.insert(0, str(ROOT))
    import viewer
    from viewer import panel_help as h, catalogue_help as q
    viewer.register()
    main = bpy.context.window
    main.scene['frelled_viewer'] = True
    h.PAGES['heading_fixture'] = ('Heading test', str(OUT / 'heading-fixture.md'))
    seen = {}
    current = None
    old_draw, old_label = h.draw_content, h.wrapped_label

    class Layout:
        def __init__(self, native):
            self.native = native

        def __getattr__(self, name):
            return getattr(self.native, name)

        def panel(self, identifier, **kwargs):
            header, body = self.native.panel(identifier, **kwargs)
            seen[current]['panels'].append(dict(id=identifier, opened=body is not None))
            return header, body

    def draw(layout, context, blocks, page):
        global current
        current = page
        seen[page] = dict(panels=[], labels=[])
        try:
            old_draw(Layout(layout), context, blocks, page)
        finally:
            current = None

    def label(layout, context, text):
        if current is not None:
            seen[current]['labels'].append(text)
        old_label(layout, context, text)

    h.draw_content, h.wrapped_label = draw, label
    report = {}
    state = dict(last=0, started=time.monotonic(), commands=[])

    def check(name, value):
        assert value, name
        report[name] = True

    def target(page):
        window, area = h.help_window(bpy.context, page)
        return window, area, next(r for r in area.regions if r.type == 'WINDOW')

    def output():
        (OUT / 'gui-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        (OUT / 'gui-state.json').write_text(json.dumps(seen, indent=2), encoding='utf-8')

    def tick():
        try:
            assert time.monotonic() - state['started'] < 900, 'GUI check timeout'
            queue = OUT / 'commands.json'
            if not state['commands'] and queue.exists():
                try:
                    message = json.loads(queue.read_text(encoding='utf-8-sig'))
                except (OSError, json.JSONDecodeError):
                    return .2
                if message['id'] > state['last']:
                    state['last'] = message['id']
                    state['commands'] = message['commands']
            if not state['commands']:
                return .2
            command = state['commands'].pop(0)
            action, *args = command
            if action == 'wait':
                return args[0]
            if action == 'open':
                with bpy.context.temp_override(window=main):
                    h.open_help(bpy.context, args[0])
            elif action == 'query':
                with bpy.context.temp_override(window=main):
                    q.open_help(bpy.context, 'GLOBAL')
            elif action == 'shot':
                window, area, region = target(args[0])
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT / args[1]))
            elif action == 'click':
                window, area, region = target(args[0])
                x, y = args[1], window.height - args[2]
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
                window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
                window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
            elif action == 'scroll':
                window, area, region = target(args[0])
                event = 'WHEELDOWNMOUSE' if args[1] > 0 else 'WHEELUPMOUSE'
                for _ in range(abs(args[1])):
                    window.event_simulate(type=event, value='PRESS', x=region.width//2, y=region.height//2)
            elif action == 'verify':
                page, name, opened = args
                check(name, [i for i, panel in enumerate(seen[page]['panels']) if panel['opened']] == opened)
                if page == 'heading_fixture':
                    check(name+'_group_boundary', any(text.startswith('FOLLOWING GROUP CONTENT') for text in seen[page]['labels']))
                    check(name+'_main_boundary', any(text.startswith('FOLLOWING MAIN CONTENT') for text in seen[page]['labels']))
            elif action == 'close':
                window, area, region = target(args[0])
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.frelled.panel_help_close()
            elif action == 'finish':
                check('isolated_preferences', not bpy.context.preferences.use_preferences_save)
                check('advanced_query_help_coexists', q.help_window(bpy.context, 'GLOBAL') is not None)
                check('mapping_has_nine_foldouts', len(seen['mapping']['panels']) == 9)
                output()
                with bpy.context.temp_override(window=main):
                    bpy.ops.wm.quit_blender()
                return None
            output()
            return .35
        except Exception:
            (OUT / 'gui-failure.txt').write_text(traceback.format_exc(), encoding='utf-8')
            output()
            with bpy.context.temp_override(window=main):
                bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=2)
