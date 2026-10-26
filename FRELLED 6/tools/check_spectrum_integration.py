"""M6 background Blender lifecycle checks. Outputs only to a unique test folder."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
import json
from pathlib import Path
import sys
import time
from uuid import uuid4
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = check_work('spectral-controls')/('blender-'+uuid4().hex[:10]); OUT.mkdir(parents=True)
import viewer
from viewer import spectrum_ui as ui, spectrum_job, regions, project_folder
viewer.register();check_setup_project()
project_folder.set_directory(bpy.context.scene,str(OUT),adopt=False)
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
source = sorted((check_work('spectral-controls')).glob('science-*/cube.fits'), key=lambda p:p.stat().st_mtime)[-1]
scene.frelled_analysis.filepath = str(source)
scene.frelled_analysis.convention = 'VELO'
scene.frelled_analysis.rest_frequency = '1420.40575 MHz'
p = scene.frelled_spectrum
checks = {}
def check(name, value):
    assert value, name; checks[name] = True
def select(objects):
    for ob in scene.objects: ob.select_set(False)
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
def wait_job(timeout=45):
    deadline = time.monotonic()+timeout
    while ui.active:
        assert time.monotonic() < deadline, 'Worker timeout'
        ui.poll_job(); time.sleep(.05)

check('registered defaults', p.weighting == 'point' and p.margin == 50 and p.position_tolerance == 3 and p.exclude_profile)
check('Pre-Hanning default', p.pre_hanning == 0)
p.pre_hanning = 2
check('Pre-Hanning entry rounds to odd', p.pre_hanning == 3)
p.pre_hanning = 2
check('Pre-Hanning entry can decrease', p.pre_hanning == 1)
p.pre_hanning = 101
check('Pre-Hanning accepts above soft limit', p.pre_hanning == 101)
prop = p.bl_rna.properties['pre_hanning']
check('Pre-Hanning soft limit only', prop.soft_max == 15 and prop.hard_max > 101)
p.pre_hanning = 3
a = regions.create(bpy.context, 'Target_001', 'CUBOID', (6.5, 50, 6.5), np.diag([9,14,9]))
b = regions.create(bpy.context, 'Outside_002', 'CUBOID', (50,50,50), np.diag([5,14,5]))
select([a,b]); p.plot_mode = 'none'
check('Pre-Hanning snapshot', ui.snapshot(bpy.context, 'quick')['settings']['pre_hanning'] == 3)
p.symmetric = True
check('Range deselects Auto', not p.x_auto)
p.x_auto = True
check('Auto deselects Range', not p.symmetric)
for order, expected in [('-0',(True,0,True)), ('0',(True,0,False)), ('',(False,0,False))]:
    p.baseline_order = order
    settings = ui.snapshot(bpy.context,'quick')['settings']
    check('signed baseline UI '+repr(order), (settings['baseline_enabled'], settings['baseline_degree'], settings['subtract']) == expected)
p.baseline_order = '-1'
for choice, expected in [('NONE',(False,0,False)), ('-0',(True,0,True)), ('0',(True,0,False)), ('-10',(True,10,True)), ('10',(True,10,False))]:
    p.baseline_selection = choice
    settings = ui.snapshot(bpy.context,'quick')['settings']
    check('baseline dropdown '+choice, (settings['baseline_enabled'],settings['baseline_degree'],settings['subtract']) == expected)
for invalid in ('1.5','11','-11'):
    try: p.baseline_selection = invalid
    except TypeError: check('baseline dropdown rejects '+invalid, True)
    else: raise AssertionError('Invalid baseline dropdown choice accepted')
p.baseline_selection = '-1'
p['baseline_order'] = '-0'  # Simulate a saved text value predating the dropdown.
ui.after_load(None)
check('saved signed-text baseline migrates to dropdown', p.baseline_selection == '-0' and p.baseline_order == '-0')
p.baseline_selection = '-1'
cursor = tuple(scene.cursor.location)
selection = sorted(o.name for o in bpy.context.selected_objects)
start = time.monotonic(); ui.start(bpy.context, 'quick')
check('launch returns without waiting for analysis', time.monotonic()-start < 3)
job_dir = Path(p.directory)
# Modify current scene choices while the immutable snapshot is executing.
select([b]); b.name = 'Renamed_after_submit'; p.weighting = 'average'; p.comment = 'New settings'
wait_job()
check('batch per-region outcomes', [r.status for r in p.results] == ['failed', 'complete'])
check('result labels retain submitted names', [r.name for r in p.results] == ['Outside_002','Target_001'])
good = json.loads(p.results[1].details)
check('request retains submitted settings', good['request']['weighting'] == 'point' and good['request']['plot']['comment'] == '')
check('selection untouched by job completion', [o.name for o in bpy.context.selected_objects] == ['Renamed_after_submit'])
check('cursor untouched without explicit action', tuple(scene.cursor.location) == cursor)
results_dir = Path(good['results_directory'])
check('Quick does not write spectra', not list(results_dir.glob('*_logspec.txt')) and len(list(results_dir.glob('*_mbspect.txt'))) == 1)
check('no Qt or matplotlib imported in Blender', not any(m.startswith(('PySide6','matplotlib')) for m in sys.modules))
p.result_index = 1
try:
    bpy.ops.frelled.spectrum_position()
except RuntimeError as exc:
    check('unfitted result rejects cursor action', 'no accepted fitted position' in str(exc))
else:
    raise AssertionError('Unfitted cursor action succeeded')

# Actual accepted fit on a known synthetic source.
select([a]); p.weighting = 'point'; p.position_fit = True; p.comment = ''; p.mask_auto = False
ui.start(bpy.context, 'full'); wait_job()
check('accepted synthetic fit', p.results[0].status == 'complete' and json.loads(p.results[0].details)['position_fit']['accepted'])
good = json.loads(p.results[0].details)
fit = good['position_fit']['attempted_position_zero_based']
check('synthetic fit near known sky position', np.linalg.norm(np.asarray(fit)-[6,6]) < .1)
select([b]); before = [o.name for o in bpy.context.selected_objects]
channel = good['measurements']['widths']['maximised']['50']['centre']/10
check('cursor action accepted', bpy.ops.frelled.spectrum_position(move_region=False) == {'FINISHED'})
check('cursor uses stored fit and W50 not current selection', np.allclose(scene.cursor.location, [fit[0]+.5,channel,fit[1]+.5]))
original_basis = np.asarray(a.matrix_world)[:3,:3].copy()
original_size = np.diff(viewer.region_axes.bounds(scene,a),axis=0)
a.name = 'Renamed_target'
check('move action accepted after renaming', bpy.ops.frelled.spectrum_position(move_region=True) == {'FINISHED'})
check('move preserves selection', [o.name for o in bpy.context.selected_objects] == before)
check('move preserves basis and size', np.allclose(original_basis,np.asarray(a.matrix_world)[:3,:3]) and np.allclose(original_size,np.diff(viewer.region_axes.bounds(scene,a),axis=0)))
check('region centre moves to fitted sky and W50', np.allclose(np.mean(viewer.region_axes.bounds(scene,a),axis=0), [fit[0]+.5,fit[1]+.5,channel]))
a.name = 'Target_001'
scene.frelled.spectral_stretch = 2
check('moved region follows stretch', abs(a.location.y-2*channel) < 1e-5)
scene.frelled.spectral_stretch = 1

# Explicit FRELLED rename moves science products and saved result paths together.
select([a]); scene.frelled_regions.prefix = 'Renamed'; scene.frelled_regions.count = 1
old_directory = Path(p.directory)
check('FRELLED rename succeeds', regions.rename(bpy.context) == 1 and a.name == 'Renamed_001')
renamed = json.loads(p.results[0].details)
check('FRELLED rename updates result and output paths', p.results[0].name == 'Renamed_001' and not old_directory.exists() and Path(p.directory).is_dir() and all(Path(path).is_file() for path in renamed['products']))
check('FRELLED rename uses clean filenames', (OUT/'Mbspect/Renamed_001/Results/Renamed_001_logspec.txt').is_file())
scene.frelled_regions.prefix = 'Target'; regions.rename(bpy.context)
check('FRELLED rename back preserves identity', a.name == 'Target_001' and json.loads(p.results[0].details)['id'] == good['id'])

# Save/reopen persistence, including result identity and marker metadata.
p.manual_masks = '[100, 120]'; p.x_half = 1777.; p.result_index = 0; p.baseline_order = '-0'
saved_results = p.results[0].details; saved_directory = p.directory
blend = OUT/'spectra.blend'; check_save(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend))
scene = bpy.context.scene; p = scene.frelled_spectrum
check('settings persist', p.manual_masks == '[100, 120]' and p.x_half == 1777. and p.position_fit)
check('negative zero persists', p.baseline_order == '-0')
check('baseline dropdown persists', p.baseline_selection == '-0')
check('results persist', p.directory == saved_directory and p.results[0].details == saved_results)
check('Pre-Hanning persists', p.pre_hanning == 3)
a = scene.objects['Target_001']; select([a])
p.position_fit = False; p.manual_masks = ''; p.baseline_order = '-1'

# Immediate cancellation, including cancellation before the worker has imported science.
ui.start(bpy.context, 'full'); process = ui.active['process']; directory = Path(p.directory)
ui.cancel()
check('cancel stops worker', process.poll() is not None and ui.active is None)
check('cancelled durable status', spectrum_job.read_status(directory)['status'] == 'cancelled')
check('cancel cleans staging', not list(directory.glob('.pending-*')))
ui.start(bpy.context, 'quick'); process = ui.active['process']; process.kill(); process.wait(); ui.poll_job()
check('unexpected worker exit reported', 'failed' in p.status.lower() and ui.active is None)
ui.start(bpy.context, 'quick'); process = ui.active['process']; process.kill(); process.wait()
# Simulate an output folder becoming unavailable without touching any user data.
lost_directory = ui.active['directory']; ui.active['directory'] = lost_directory/'unavailable'
ui.poll_job()
check('unavailable status clears job slot', ui.active is None and 'failed' in p.status.lower())
check('unavailable status worker stopped', process.poll() is not None)

# Cancel a batch after at least one completed region. No testing hooks in worker.
many = [a]
for i in range(14):
    many.append(regions.create(bpy.context, f'Batch_{i+1:03d}', 'CUBOID', (6.5,50,6.5), np.diag([7,14,7])))
select(many); p.mask_auto = False; p.exclude_profile = True
ui.start(bpy.context, 'full'); directory = Path(p.directory)
deadline = time.monotonic()+45
while True:
    assert time.monotonic() < deadline
    state = spectrum_job.read_status(directory)
    if state and state.get('completed',0) >= 1:
        break
    time.sleep(.01)
ui.cancel(); state = spectrum_job.read_status(directory)
done = [r for r in state['regions'] if r['status'] == 'complete']
check('cancel keeps committed regions', len(done) >= 1 and all(Path(r['directory']).is_dir() for r in done))
check('cancel records unprocessed regions', len(state['regions']) == len(many) and any(r['status'] == 'cancelled' for r in state['regions']))
check('no partial Full products', all((Path(r['results_directory'])/(r['name']+'_logspec.txt')).is_file() for r in done) and not list(directory.glob('.pending-*')))

# Loading another file and unregistering both stop owned processes.
ui.start(bpy.context, 'quick'); process = ui.active['process']
bpy.ops.wm.open_mainfile(filepath=str(blend)); scene = bpy.context.scene; p = scene.frelled_spectrum
check('file load cancels owned process', process.poll() is not None and ui.active is None)
select([scene.objects['Target_001']]); p.position_fit = False; ui.start(bpy.context, 'quick'); process = ui.active['process']
viewer.unregister()
check('unregister stops process', process.poll() is not None and ui.active is None)
check('unregister removes timer and handlers', not bpy.app.timers.is_registered(ui.poll_job) and ui.before_load not in bpy.app.handlers.load_pre)
viewer.register()
check('reregister restores properties', hasattr(bpy.context.scene, 'frelled_spectrum'))
viewer.unregister()
spectrum_job.write_json(OUT/'checks.json', checks)
print(json.dumps(dict(passed=len(checks), directory=str(OUT))))
