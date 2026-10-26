"""Headless skip, redraw re-entry guard and optional upload failure fallback."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import sys,io,contextlib,json
import bpy,gpu
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
import viewer
from viewer import gpu_preparation as prep, runtime,jobs
viewer.register();check_setup_project(); scene=bpy.context.scene
assert list(prep.textures(scene,'none'))==[]
original_poll=jobs.poll_job
jobs.poll_job=lambda: (_ for _ in ()).throw(AssertionError('loader re-entered'))
prep.drawing=True
try: assert runtime.tick()==.05
finally: prep.drawing=False; jobs.poll_job=original_poll
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D'); region=next(r for r in area.regions if r.type=='WINDOW')
original_context,original_upload=prep.viewport,gpu.texture.from_image
image=bpy.data.images.new('Injected upload test',width=4,height=4); image['frelled_owner']='failure'
log=io.StringIO()
try:
    prep.viewport=lambda scene:(bpy.context.window,area,region)
    gpu.texture.from_image=lambda image: (_ for _ in ()).throw(RuntimeError('injected upload unavailable'))
    with contextlib.redirect_stdout(log): assert list(prep.textures(scene,'failure'))==[]
    assert 'GPU texture preparation incomplete' in log.getvalue()
finally:
    prep.viewport=original_context; gpu.texture.from_image=original_upload; bpy.data.images.remove(image)
(check_work('viewer-checks/gpu-preparation/guards.json')).write_text(json.dumps(dict(headless_skip=True,no_reentry=True,upload_failure_fallback=True),indent=2))
viewer.unregister(); print('GPU_GUARDS_PASSED',flush=True)
