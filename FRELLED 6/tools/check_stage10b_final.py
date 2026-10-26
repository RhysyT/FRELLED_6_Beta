"""Bounded checks for the remaining Stage 10b axes, panel and slider changes."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import sys, json, shutil, math
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('stage10b/final-2026-10-13')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import axes, analysis, geometry, navigation, modes
viewer.register();check_setup_project()
bpy.ops.wm.open_mainfile(filepath=str(check_work('fixtures/single/viewer.blend')),use_scripts=False)
s=next(s for s in bpy.data.scenes if s.get('frelled_dataset'))
bpy.context.window.scene=s
report={}
def check(name,condition):
    assert condition,name
    report[name]=True
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
rv=area.spaces.active.region_3d
check('initial_axes_draw',analysis.redraw(s))
original=Path(axes.model(s)['identity'][0])
other=OUT/'different-analysis.fits'
shutil.copyfile(original,other)
old_layout=['XY',True,'XY',True]
s['frelled_axes_layout']=json.dumps(old_layout)
rv.view_rotation=(-Vector((0,0,-1))).to_track_quat('-Z','Y')
rv.view_perspective='ORTHO'
check('test_view_is_xz',geometry.choose_projection(rv.view_rotation@Vector((0,0,-1)))=='XZ')
s.frelled_analysis.filepath=str(other)
check('new_source_redraw',analysis.redraw(s))
check('new_source_retains_xy',json.loads(s['frelled_axes_layout'])==old_layout)
check('subsequent_redraw',analysis.redraw(s))
check('subsequent_uses_view',json.loads(s['frelled_axes_layout'])[0]=='XZ')
# A newly selected file with an existing XZ layout keeps the ordinary redraw path.
rv.view_rotation=(-Vector((1,0,0))).to_track_quat('-Z','Y')
s.frelled_analysis.filepath=str(original)
check('non_xy_new_source_redraw',analysis.redraw(s))
check('non_xy_uses_view',json.loads(s['frelled_axes_layout'])[0]=='ZY')
# Settings-only redraw is not the new-file exception.
s['frelled_axes_layout']=json.dumps(old_layout)
s.frelled_analysis.sky='GALACTIC'
check('settings_redraw',analysis.redraw(s))
check('settings_uses_view',json.loads(s['frelled_axes_layout'])[0]=='ZY')
# A failed new-file attempt preserves the old geometry and can be retried.
s['frelled_axes_layout']=json.dumps(old_layout)
s.frelled_analysis.filepath=str(OUT/'not-found.fits')
token=s['frelled_axes_token']
check('failed_redraw_keeps_model',not analysis.redraw(s) and token==s['frelled_axes_token'])
s.frelled_analysis.filepath=str(other)
check('retry_retains_xy',analysis.redraw(s) and json.loads(s['frelled_axes_layout'])==old_layout)
s.frelled_analysis.filepath=str(original)
s['frelled_axes_layout']=json.dumps(old_layout)
analysis.after_import(s)
check('import_redraw_uses_view',json.loads(s['frelled_axes_layout'])[0]=='ZY')
range_scene=bpy.data.scenes.new('ranges')
range_scene['frelled_dataset']='range-test'
range_scene['frelled_manifest']=json.dumps({'settings':{'low':0.,'high':100.,'scale':'linear'}})
p=range_scene.frelled
settings=json.loads(range_scene['frelled_manifest'])['settings']
a,b=float(settings['low']),float(settings['high'])
check('fixture_export_0_100',a==0 and b==100)
def range_check(name,low,high,expected):
    for prefix in ('live','colour'):
        p[prefix+'_low']=low;p[prefix+'_high']=high
    geometry.set_appearance(range_scene)
    for prefix in ('live','colour'):
        for suffix,want in zip(('low','high'),expected):
            info=p.id_properties_ui(prefix+'_'+suffix).as_dict()
            check(name+'_'+prefix+'_'+suffix,info['min']==a and info['max']==b and
                  (info['soft_min'],info['soft_max'])==want and
                  math.isclose(info['step'],max(1e-6,min(99.,want[1]-want[0])),rel_tol=1e-6))
range_check('fine',0.,1.,[(0.,1.),(0.,100.)])
range_check('raised_min',.5,1.,[(0.,1.),(0.,100.)])
range_check('inverted',2.,1.,[(2.,100.),(0.,100.)])
range_check('negative_entry_clamped',-5.,105.,[(0.,100.),(0.,100.)])
geometry.reset_live_range(range_scene)
range_check('equal_boundary',0.,0.,[(0.,0.),(0.,100.)])
check('zero_range_step_finite',p.id_properties_ui('live_low').as_dict()['step']>0)
check('opacity_step_001',p.bl_rna.properties['opacity'].step==1)
check('clip_alpha_step_001',p.bl_rna.properties['clip_alpha'].step==1)
check('coordinates_tools',analysis.FRELLED_PT_analysis_coordinates.bl_region_type=='TOOLS')
check('navigation_tools',navigation.FRELLED_PT_navigation.bl_region_type=='TOOLS')
check('other_analysis_left',analysis.FRELLED_PT_analysis_files.bl_region_type=='UI')
# Other scenes retain ordinary Blender panels and native shortcuts.
other_scene=bpy.data.scenes.new('ordinary')
bpy.context.window.scene=other_scene
check('toggle_scoped',not viewer.ui.FRELLED_OT_toggle_navigation.poll(bpy.context))
bpy.context.window.scene=s
check('native_toolbar_filtered',not bpy.types.VIEW3D_PT_tools_active.poll(bpy.context))
viewer.unregister()
check('native_toolbar_restored',not hasattr(bpy.types.VIEW3D_PT_tools_active,'poll'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('FINAL_CHECKS',len(report),'passed')
