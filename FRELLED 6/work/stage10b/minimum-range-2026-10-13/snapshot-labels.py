from pathlib import Path
import sys,bpy
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(ROOT/'work/stage10b/final-2026-10-13/config').resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
viewer.register()
def snapshot():
    if bpy.app.timers.is_registered(viewer.runtime.tick):bpy.app.timers.unregister(viewer.runtime.tick)
    s=bpy.context.scene;p=s.frelled
    p['live_low']=.22;p['live_high']=1.;p['colour_low']=0.;p['colour_high']=5.
    p.independent_colours=True
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    area.tag_redraw()
    bpy.app.timers.register(capture,first_interval=1)
def capture():
    bpy.ops.screen.screenshot(filepath=str(OUT/'labels-above.png'))
    viewer.unregister();bpy.ops.wm.quit_blender()
bpy.app.timers.register(snapshot,first_interval=2)
