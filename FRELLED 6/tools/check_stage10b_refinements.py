"""Integration checks for hidden-region navigation, safe saving and console export."""
from pathlib import Path
from contextlib import redirect_stdout
import io, json, sys
import bpy
import numpy as np
from astropy.io import fits
from astropy import units as u
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10b/refinements-2026-10-13'
OUT.mkdir(parents=True,exist_ok=True)
# Rebuild the earlier tiny fixture in a new output folder, preserving old evidence.
original = ROOT/'tools/check_stage10b_navigation.py'
source = original.read_text().replace("OUT = ROOT/'work/stage10b/navigation-2026-10-13'",
                                     "OUT = ROOT/'work/stage10b/refinements-2026-10-13/fixture'")
exec(compile(source,str(original),'exec'),{'__file__':str(original),'__name__':'__main__'})
import viewer
from viewer import (navigation as nav, regions, modes, jobs, cache, progress,
                    saving, axes, maps_science, map_legend, runtime, view_clipping)
viewer.register(); s = bpy.context.scene
report = {}
def check(name, value):
    assert value, name
    report[name] = True
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
def view(p):
    with bpy.context.temp_override(area=area,region=region): return bpy.ops.frelled.navigate(action=p)
def select(): return bpy.ops.frelled.region(action='SELECT')
owner = bpy.data.objects['Navigation_001']
for ob in s.objects: ob.select_set(False)
s.frelled.show_fits=True; view('XY'); s.frame_set(1); regions.update_visibility(s)
s.frelled_regions.prefix='Navigation'; s.frelled_regions.count=1
check('region_initially_hidden', owner.hide_get() and not owner.select_get())
check('named_selection_reveals_region', select()=={'FINISHED'} and owner.select_get() and not owner.hide_get())
for _ in range(4): runtime.tick()
check('reveal_survives_ordinary_updates', owner.select_get() and not owner.hide_get())
check('hidden_region_navigation_centres_xz', view('XZ')=={'FINISHED'} and s.frame_current==5)
check('reveal_expires_on_projection_change', 'frelled_region_reveal' not in owner and not owner.hide_get())
s.frame_set(1)
check('normal_visibility_restored_on_frame_change', owner.hide_get() and not owner.select_get())
select(); select()
check('deselect_restores_hidden_state', owner.hide_get() and not owner.select_get() and 'frelled_region_reveal' not in owner)
s.frelled_regions.count=0
select()
check('named_bulk_selection_includes_hidden_regions', len(regions.selected(bpy.context))==2)
s.frame_set(2)
check('bulk_reveals_expire_on_frame_change', all('frelled_region_reveal' not in ob for ob in regions.regions(s)))

stream=io.StringIO()
with redirect_stdout(stream):
    for message in ('Exporting slices: 16/60','Exporting slices: 32/60','Exporting slices: 60/60'):
        progress.status(s,message)
visible=[line.split('\r')[-1].strip() for line in stream.getvalue().split('\n') if line.strip()]
check('export_progress_one_completed_line', visible==['FRELLED: Exporting slices: 60/60'])
job={'scene':s,'request':dict(source=str(OUT/'fixture/display-sn.fits'),
      source_identity=cache.identity(OUT/'fixture/display-sn.fits'),settings={}),
     'exports':['XY'],'imports':['XY']}
original_resolve,original_advance=cache.resolve,jobs.advance
cache.resolve=lambda *a,**k: {'settings':{},'projections':{'XY':['cached']*60}}
jobs.advance=lambda job: None
try:
    jobs.begin_export(job)
    check('cached_export_reports_final_count',s.frelled.status=='Exporting slices: 60/60 (cached images reused)')
    job['exports']=[]; jobs.begin_export(job)
    check('no_export_reports_zero_count',s.frelled.status=='Exporting slices: 0/0 (no export requested)')
finally: cache.resolve,jobs.advance=original_resolve,original_advance

