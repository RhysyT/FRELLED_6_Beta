"""Actual mapping layouts in a disposable scene and asserted isolated config."""
from pathlib import Path
import json
import sys
import time
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
WORDING = '--wording' in sys.argv
OUT = ROOT/('work/viewer-checks/mapping-wording/gui' if WORDING else 'work/viewer-checks/mapping-shell/gui'); OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref(); raise SystemExit
import viewer
from viewer import mapping as m, regions, analysis, navigation, runtime
for cls in (analysis.FRELLED_PT_analysis_files, analysis.FRELLED_PT_analysis_coordinates,
            navigation.FRELLED_PT_navigation, regions.FRELLED_PT_regions):
    cls.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
phase = 0; case = 0; capture = False; started = time.monotonic(); report = {}
cases = [(key, {}) for key in m.SPEC]
cases += [('RENZOGRAM', {'palette':'SINGLE', 'display':'TRANSPARENT'}),
          ('FLUX_CONTOURS', {'spacing':'MULTIPLY','scaling':'NORMALISED','display':'TRANSPARENT'}),
          ('SURVEY', {'survey':'CUSTOM','survey_format':'BAND','advanced':True,'display':'TRANSPARENT'})]
if WORDING:
    cases = [('FLUX_CONTOURS', {}), ('FLUX_CONTOURS', {'palette':'SINGLE'}),
             ('ISOSURFACES', {}), ('FLUX', {}), ('AXES', {})]


def event(kind, value, x, y):
    bpy.context.window.event_simulate(type=kind, value=value, x=int(x), y=int(y))


def run():
    global phase, case, capture
    try:
        assert time.monotonic() - started < 150
        s = bpy.context.scene
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        ui = next(r for r in area.regions if r.type == 'UI')
        if phase == 0:
            s['frelled_viewer'] = True
            for ob in list(s.objects): bpy.data.objects.remove(ob, do_unlink=True)
            runtime.setup()
            owner = bpy.data.objects.new('Layout_preview_001', bpy.data.meshes.new('Disposable test region'))
            s.collection.objects.link(owner); owner['frelled_region'] = 'CUBOID'
            owner.select_set(True); bpy.context.view_layer.objects.active = owner
            phase = 1; return 2
        if phase == 1:
            ui.active_panel_category = 'FITS Analysis'
            phase = 2; return 2
        if phase == 2:
            report['narrow_width'] = ui.width
            bpy.ops.screen.screenshot(filepath=str(OUT/'narrow-contours.png'))
            event('MOUSEMOVE','NOTHING',ui.x+ui.width-2,ui.y+ui.height*.6)
            phase = 3; return .3
        if phase == 3:
            event('LEFTMOUSE','PRESS',ui.x+ui.width-2,ui.y+ui.height*.6)
            phase = 4; return .3
        if phase == 4:
            event('MOUSEMOVE','NOTHING',ui.x+570,ui.y+ui.height*.6)
            phase = 5; return .3
        if phase == 5:
            event('LEFTMOUSE','RELEASE',ui.x+570,ui.y+ui.height*.6)
            phase = 6; return 1
        if phase == 6:
            report['normal_width'] = ui.width
            assert ui.width >= 390, ('Sidebar resize failed', ui.width)
            phase = 7
        if phase == 7:
            if case < len(cases):
                key, values = cases[case]
                if not capture:
                    s.frelled_mapping.product = key
                    p = m.current(s)
                    for attr, value in values.items(): setattr(p, attr, value)
                    area.tag_redraw(); capture = True; return .6
                bpy.ops.screen.screenshot(filepath=str(OUT/f'{case:02d}-{key}.png'))
                case += 1; capture = False; return .2
            # Explicit test fixtures only: the user's viewer is never populated.
            owner = bpy.context.view_layer.objects.active
            for key, variant, hidden in [('FLUX','',False),('FLUX_CONTOURS','',False),
                                          ('SURVEY','SDSS',True),('SURVEY','GALEX',False),('AXES','',False)]:
                ob = bpy.data.objects.new('Disposable visibility fixture', None)
                s.collection.objects.link(ob)
                ob['frelled_mapping_region'] = owner
                ob['frelled_mapping_product'] = key
                ob['frelled_mapping_variant'] = variant
                ob.hide_set(hidden)
            s.frelled_mapping.product = 'FLUX'
            bpy.ops.frelled.mapping_placeholder(action='GENERATE')
            phase = 8; return 1
        if phase == 8:
            bpy.ops.screen.screenshot(filepath=str(OUT/'visibility-fixtures.png'))
            # Generate button coordinates from the inspected 1250x950 layout.
            event('MOUSEMOVE', 'NOTHING', 125, 512)
            phase = 9; return 2
        if phase == 9:
            bpy.ops.screen.screenshot(filepath=str(OUT/'generate-tooltip.png'))
            if WORDING:
                event('MOUSEMOVE', 'NOTHING', 450, 667)
                phase = 9.5; return 2
            with bpy.context.temp_override(area=area, region=ui):
                bpy.ops.wm.call_panel(name='FRELLED_PT_mapping_help', keep_open=True)
            phase = 10; return 1
        if phase == 9.5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'stretch-tooltip.png'))
            s.frelled_mapping.product = 'FLUX_CONTOURS'
            phase = 9.6; return .8
        if phase == 9.6:
            event('MOUSEMOVE', 'NOTHING', 90, 610)
            phase = 9.7; return 2
        if phase == 9.7:
            bpy.ops.screen.screenshot(filepath=str(OUT/'contour-min-tooltip.png'))
            s.frelled_mapping.product = 'AXES'
            phase = 9.8; return .8
        if phase == 9.8:
            # Native popup interaction is covered by check_native_colour_gui.py.
            area.tag_redraw()
            phase = 9.9; return 1
        if phase == 9.9:
            bpy.ops.screen.screenshot(filepath=str(OUT/'axes-native-swatch.png'))
            phase = 12
        if phase == 10:
            bpy.ops.screen.screenshot(filepath=str(OUT/'help.png'))
            event('ESC', 'PRESS', 125, 512)
            phase = 11; return .5
        if phase == 11:
            event('MOUSEMOVE', 'NOTHING', 260, 699)
            event('LEFTMOUSE', 'PRESS', 260, 699)
            event('LEFTMOUSE', 'RELEASE', 260, 699)
            phase = 12; return 1
        if phase == 12:
            if not WORDING: bpy.ops.screen.screenshot(filepath=str(OUT/'product-menu.png'))
            report['all_product_screenshots'] = len(cases)
            report['config'] = bpy.utils.user_resource('CONFIG')
            report['preferences_autosave_disabled'] = not bpy.context.preferences.use_preferences_save
            (OUT/'checks.json').write_text(json.dumps(report, indent=2))
            bpy.ops.wm.quit_blender(); return None
    except Exception:
        report['failure'] = traceback.format_exc(); print(report['failure'])
        (OUT/'checks.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender(); return None
    return .3


bpy.app.timers.register(run, first_interval=2)
