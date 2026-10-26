"""Axes-only stretch controls with a tiny synthetic FITS, no textures or render."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from types import SimpleNamespace
import json, sys
import numpy as np
import bpy
from astropy.io import fits

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/axes-only-stretch');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import analysis,axes,regions,ui,modes
viewer.register();check_setup_project();scene=bpy.context.scene;scene['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
class Layout:
    def __init__(self,record=None):self.record=[] if record is None else record;self.enabled=True
    def row(self,**kw):return Layout(self.record)
    def label(self,**kw):pass
    def separator(self):pass
    def prop(self,props,name,**kw):
        if name=='spectral_stretch':self.record.append(('slider',self.enabled))
    def operator(self,name,**kw):
        if name=='frelled.stretch_cube':self.record.append(('button',self.enabled))
        return SimpleNamespace()
def control_state():
    layout=Layout()
    ui.FRELLED_PT_display_advanced.draw(SimpleNamespace(layout=layout),SimpleNamespace(scene=scene))
    return layout.record[-2:]

check('no_display_data',not scene.get('frelled_dataset'))
check('initially_disabled',not bpy.ops.frelled.stretch_cube.poll() and control_state()==[('slider',False),('button',False)])
path=OUT/'tiny.fits'
fits.writeto(path,np.arange(4*6*10,dtype=np.float32).reshape(4,6,10),overwrite=True)
scene.frelled_analysis.filepath=str(path)
scene.frelled_analysis.convention='PIXELS'
check('file_selection_alone_disabled',not bpy.ops.frelled.stretch_cube.poll() and not any(enabled for _,enabled in control_state()))
check('axes_only_load',analysis.redraw(scene) and axes.collection(scene) is not None)
check('axes_only_controls_enabled',bpy.ops.frelled.stretch_cube.poll() and control_state()==[('slider',True),('button',True)])
owner=regions.create(bpy.context,'Stretch_001','CUBOID',(5,2,3),np.diag((6,4,4)))
depth_before=owner.dimensions.y
check('stretch_to_cube_operator',bpy.ops.frelled.stretch_cube()=={'FINISHED'})
check('axes_shape_used',abs(scene.frelled.spectral_stretch-2.5)<1e-6)
check('region_stretched',abs(owner.dimensions.y-depth_before*2.5)<1e-5)
check('axes_stretched',any(abs(ob.location.y)>0 for ob in axes.collection(scene).objects if 'axes_label' in ob))
scene.frelled.spectral_stretch=1.25
bpy.context.view_layer.update()
check('slider_live_with_axes_only',abs(owner.dimensions.y-depth_before*1.25)<1e-5)
check('still_no_display_data',not scene.get('frelled_dataset'))
# If display data is present, retain the existing display-shape priority.
original_manifest=modes.manifest
try:
    scene['frelled_dataset']='synthetic-display-token'
    modes.manifest=lambda unused:{'shape':[8,6,10]}
    check('display_shape_priority',ui.stretch_shape(scene)==[8,6,10])
finally:
    modes.manifest=original_manifest
    del scene['frelled_dataset']
check('axes_fallback_restored',ui.stretch_shape(scene)==[4,6,10])
axes.dispose(axes.collection(scene))
check('disabled_after_axes_removal',not bpy.ops.frelled.stretch_cube.poll() and not any(enabled for _,enabled in control_state()))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('AXES_ONLY_STRETCH_CHECKS',len(report))
