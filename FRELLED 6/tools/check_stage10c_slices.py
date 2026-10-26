"""Auto readout follows existing 2D cursor locking, including sparse channels."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import sys, json
import bpy
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('stage10c/first-2026-10-13')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import navigation as nav, modes, runtime
viewer.register();check_setup_project()
bpy.ops.wm.open_mainfile(filepath=str(check_work('fixtures/single/viewer.blend')),use_scripts=False)
s = next(s for s in bpy.data.scenes if s.get('frelled_dataset'))
bpy.context.window.scene = s
s.frelled_analysis.filepath = str(check_input('M33.fits'))
s.frelled_analysis.convention = 'DEFAULT'
s.frelled.spectral_stretch = 2.5
s['frelled_mode'] = '2D'
p = s.frelled_navigation
p.auto = True
report = {}
def check(name, value):
    assert value, name
    report[name] = True
def close(name, actual, expected): check(name, np.allclose(actual,expected,atol=.02,rtol=0))
def readout(name):
    close(name+'_pixels', p.pixels, nav.cursor_pixels(s))
    close(name+'_world', [p.longitude,p.latitude,p.spectral], nav.source(s).evaluate([nav.cursor_pixels(s)])[0])
for proj, axis, frame in [('XY',1,3),('XZ',2,3),('ZY',0,3)]:
    s['frelled_projection'] = proj
    s.frame_set(frame)
    nav.place(s, [3,2,10], follow_slice=False)
    s.cursor.location[axis] = -123
    nav.lock_cursor_to_slice(s)
    nav.sync_cursor(s)
    check('locked_'+proj, s.cursor.location[axis] != -123)
    readout('locked_'+proj)
    s.frame_set(frame+1)
    nav.sync_cursor(s)
    readout('frame_'+proj)
    p.pixels = [4,3,12]
    readout('edit_'+proj)
    check('edited_slice_available_'+proj, not s.get('frelled_slice_error'))
    s.frelled.spectral_stretch = 1.5
    nav.sync_cursor(s)
    readout('stretch_'+proj)
    s.frelled.spectral_stretch = 2.5
s['frelled_projection'] = 'XY'
manifest = modes.manifest(s)
check('sparse_fixture', len(manifest['indices']['XY']) < manifest['shape'][0])
s.frame_set(4)
nav.sync_cursor(s)
close('sparse_original_index', p.pixels[2], manifest['indices']['XY'][3])
target = 45.1
nearest = min(manifest['indices']['XY'],key=lambda value:abs(value-target))
p.pixels = [3,2,target]
readout('sparse_edit')
check('sparse_nearest_slice', s.frame_current == manifest['indices']['XY'].index(nearest)+1)
close('sparse_readout_snapped', p.pixels[2],nearest)
s.frelled.spectral_stretch = 0
nav.sync_cursor(s)
check('zero_stretch_reports_unavailable', 'above zero' in p.status)
s.frelled.spectral_stretch = 2
nav.sync_cursor(s)
readout('stretch_recovery')
s.frelled_analysis.filepath = str(OUT/'missing.fits')
nav.sync_cursor(s)
check('missing_source_reports_error', 'unavailable' in p.status)
s.frelled_analysis.filepath = str(check_input('M33.fits'))
nav.sync_cursor(s)
readout('source_recovery')
viewer.unregister()
(OUT/'slice-checks.json').write_text(json.dumps(report,indent=2))
print(f'Stage10c slice checks: {len(report)} assertions passed')
