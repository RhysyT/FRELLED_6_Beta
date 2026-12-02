"""Isolated enabled-extension profile and no-extra-arguments launcher observer."""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

ROOT=Path(os.environ['PROJECTION_LAUNCH_TEST']).resolve()
OBSERVER='''bl_info={'name':'Projection launcher observer','blender':(5,2,0),'category':'Development'}
import json,os,time
from pathlib import Path
import bpy
started=0
samples=[]
def tick():
    root=Path(os.environ['PROJECTION_LAUNCH_TEST'])
    elapsed=time.monotonic()-started
    samples.append(dict(seconds=elapsed,file=bpy.data.filepath,
        projection=bool(bpy.context.scene.get('projection_probe')),
        frelled=bool(bpy.context.scene.get('frelled_viewer'))))
    if elapsed<4: return .25
    enabled=[a.module for a in bpy.context.preferences.addons]
    case=os.environ['PROJECTION_LAUNCH_CASE']
    report=dict(case=case,samples=samples,enabled=enabled,
        tooltip_preference=bpy.context.preferences.view.show_tooltips,
        autosave=bpy.context.preferences.use_preferences_save,
        argv=__import__('sys').argv)
    (root/(case+'.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
    bpy.ops.screen.screenshot(filepath=str(root/(case+'.png')))
    bpy.ops.wm.quit_blender()
    return None
def register():
    global started
    started=time.monotonic()
    bpy.app.timers.register(tick,first_interval=.1,persistent=True)
def unregister():
    if bpy.app.timers.is_registered(tick): bpy.app.timers.unregister(tick)
'''


if '--setup' in sys.argv:
    expected=ROOT/('cleanconfig' if '--without-frelled' in sys.argv else 'resources/config')
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==expected
    preferences=bpy.context.preferences
    preferences.use_preferences_save=False
    preferences.view.show_splash=False
    preferences.view.show_tooltips=False
    repo=next(r for r in preferences.extensions.repos if r.module=='user_default')
    assert Path(repo.directory).resolve()==ROOT/'resources/extensions/user_default',repo.directory
    (ROOT/'resources/scripts/addons/projection_launch_observer.py').write_text(OBSERVER,encoding='utf-8')
    names=('projection_launch_observer',) if '--without-frelled' in sys.argv else ('bl_ext.user_default.frelled','projection_launch_observer')
    for name in names:
        if name not in preferences.addons:
            preferences.addons.new().module=name
    bpy.ops.wm.save_userpref()
    print('LAUNCH_PROFILE_READY',flush=True)
