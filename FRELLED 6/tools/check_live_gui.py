"""M33 live controls and a second import from cache in the actual viewer."""
from pathlib import Path
import json
import sys
import time
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/live-controls'
sys.path.insert(0, str(ROOT))
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'FRELLED_v6.0.0_dev.blend'), use_scripts=True)
import viewer
scene = bpy.context.scene
phase = 0
started = time.monotonic()
report = {}

def check():
    global phase
    try:
        assert time.monotonic()-started < 180, 'GUI timeout'
        if phase == 0:
            p = scene.frelled
            p.filepath = str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            p.data_min = .001; p.data_max = 1; p.log_scale = True
            viewer.jobs.start_job(scene, 'export')
            phase = 1
        elif phase == 1 and not viewer.jobs.active:
            assert scene.get('frelled_dataset'), scene.frelled.status
            phase = 2
            return 15
        elif phase == 2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'m33-neutral.png'))
            p = scene.frelled
            p.brightness = .1; p.contrast = 1.2; p.affect_transparency = False
            p['live_low'] = .002; p['live_high'] = .3
            phase = 3
            return 15
        elif phase == 3:
            group = next(g for g in bpy.data.node_groups if g.get('frelled_owner') == scene['frelled_dataset'])
            assert group.nodes['Live range'].inputs['From Min'].default_value > 0
            assert group.nodes['Affect transparency'].inputs[0].default_value == 0
            bpy.ops.screen.screenshot(filepath=str(OUT/'m33-adjusted.png'))
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-live.blend'))
            viewer.jobs.start_job(scene, 'export')
            assert viewer.jobs.active['process'] is None
            phase = 4
        elif phase == 4 and not viewer.jobs.active:
            assert '(cached images)' in scene.frelled.status
            report.update(success=True, cache_status=scene.frelled.status,
                          objects=len([o for o in scene.objects if o.get('frelled_owner')]),
                          images=len([i for i in bpy.data.images if i.get('frelled_owner')]))
            (OUT/'gui.json').write_text(json.dumps(report, indent=2))
            bpy.ops.wm.quit_blender()
            return None
        return .5
    except Exception:
        report['error'] = traceback.format_exc()
        (OUT/'gui.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None
bpy.app.timers.register(check, first_interval=3)