# Units follow the input header for intensity and the coordinate scheme for moments.
m33=ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'
with fits.open(m33,mode='readonly',memmap=True) as hdus: bunit=hdus[0].header.get('BUNIT','').strip()
units={}
for product in ('PEAK','FLUX','MOMENT1','MOMENT2'):
    result=maps_science.extract(str(m33),[[145,130,38],[148,133,42]],product)
    units[product]=result['units']
check('peak_uses_literal_bunit',units['PEAK']==bunit)
check('integrated_flux_contains_intensity_and_spectral_units',bunit in units['FLUX'] and 'km' in units['FLUX'])
check('moments_use_spectral_units',units['MOMENT1']==units['MOMENT2'] and 'km' in units['MOMENT1'])
check('legend_title_uses_map_units',map_legend.maps_title('PEAK',units['PEAK']).endswith('('+bunit+')'))
report['m33_units']={'BUNIT':bunit,**units}
check('physical_bunit_product',u.Unit(maps_science.unit_text('Jy/beam',u.km/u.s,True))==u.Jy*u.km/(u.beam*u.s))

axis_scene=bpy.data.scenes.new('Stage10b axes-only'); axis_scene['frelled_viewer']=True
axis_scene.frelled.filepath=str(OUT/'fixture/display-sn.fits')
axis_scene.frelled_analysis.filepath=axis_scene.frelled.filepath
axis_scene.frelled_analysis.convention='PIXELS'
for kind in ('export','import'):
    for p in ('xy','xz','zy'): setattr(axis_scene.frelled,kind+'_'+p,False)
bpy.context.window.scene=axis_scene
stream=io.StringIO()
with redirect_stdout(stream): jobs.start_job(axis_scene,'export')
check('axes_only_no_export_console', 'Exporting slices: 0/0 (axes only)' in stream.getvalue())
check('axes_only_save_source',saving.loaded_source(axis_scene)==axis_scene.frelled.filepath)
check('axes_only_save_named_from_fits',Path(saving.suggested_path(axis_scene)).name=='FRELLED_v6.0.0_display-sn.blend')
check('axes_only_save_operator_available',saving.FRELLED_OT_save.poll(bpy.context))
control=bpy.data.images.new('Save control fixture',width=6,height=1,float_buffer=True)
control.use_fake_user=True
control['frelled_controls']=True; control.file_format='OPEN_EXR'
control.pixels[0]=.25; control.pack(); control.pixels[0]=.731234
check('internal_dirty_image_needs_no_prompt',not saving.prepare_images() and not control.is_dirty and bool(control.packed_file))
external=bpy.data.images.new('User image fixture',width=2,height=2)
external.pixels[0]=.6
check('unrelated_dirty_image_keeps_prompt',saving.prepare_images() and external.is_dirty and not external.packed_file)
bpy.data.images.remove(external)
data=[float(v) for v in control.pixels]
path=OUT/'axes-save.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),check_existing=False,show_save_modified_images_dialog=False)
check('axes_save_records_source_identity',axis_scene['frelled_saved_dataset']==saving.source_identity(axis_scene))
bpy.ops.wm.open_mainfile(filepath=str(path))
check('packed_control_survives_reopen',np.allclose(bpy.data.images['Save control fixture'].pixels[:],data,atol=1e-6))
check('reopened_axes_save_source',saving.loaded_source(bpy.context.scene).endswith('display-sn.fits'))
prop=bpy.context.scene.frelled_navigation.bl_rna.properties['pixels']
check('pixel_step_one_and_float_precision',prop.step==100 and prop.precision==3 and prop.type=='FLOAT')
bpy.context.scene.frelled_navigation.pixels=(3.5,2.125,10.25)
check('fractional_pixel_values_retained',np.allclose(bpy.context.scene.frelled_navigation.pixels,(3.5,2.125,10.25)))
viewer.unregister()
check('clipping_registration_cleanup',not view_clipping._keymaps)
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('STAGE10B_REFINEMENTS:',len(report)-1,'checks passed; M33 units:',report['m33_units'])
