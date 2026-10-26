"""Small real-cube checks for the second Stage 10b request."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
from contextlib import redirect_stdout
import io, json, sys
import bpy
import numpy as np
from astropy.io import fits
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('stage10b/navigation-2026-10-13')
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import (navigation as nav, navigation_coordinates as nc, modes, geometry,
                    progress, runtime, regions, sampling, jobs)
viewer.register();check_setup_project()
s = bpy.context.scene; s['frelled_viewer'] = True
for ob in list(s.objects): bpy.data.objects.remove(ob, do_unlink=True)
report = {}
def check(name, condition):
    assert condition, name
    report[name] = True
def close(name, actual, expected): check(name, np.allclose(actual, expected, atol=1e-5, rtol=0))

shape = (60,8,10)
data = np.arange(np.prod(shape), dtype=np.float32).reshape(shape)
data[49,2,3] = 1000000.
flux = data.copy(); flux[49,2,3] = 0.; flux[3,2,3] = 2000000.
display = OUT/'display-sn.fits'; analysis = OUT/'analysis-flux.fits'
fits.PrimaryHDU(data).writeto(display, overwrite=True)
fits.PrimaryHDU(flux).writeto(analysis, overwrite=True)
s.frelled.filepath = str(display); s.frelled_analysis.filepath = str(analysis)
s.frelled_analysis.convention = 'PIXELS'
s.frelled.spectral_stretch = 2.5
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
def view(action):
    with bpy.context.temp_override(area=area, region=region):
        return bpy.ops.frelled.navigate(action=action)
view('XY'); nav.place(s, [3,2,10])
check('peak_display_not_analysis', view('PEAK') == {'FINISHED'} and nav.cursor_pixels(s)[2] == 49)
check('analysis_source_unchanged', nav.source(s).identity[0] == str(analysis.resolve()))
for p, axis in (('XZ',1), ('ZY',0)):
    view(p); nav.place(s, [3,2,10])
    start = nav.cursor_pixels(s).copy()
    expected = nc.peak(nav.display_source(s), start, p)
    check('peak_display_'+p, view('PEAK') == {'FINISHED'})
    close('peak_position_'+p, nav.cursor_pixels(s), expected)
original_analysis = s.frelled_analysis.filepath
s.frelled_analysis.filepath = ''
view('XY'); nav.place(s, [3,2,10])
check('peak_works_without_analysis_file', view('PEAK') == {'FINISHED'} and nav.cursor_pixels(s)[2] == 49)
s.frelled_analysis.filepath = original_analysis

worker_dir = OUT/'relay-fixture'; worker_dir.mkdir(exist_ok=True)
(worker_dir/'worker.log').write_text('Coordinator PID: 123; Python: fixture\nWorker PIDs: 456\nExporting slices: 60/60\nScientific error remains visible\n')
worker_output = io.StringIO()
with redirect_stdout(worker_output):
    jobs.relay_worker(dict(process=object(),directory=worker_dir,scratch=worker_dir,scene=s),final=True)
check('worker_diagnostics_quiet_science_messages_retained', 'PID' not in worker_output.getvalue() and
      'Exporting slices: 60/60' in worker_output.getvalue() and 'Scientific error remains visible' in worker_output.getvalue())

paths = {}
for p, axis in sampling.AXIS.items():
    directory = OUT/p; directory.mkdir(exist_ok=True)
    paths[p] = []
    for i in range(shape[axis]):
        path = directory/f'{i:03}.png'
        plane = np.take(data, i, axis=axis)
        Image.fromarray(np.asarray(plane % 65535, dtype=np.uint16)).save(path)
        paths[p].append(str(path))
manifest = dict(version=2,success=True,source=str(display),shape=list(shape),hdu=0,
                settings=dict(low=0.,high=1000000.,log=False),encoding=sampling.ENCODING,
                indices=sampling.indices(list(shape)),projections=paths,sparse_factor=0)
token = 'stage10b-navigation'
stream = io.StringIO()
with redirect_stdout(stream):
    for message in geometry.build_cube(s, manifest, token, '3D'): progress.status(s, message)
    progress.finish_line()
log = stream.getvalue(); (OUT/'import-console.txt').write_text(log)
check('projection_final_counts', all(f'Importing {p}: {shape[axis]}/{shape[axis]}' in log
                                    for p,axis in sampling.AXIS.items()))
check('import_updates_use_carriage_return', '\rFRELLED: Importing XY: 16/60' in log)
# Simulate how a console displays carriage-return updates.
visible = [line.split('\r')[-1].rstrip() for line in log.split('\n') if line.strip()]
check('one_completed_line_per_projection', len([line for line in visible if 'Importing ' in line]) == 3)
check('no_gpu_console_progress', 'Preparing GPU' not in log)
s['frelled_dataset'] = token; s['frelled_manifest'] = json.dumps(manifest)
for message in geometry.build_cube(s, manifest, token, '2D'): progress.status(s, message)
s['frelled_mode'] = '2D'; s['frelled_projection'] = 'XY'
modes.sync_slice(s)
view('XY'); s.frame_set(50)
s.cursor.location = (3.5,-77,2.5); runtime.tick()
close('mouse_placement_locked_frame50', s.cursor.location, (3.5,49*2.5,2.5))
s.frame_set(51)
close('frame_change_preserves_ra_dec', s.cursor.location, (3.5,50*2.5,2.5))
s.frelled.spectral_stretch = 1.5
close('cursor_follows_live_stretch', s.cursor.location, (3.5,50*1.5,2.5))
for p, axis, index in (('XZ',2,5),('ZY',0,7)):
    view(p); s.frame_set(index+1)
    location = s.cursor.location.copy(); location[axis] = -123
    s.cursor.location = location; nav.lock_cursor_to_slice(s)
    location[axis] = index
    close('cursor_locked_'+p, s.cursor.location, location)
s['frelled_mode'] = '3D'; s.cursor.location = (2,30,4); runtime.tick()
close('three_d_cursor_free', s.cursor.location, (2,30,4))
s['frelled_mode'] = '2D'
owner = regions.create(bpy.context, 'Navigation_001', 'CUBOID', (6,33*1.5,4), np.diag((2,6*1.5,2)))
for ob in s.objects: ob.select_set(False)
owner.select_set(True); bpy.context.view_layer.objects.active = owner
for p, frame in (('XY',34),('XZ',5),('ZY',7)):
    check('region_button_'+p, view(p) == {'FINISHED'} and s.frame_current == frame)
s.frame_set(6)
check('region_same_projection_recentres', view('ZY') == {'FINISHED'} and s.frame_current == 7)
owner.select_set(False); s.frame_set(3); view('ZY')
check('no_selected_region_keeps_frame', s.frame_current == 3)
owner.select_set(True)
other = regions.create(bpy.context, 'Navigation_002', 'CUBOID', (6,6,2), np.diag((2,2,2)))
s.frame_set(6); owner.select_set(True); other.select_set(True); view('ZY')
check('multiple_selected_regions_keep_frame', s.frame_current == 6)
other.select_set(False)
# Reuse actual existing geometry with a sparse original-index sequence.
modes._manifests[token]['indices']['XY'] = [0,9,24,49,59]
modes._manifests[token]['projections']['XY'] = [paths['XY'][i] for i in (0,9,24,49,59)]
view('XY')
check('region_centre_uses_nearest_sparse_plane', s.frame_current == 3)
s.cursor.location = (3.5,0,2.5); s.frame_set(4)
close('sparse_cursor_uses_original_channel', s.cursor.location, (3.5,49*1.5,2.5))
s.frelled.spectral_stretch = 0
close('zero_stretch_cursor_plane', s.cursor.location, (3.5,0,2.5))
s.frelled.show_fits = False; owner.select_set(True)
check('zero_stretch_region_centre_retained', view('XY') == {'FINISHED'} and s.frame_current == 3)
s.frelled.spectral_stretch = 1.5

prefs = bpy.context.preferences
original_depth = prefs.edit.use_mouse_depth_cursor
prefs.edit.use_mouse_depth_cursor = True; bpy.app.debug_wm = True
runtime.configure_cursor()
check('surface_project_and_operator_debug_disabled', not prefs.edit.use_mouse_depth_cursor and not bpy.app.debug_wm)
view('XZ'); s.frame_set(3); s.frelled.spectral_stretch = 2
check('navigation_does_not_enable_surface_project', not prefs.edit.use_mouse_depth_cursor)
runtime.restore_cursor()
check('surface_project_restored_on_unregister', prefs.edit.use_mouse_depth_cursor is True)
prefs.edit.use_mouse_depth_cursor = original_depth

# Observe redraw notification on the actual worker-completion path.
job_dir = OUT/'levels-fixture'; job_dir.mkdir(exist_ok=True)
result = job_dir/'result.json'
result.write_text(json.dumps(dict(success=True,version=2,source=str(display),levels=[12.,345.])))
class Process:
    def poll(self): return 0
job = dict(scene=s,builder=None,process=Process(),result=result,phase='levels',
           request={'source':str(display)})
original_release, original_relay, original_redraw = jobs.release_worker, jobs.relay_worker, progress.redraw
redraws = []
jobs.release_worker = lambda *a, **k: None
jobs.relay_worker = lambda *a, **k: None
progress.redraw = lambda scene: redraws.append(scene.as_pointer())
jobs.active = job
try: jobs.poll_job()
finally:
    jobs.release_worker, jobs.relay_worker, progress.redraw = original_release, original_relay, original_redraw
check('levels_completion_requests_redraw', s.frelled.data_min == 12 and s.frelled.data_max == 345 and
      jobs.active is None and s.as_pointer() in redraws)
manifest = modes.manifest(s)
s['frelled_manifest'] = json.dumps(manifest)
startup = bpy.data.texts.new('FRELLED_startup.py')
startup.write((ROOT/'viewer/startup.py').read_text()); startup.use_module = True
check_save(filepath=str(OUT/'navigation.blend'))
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('STAGE10B_NAVIGATION:',len(report),'checks passed')
