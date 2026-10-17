"""Final empty-master metadata, external levels and persisted shutdown audit."""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import json
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/colour-2d'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs
from viewer.fits_data import select_cube,compute_levels
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'),use_scripts=False)
scene=bpy.context.scene
assert not scene.get('frelled_dataset')
assert scene.frelled.scheme=='GREY'
assert len(scene.frelled.bl_rna.properties['scheme'].enum_items)==27
source=ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'
data,_=select_cube(source)
expected=compute_levels(data,50,95)
scene.frelled.filepath=str(source)
scene.frelled.lower_cut=50;scene.frelled.upper_cut=95
jobs.start_job(scene,'levels')
deadline=time.monotonic()+15
while jobs.active:
    assert time.monotonic()<deadline
    jobs.poll_job();time.sleep(.01)
assert not scene.frelled.status.startswith('Error'),scene.frelled.status
assert abs(scene.frelled.data_min-expected[0])<1e-8
assert abs(scene.frelled.data_max-expected[1])<1e-8
shutdown=json.loads((OUT/'shutdown-pids.json').read_text())
api=C.WinDLL('kernel32',use_last_error=True)
api.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];api.OpenProcess.restype=W.HANDLE
api.WaitForSingleObject.argtypes=[W.HANDLE,W.DWORD];api.WaitForSingleObject.restype=W.DWORD
api.CloseHandle.argtypes=[W.HANDLE]
for pid in shutdown['workers']+[shutdown['coordinator']]:
    handle=api.OpenProcess(0x100000,False,pid)
    if handle:
        try: assert api.WaitForSingleObject(handle,0)==0
        finally: api.CloseHandle(handle)
assert not (Path(shutdown['directory'])/'scalar-working.npy').exists()
(OUT/'final.json').write_text(json.dumps(dict(empty_master_grey=True,schemes=27,
    external_m33_levels=expected,blender_quit_no_surviving_workers=True,
    blender_quit_working_array_removed=True),indent=2))
print('FINAL_CHECKS_PASSED',flush=True)
