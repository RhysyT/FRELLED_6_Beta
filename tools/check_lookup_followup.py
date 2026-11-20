"""Internal texture packing, installed/source handover and save preservation."""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys
import time
import types
import bpy
import numpy as np
raw_streams={name:type(getattr(getattr(sys,name).buffer,'raw',getattr(sys,name).buffer)).__name__
             for name in ('stdout','stderr')}
if os.environ.get('FRELLED_NATIVE_CHECK')=='1':
    assert set(raw_streams.values())=={'_WindowsConsoleIO'},raw_streams

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, geometry, saving, runtime
OUT=work_paths.directory('checks');checks=[]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False


def check(name,value):
    assert value,name
    checks.append(name);print('PASS',name,flush=True)


# A separately namespaced installed copy, without installing dependencies or
# changing enabled add-ons in the user's preferences.
for name in ('bl_ext','bl_ext.followup'):
    if name not in sys.modules:
        mod=types.ModuleType(name);mod.__path__=[];sys.modules[name]=mod
package='bl_ext.followup.frelled'
spec=importlib.util.spec_from_file_location(package,REPO/'tools/stage3h_extension/__init__.py',
                                          submodule_search_locations=[str(REPO/'FRELLED 6')])
extension=importlib.util.module_from_spec(spec);sys.modules[package]=extension;spec.loader.exec_module(extension)
extension.__addon_enabled__=True
extension.register();extension.activate()
old=sys.modules[package+'.viewer']
old.runtime.configure_action_colours()
check('Installed viewer owns initial RNA',old._registered and not viewer._registered)
viewer.register()
check('Source activation deactivates installed runtime',not old._registered and viewer._registered)
check('Handover removes installed wrapper timer and handler',
      extension.before_load not in bpy.app.handlers.load_pre and not bpy.app.timers.is_registered(extension.activate))
check('Source owns RNA after handover',bpy.types.Operator.bl_rna_get_subclass_py('FRELLED_OT_flight').__module__=='viewer.recreation')
check('No installed diagnostic pipes remain',not old.blender_controls.diagnostics._pipes)
native_menu=tuple(bpy.context.preferences.themes[0].user_interface.wcol_menu_item.inner)
runtime.configure_action_colours()
check('Action styling preserves native menu background',
      tuple(bpy.context.preferences.themes[0].user_interface.wcol_menu_item.inner)==native_menu)
runpy.run_path(str(REPO/'FRELLED 6/viewer/launch_keymap.py'))
active=bpy.context.window_manager.keyconfigs.active
runpy.run_path(str(REPO/'FRELLED 6/viewer/launch_keymap.py'))
check('Repeated launcher keymap selection retains existing configuration',active==bpy.context.window_manager.keyconfigs.active)
fixture=REPO.parent/'Beta Release Testing/LI1/p1/w/production/Project/lookup.blend'
bpy.ops.wm.open_mainfile(filepath=str(fixture),use_scripts=False)
scene=bpy.context.scene
group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_lookup_active'))
timings=[]
for opacity in (.12,.24,.36,.48,.6,.72,.84,.96):
    started=time.perf_counter();scene.frelled.opacity=opacity;geometry.set_appearance(scene)
    timings.append((time.perf_counter()-started)*1000)
    controls=[im for im in bpy.data.images if im.get('frelled_owner')==scene['frelled_dataset']
              and (im.get('frelled_controls') or im.get('frelled_transfer_lookup'))]
    check(f'Opacity {opacity} leaves internal textures packed and clean',
          len(controls)==2 and all(im.packed_file and not im.is_dirty for im in controls))
expected=np.array(group.nodes['Transfer lookup'].image.pixels[:])
foreign=bpy.data.images.new('Unrelated edited image',width=4,height=4)
foreign.pixels.foreach_set(np.ones(64,dtype=np.float32));foreign.update()
check('External modified-image warning remains available',saving.prepare_images() and foreign.is_dirty)
bpy.data.images.remove(foreign)
project=OUT/'Project';project.mkdir()
saving.save_project(str(project/'updated.blend'))
bpy.ops.wm.open_mainfile(filepath=str(project/'updated.blend'),use_scripts=False)
scene=bpy.context.scene
group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset'] and g.get('frelled_lookup_active'))
check('Packed control edits survive supported save/reopen',np.array_equal(expected,group.nodes['Transfer lookup'].image.pixels[:]))
check('No modified images remain after ordinary load',not any(im.is_dirty for im in bpy.data.images if im.type not in {'RENDER_RESULT','COMPOSITING'}))
viewer.unregister()
check('Unregister restores native menu background',tuple(bpy.context.preferences.themes[0].user_interface.wcol_menu_item.inner)==native_menu)
report=dict(passed=True,checks=checks,raw_streams=raw_streams,
            opacity_update_ms=timings,median_opacity_update_ms=float(np.median(timings)))
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
