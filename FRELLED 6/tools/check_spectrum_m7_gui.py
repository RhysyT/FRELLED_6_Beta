"""Timer-driven M6 panel and Graphical lifecycle check in isolated Blender UI."""
import json
from pathlib import Path
import sys
import time
import traceback
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
TOOLTIPS = '--tooltips' in sys.argv
OUT = ROOT/'work/spectral-controls'/'gui-m7-entry'; OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
assert (OUT/'config').is_dir(), 'Create the isolated configuration directory before launching Blender.'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref(); raise SystemExit
import viewer
from viewer import spectrum_ui as ui, regions, runtime
# Show only the panel under review in this task-owned test window.
for module in (viewer.analysis, viewer.navigation, viewer.regions, viewer.mapping,
               viewer.queries, viewer.catalogue_queries, viewer.fits_export):
    for cls in module.CLASSES:
        if issubclass(cls, bpy.types.Panel):
            cls.bl_options = {'DEFAULT_CLOSED'}
viewer.register(); ui.ROOT = OUT
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
source = sorted((ROOT/'work/spectral-controls').glob('science-*/cube.fits'), key=lambda p:p.stat().st_mtime)[-1]
scene.frelled_analysis.filepath = str(source); scene.frelled_analysis.convention = 'VELO'
scene.frelled_analysis.rest_frequency = '1420.40575 MHz'
ob = regions.create(bpy.context, 'Target_001', 'CUBOID', (6.5,50,6.5), np.diag([9,14,9]))
keys = list((OUT/'Mbspect/Target_001').glob('.*.region.json'))
if keys:
    ob['frelled_spectrum_id'] = json.loads(keys[0].read_text())['id']
p = scene.frelled_spectrum; p.position_fit = True; p.plot_mode = 'graphical_png'; p.pre_hanning = 3; p.hanning = '3'
runtime.setup()
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
area.spaces.active.show_region_ui = True
area.spaces.active.region_3d.view_location = (6.5,50,6.5)
area.spaces.active.region_3d.view_distance = 25
state = dict(step=-4, redraw_ticks=0); started = time.monotonic()

def tick():
    try:
        assert time.monotonic()-started < 90, 'GUI timeout'
        step = state['step']; state['redraw_ticks'] += 1
        if step < 0:
            region = next(r for r in area.regions if r.type == 'UI')
            window = bpy.context.window; y = area.y+area.height-120
            x = region.x+region.width-1 if step < -2 else 400
            event = {-4:('MOUSEMOVE','NOTHING'), -3:('LEFTMOUSE','PRESS'),
                     -2:('MOUSEMOVE','NOTHING'), -1:('LEFTMOUSE','RELEASE')}[step]
            window.event_simulate(type=event[0],value=event[1],x=x,y=y)
            state['step'] += 1
        elif step == 0:
            state['sidebar_width'] = next(r for r in area.regions if r.type == 'UI').width
            next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
            state['step'] = 1
        elif step == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'controls.png'))
            p.symmetric = True
            state['step'] = 2
        elif step == 2:
            assert not p.x_auto
            bpy.ops.screen.screenshot(filepath=str(OUT/'range.png'))
            p.symmetric = False; p.x_min = -1500; p.x_max = 2500
            state['step'] = 3
        elif step == 3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'manual.png'))
            p.x_auto = True
            if TOOLTIPS:
                state['step'] = 30; state['hover_ticks'] = 0
                bpy.context.window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=170,y=bpy.context.window.height-319)
            else:
                bpy.ops.frelled.spectrum_run(save_mode='quick'); state['step'] = 4
        elif 30 <= step <= 34:
            if state['hover_ticks'] == -1:
                x, y = {31:(340,319),32:(340,481),33:(130,590),34:(300,590)}[step]
                bpy.context.window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=bpy.context.window.height-y)
                state['hover_ticks'] = 0
                return .5
            state['hover_ticks'] += 1
            if state['hover_ticks'] < 5:
                return .5
            name = {30:'x-axis',31:'weighting',32:'baseline',33:'quick',34:'full'}[step]
            bpy.ops.screen.screenshot(filepath=str(OUT/('tooltip-'+name+'.png')))
            if step == 34:
                bpy.context.window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=900,y=650)
                bpy.ops.frelled.spectrum_run(save_mode='quick'); state['step'] = 4
            else:
                bpy.context.window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=900,y=650)
                state['step'] += 1; state['hover_ticks'] = -1
        elif step == 4:
            if ui.active and p.results and p.results[0].status == 'complete':
                state['ticks_at_complete'] = state['redraw_ticks']; state['step'] = 5
        elif step == 5:
            if state['redraw_ticks']-state['ticks_at_complete'] < 5:
                return .5
            state['worker_alive_with_completed_science'] = ui.active['process'].poll() is None
            bpy.ops.screen.screenshot(filepath=str(OUT/'completed.png'))
            assert bpy.ops.frelled.spectrum_position(move_region=True) == {'FINISHED'}
            bpy.ops.frelled.spectrum_cancel()
            state['preview_closed'] = ui.active is None
            state['completed_status_retained'] = p.results[0].status == 'complete'
            result = json.loads(p.results[0].details)
            state['combined_png_saved'] = Path(result['plotting']['path']).is_file()
            state['clean_results'] = all(v.suffix in ('.txt','.png') for v in Path(result['results_directory']).iterdir())
            state['step'] = 6
        else:
            bpy.ops.screen.screenshot(filepath=str(OUT/'moved.png'))
            (OUT/'checks.json').write_text(json.dumps(state, indent=2))
            bpy.ops.wm.quit_blender(); return None
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc())
        ui.cancel(); bpy.ops.wm.quit_blender(); return None
    return .5

bpy.app.timers.register(tick, first_interval=1.)


