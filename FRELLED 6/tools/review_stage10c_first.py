"""Isolated native UI inspection and live cursor-timer verification."""
from pathlib import Path
import sys, json, traceback
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10c/first-2026-10-13'
sys.path.insert(0, str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import runtime, navigation as nav, analysis, modes
    viewer.register()
    state = {'step':0}; report = {}
    def check(name, value):
        assert value, name
        report[name] = True
    def cursor_click(w, region, dx, dy):
        x = region.x+region.width//2+dx
        y = region.y+region.height//2+dy
        w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
        w.event_simulate(type='RIGHTMOUSE',value='PRESS',shift=True,x=x,y=y)
        w.event_simulate(type='RIGHTMOUSE',value='RELEASE',shift=True,x=x,y=y)
    def tick():
        try:
            w = bpy.context.window
            area = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            s = w.scene
            p = s.frelled_navigation
            step = state['step']
            if step == 0:
                s['frelled_viewer'] = True
                runtime.configure_view(area)
                s.frelled.filepath = str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
                s.frelled.spectral_stretch = 2
                s.frelled_analysis.line_width = .2
                check('axes_redraw', analysis.redraw(s))
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.frelled.navigate(action='XY')
                runtime.frame_cube(s, (80,270,300))
                s.frelled_navigation.pixels = (150,135,40)
                p.auto = True
                next(r for r in area.regions if r.type=='UI').active_panel_category = 'FITS Display'
                state['step']=1; return 3
            if step == 1:
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'display-panels.png'))
                state['cursor'] = tuple(s.cursor.location)
                left = next(r for r in area.regions if r.type=='UI')
                # Expand the affected panel in the unchanged development template.
                x = left.x+130; y = left.y+left.height-628
                w.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
                w.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
                w.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
                cursor_click(w,region,40,30)
                state['step']=2; return .5
            if step == 2:
                check('native_cursor_placement', not np.allclose(s.cursor.location,state['cursor']))
                check('timer_reads_native_cursor', np.allclose(p.pixels, nav.cursor_pixels(s), atol=1e-4))
                world = nav.source(s).evaluate([nav.cursor_pixels(s)])[0]
                check('timer_reads_all_coordinates', np.allclose([p.longitude,p.latitude,p.spectral],world,atol=.02))
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'navigation-auto.png'))
                    bpy.ops.screen.screenshot(filepath=str(OUT/'advanced-import.png'))
                p.longitude += .001
                check('live_coordinate_moves_cursor', not np.allclose(s.cursor.location, state['cursor']))
                p.auto = False
                state['pixels'] = tuple(p.pixels)
                cursor_click(w,region,-40,-30)
                state['step']=3; return .5
            if step == 3:
                check('timer_off_retains_fields', tuple(p.pixels) == state['pixels'])
                next(r for r in area.regions if r.type=='UI').active_panel_category = 'FITS Analysis'
                area.tag_redraw()
                state['step']=4; return 1
            if step == 4:
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-panels.png'))
                    bpy.ops.wm.call_panel(name='FRELLED_PT_help_navigation', keep_open=True)
                state['step']=5; return 1
            if step == 5:
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'navigation-help.png'))
                w.event_simulate(type='ESC',value='PRESS')
                w.event_simulate(type='ESC',value='RELEASE')
                state['step']=6; return .5
            if step == 6:
                # Capture lower Analysis panels to inspect their added help icons.
                left = next(r for r in area.regions if r.type=='UI')
                x = left.x+left.width//2; y = left.y+left.height//2
                for _ in range(10):
                    w.event_simulate(type='WHEELDOWNMOUSE',value='PRESS',x=x,y=y)
                state['step']=7; return 1
            if step == 7:
                with bpy.context.temp_override(window=w,area=area,region=region):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-lower.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
                (OUT/'gui-regions.json').write_text(json.dumps([(r.type,r.width,r.height,r.alignment) for r in area.regions]))
                viewer.unregister()
                bpy.ops.wm.quit_blender()
            return 1
        except Exception:
            (OUT/'gui-failure.txt').write_text(traceback.format_exc())
            bpy.ops.wm.quit_blender()
    bpy.app.timers.register(tick, first_interval=3)
