"""Selected WholeCube visibility with axes only; no display data or render."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import json, sys
import bpy
import numpy as np
from astropy.io import fits

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/wholecube-selection');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import axes, analysis, regions, runtime
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True
report={}
def check(name,condition):
    assert condition,name
    report[name]=True
source=OUT/'tiny.fits'
fits.writeto(source,np.zeros((4,6,10),dtype=np.float32),overwrite=True)
scene.frelled_analysis.filepath=str(source)
scene.frelled_analysis.convention='PIXELS'
check('axes_only',analysis.redraw(scene) and not scene.get('frelled_dataset'))
coll=axes.collection(scene)
box=next(ob for ob in coll.objects if ob.get('axes_part')=='box')
ticks=next(ob for ob in coll.objects if ob.get('axes_part')=='ticks')
check('initial_box_visible',not box.hide_get() and not box.hide_render)
whole=regions.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(5,2,3),np.diag((10,4,6)))
check('wholecube_in_front_wire',whole.show_in_front and whole.display_type=='WIRE')
runtime.tick()
check('selected_hides_box_only',box.hide_get() and not box.hide_render and not ticks.hide_get())
check('labels_remain',any(not ob.hide_get() for ob in coll.objects if 'axes_label' in ob))
whole.select_set(False);runtime.tick()
check('deselection_restores_box',not box.hide_get())
ordinary=regions.create(bpy.context,'Ordinary_001','CUBOID',(3,2,3),np.diag((2,2,2)))
runtime.tick()
check('ordinary_selection_unchanged',ordinary.select_get() and not box.hide_get())
whole.select_set(True);runtime.tick()
check('mixed_selection_hides_box',box.hide_get())
scene.frelled_analysis.label_size=1.3
check('axis_redraw_keeps_box_hidden',box.hide_get())
whole.select_set(False);runtime.tick()
check('ordinary_only_restores_box',not box.hide_get())
scene.frelled_analysis.hide=True
check('coordinates_hide_still_hides',box.hide_get() and box.hide_render)
scene.frelled_analysis.hide=False
check('coordinates_show_restores',not box.hide_get() and not box.hide_render)
whole.select_set(True);runtime.tick()
check('selection_never_changes_render',box.hide_get() and not box.hide_render)
check('no_volumetric_import',not scene.get('frelled_dataset'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('WHOLECUBE_SELECTION_CHECKS',len(report))
