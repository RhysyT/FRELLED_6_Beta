"""Edited WholeCube alignment, event refresh and single-owner rule, axes only."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import json, sys
import bpy
import numpy as np
from astropy.io import fits

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/wholecube-alignment');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import axes, analysis, regions, runtime
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True
report={}
def check(name,condition):
    assert condition,name
    report[name]=True
def settle():
    bpy.context.view_layer.update()
    runtime.tick()
source=OUT/'tiny.fits'
fits.writeto(source,np.zeros((4,6,10),dtype=np.float32),overwrite=True)
scene.frelled_analysis.filepath=str(source);scene.frelled_analysis.convention='PIXELS'
check('axes_only',analysis.redraw(scene) and not scene.get('frelled_dataset'))
box=next(ob for ob in axes.collection(scene).objects if ob.get('axes_part')=='box')
original_match=axes.wholecube_matches_box
calls=[0]
def counted_match(*args):
    calls[0]+=1
    return original_match(*args)
axes.wholecube_matches_box=counted_match
owner=regions.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(5,2,3),np.diag((10,4,6)))
settle();check('aligned_selected_hidden',box.hide_get())
initial_calls=calls[0]
for _ in range(20):runtime.tick()
check('orbit_poll_reuses_alignment',calls[0]==initial_calls)
owner.location.x+=1;settle();check('moved_reveals',not box.hide_get())
check('geometry_event_rechecks_alignment',calls[0]>initial_calls)
owner.location.x-=1;settle();check('move_back_hides',box.hide_get())
owner.rotation_euler.y=.2;settle();check('rotated_reveals',not box.hide_get())
owner.rotation_euler.y=0;settle();check('rotation_back_hides',box.hide_get())
owner.scale.x=1.1;settle();check('rescaled_reveals',not box.hide_get())
owner.scale.x=1;settle();check('rescale_back_hides',box.hide_get())
co=owner.data.vertices[0].co.copy()
owner.data.vertices[0].co.x+=.2;owner.data.update();settle()
check('vertex_edit_reveals',not box.hide_get())
owner.data.vertices[0].co=co;owner.data.update();settle()
check('vertex_restore_hides',box.hide_get())
mod=owner.modifiers.new('Test deform','BEVEL');settle()
check('enabled_modifier_reveals',not box.hide_get())
owner.modifiers.remove(mod);settle()
check('modifier_removed_hides',box.hide_get())
box.location.x+=1;settle()
check('moved_axes_box_reveals',not box.hide_get())
box.location.x-=1;settle()
check('axes_box_restore_hides',box.hide_get())
second=regions.create(bpy.context,'WholeCube_002','WHOLE_CUBE',(5,2,3),np.diag((10,4,6)))
owner.select_set(True);settle()
check('two_wholecubes_reveal',not box.hide_get())
regions.remove(second);owner.select_set(True);settle()
check('single_wholecube_restores_hide',box.hide_get())
owner.select_set(False);settle()
check('deselected_reveals',not box.hide_get())
owner.select_set(True);settle()
check('selected_matches_again',box.hide_get())
scene.frelled.spectral_stretch=2.5;settle()
check('shared_stretch_stays_aligned',box.hide_get() and original_match(owner,box))
scene.frelled.spectral_stretch=1;settle()
check('stretch_restored_stays_aligned',box.hide_get() and original_match(owner,box))
check('render_untouched',not box.hide_render)
check('no_volumetric_import',not scene.get('frelled_dataset'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('WHOLECUBE_ALIGNMENT_CHECKS',len(report))
