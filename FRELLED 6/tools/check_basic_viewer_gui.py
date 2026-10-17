"""Actual GUI snapshot; optionally exercise the asynchronous M33 import."""
from pathlib import Path
import json
import sys
import time
import bpy

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import viewer
viewer.register()
OUT=ROOT/'work/viewer-checks'
OUT.mkdir(parents=True,exist_ok=True)
started=time.monotonic()
load='--load' in sys.argv
phase=0

def check():
    global phase
    if time.monotonic()-started > 150:
        print('GUI_TIMEOUT',flush=True)
        bpy.ops.wm.quit_blender()
        return None
    if phase == 0:
        bpy.ops.screen.screenshot(filepath=str(OUT/'viewer-empty.png'))
        if not load:
            bpy.ops.wm.quit_blender()
            return None
        p=bpy.context.scene.frelled
        p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
        p.data_min=.001; p.data_max=1; p.log_scale=True
        bpy.ops.frelled.job(operation='export')
        phase=1
    elif phase==1 and viewer.jobs.active is None:
        print('GUI_STATUS',bpy.context.scene.frelled.status,flush=True)
        phase=2
        return 4
    elif phase==2:
        bpy.ops.screen.screenshot(filepath=str(OUT/'viewer-m33.png'))
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-viewer.blend'))
        bpy.ops.wm.quit_blender()
        return None
    return .5

bpy.app.timers.register(check,first_interval=4)
