"""Bounded load/calibration/lifecycle checks for recreational navigation."""
import json
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import addon_utils
import viewer
from viewer import recreation as fun, jobs, modes, work_paths, shared_images

OUT = work_paths.directory('Recreation checks')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(OUT / 'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT / 'management.json')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def finish():
    deadline = time.monotonic() + 90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Load timed out'
        jobs.poll_job()
        modes.poll()
        time.sleep(.005)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
check('Session enables bundled VR add-on', addon_utils.check(fun.VR_ADDON)[1] and not fun._vr_error)
vr = __import__(fun.VR_ADDON).gui.VIEW3D_PT_vr_session
check('FRELLED hides VR panel', not vr.poll(bpy.context))
viewer.blender_controls.set_tools(True)
check('Standard tools still hide VR panel', not vr.poll(bpy.context))
scene['frelled_viewer'] = False
check('Ordinary scene retains standard VR panel', vr.poll(bpy.context))
scene['frelled_viewer'] = True
viewer.blender_controls.set_tools(False)
check('Empty viewer has unit flight speed at mid throttle', fun.flight_speed(scene) == 1)

jobs.default_workers = lambda: 2
shape = (4, 6, 20)
source = OUT / 'calibration.fits'
fits.writeto(source, np.linspace(0, 10, np.prod(shape), dtype='f4').reshape(shape), overwrite=True)
scene.frelled.filepath = str(source)
scene.frelled.data_min, scene.frelled.data_max = 0, 10
scene.frelled_encoding.encoding = 'LINEAR'
scene.frelled_recreation.throttle = 15
jobs.start_job(scene, 'export')
finish()
check('Successful load resets to mid throttle', scene.frelled_recreation.throttle == 50 and scene.get('frelled_dataset'))
check('Longest spatial dimension takes five seconds', fun.flight_speed(scene) * 5 == 20)
scene.frelled.spectral_stretch = 10
check('Spectral stretch participates in speed calibration', fun.flight_speed(scene) * 5 == 40)
scene.frelled_recreation.throttle = 25
check('Half of mid throttle halves speed', fun.flight_speed(scene) == 4)
scene.frelled_recreation.throttle = 0
check('Zero throttle stops translation', fun.flight_speed(scene) == 0)
scene.frelled_recreation.throttle = 100
check('Full throttle doubles mid speed', fun.flight_speed(scene) == 16)
scene.frelled_recreation.throttle = 35
jobs.start_job(scene, 'export')
jobs.cancel_job()
check('Cancelled load preserves throttle', scene.frelled_recreation.throttle == 35)
invalid = OUT / 'invalid.fits'
invalid.write_text('Invalid FITS fixture')
scene.frelled.filepath = str(invalid)
try:
    jobs.start_job(scene, 'export')
    finish()
except Exception:
    pass
check('Failed load preserves throttle', scene.frelled_recreation.throttle == 35)
other = bpy.data.scenes.new('Independent throttle')
check('Throttle is independent between scenes', other.frelled_recreation.throttle == 50)
viewer.unregister()
check('Unregister removes flight handlers and properties', fun.before_load not in bpy.app.handlers.load_pre and not hasattr(bpy.types.Scene, 'frelled_recreation'))
check('Unregister restores original VR lifecycle', not addon_utils.check(fun.VR_ADDON)[1])
viewer.register()
check('Re-register enables VR without error', addon_utils.check(fun.VR_ADDON)[1] and not fun._vr_error)
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps(dict(passed=True, checks=checks), indent=2) + '\n')
print('RECREATION_CHECKS', len(checks), flush=True)
