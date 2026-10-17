"""Exercise both shortcut operators in the real panel, with tiny data."""
from pathlib import Path
import sys,time,json,traceback
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/loading-shortcuts'
import viewer
from viewer import jobs,modes,geometry
viewer.register();phase=0;started=time.monotonic()
def tick():
    global phase,remembered
    try:
        assert time.monotonic()-started<150
        if jobs.active or modes.active_build:return .2
        s=bpy.context.scene;p=s.frelled
        a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        r=next(r for r in a.regions if r.type=='UI')
        with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
        if phase==0:
            jobs.CACHE_ROOT=OUT/'cache';p.filepath=str(OUT/'levels.fits');p.log_scale=True;p.scheme='plasma';p.opacity=.8
            assert bpy.ops.frelled.job(operation='auto')=={'FINISHED'};phase=1;return .2
        if phase==1:
            assert p.scheme=='GREY' and not p.log_scale and abs(p.opacity-.1)<1e-6 and modes.current(s)=='3D',p.status
            phase=2;return 3
        if phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'auto-panel.png'))
            p.scheme='hot';p.opacity=.25;p['live_low']=0;p['live_high']=25;geometry.set_appearance(s)
            remembered=modes.snapshot(s)
            assert bpy.ops.frelled.job(operation='preview')=={'FINISHED'};phase=3;return .2
        if phase==3:
            assert modes.snapshot(s)==remembered and jobs.selected(p,'export')==jobs.selected(p,'import')==['XY'],p.status
            phase=4;return 3
        if phase==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'preview-panel.png'))
            (OUT/'gui.json').write_text(json.dumps(dict(success=True,mode=modes.current(s),projections=jobs.selected(p,'import'))))
            bpy.ops.wm.quit_blender();return None
    except Exception:
        (OUT/'gui.json').write_text(json.dumps(dict(error=traceback.format_exc())));print(traceback.format_exc());bpy.ops.wm.quit_blender();return None
    return .2
bpy.app.timers.register(tick,first_interval=2)
