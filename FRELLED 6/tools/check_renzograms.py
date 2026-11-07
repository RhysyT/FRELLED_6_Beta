"""Bounded analytic FITS and M33 tests, plus Blender lifecycle and render."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys, json
import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT = check_work('viewer-checks/renzograms'); OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import renzograms as r, renzogram_science as science, renzogram_geometry as rg, regions, mapping, axes, coordinates, analysis
viewer.register();check_setup_project(); s=bpy.context.scene; s['frelled_viewer']=True
report={}
def check(name, value):
    assert value, name
    report[name]=True
def fails(name, fn):
    try: fn()
    except ValueError: report[name]=True
    else: raise AssertionError(name)
def budget(counts): return mapping.check_mesh_budget(counts)
cube=np.broadcast_to(np.arange(8,dtype=float),(4,7,8)).copy()
path=OUT/'ramp.fits'; fits.writeto(path,cube,header=fits.Header({'BUNIT':'Jy/beam'}),overwrite=True)
box=[[0,0,0],[8,7,4]]
result=science.extract(path,box,'ACTUAL',2.25,budget)
check('four_channel_planes',len(result['channels'])==4)
for k,paths in result['channels']:
    check('analytic_crossing_'+str(k),all(np.allclose(xy[:,0],2.75) and not closed for xy,closed in paths))
normal=science.extract(path,box,'NORMALISED',.5,budget)
check('normalised_common_level',normal['level']==3.5 and normal['minimum']==0 and normal['maximum']==7)
low,high=science.extent([[-9,-10,-2],[20,20,9]],cube.shape)
check('clip_no_negative_wrap',list(low)==[0,0,0] and list(high)==[8,7,4])
fails('outside_rejected',lambda:science.extract(path,[[30,30,30],[40,40,40]],'ACTUAL',2,budget))
fails('empty_threshold_rejected',lambda:science.extract(path,box,'ACTUAL',100,budget))
fails('invalid_fraction_rejected',lambda:science.extract(path,box,'NORMALISED',1.1,budget))
oldcap=bpy.context.scene.frelled_safety.mesh_vertices;bpy.context.scene.frelled_safety.mesh_vertices=30
fails('cumulative_budget_rejected',lambda:science.extract(path,box,'ACTUAL',2,budget))
bpy.context.scene.frelled_safety.mesh_vertices=oldcap
hole=cube.copy();hole[:,3,:]=np.nan;hole[:,4,0]=np.inf
fits.writeto(OUT/'holes.fits',hole,overwrite=True)
holes=science.extract(OUT/'holes.fits',box,'ACTUAL',2.25,budget)
check('invalid_holes_split_contours',all(len(paths)==2 for k,paths in holes['channels']))
for name,data in [('constant',np.ones_like(cube)),('invalid',np.full_like(cube,np.nan))]:
    fits.writeto(OUT/(name+'.fits'),data,overwrite=True)
    fails(name+'_rejected',lambda:science.extract(OUT/(name+'.fits'),box,'NORMALISED',.5,budget))
# Scaled FITS values must be physical, including integer BLANK.
scaled=fits.PrimaryHDU(np.broadcast_to(np.arange(8,dtype=np.int16),(4,7,8)).copy())
scaled.header['BSCALE']=2.;scaled.header['BZERO']=10.;scaled.header['BLANK']=-999
scaled.writeto(OUT/'scaled.fits',overwrite=True)
physical=science.extract(OUT/'scaled.fits',box,'NORMALISED',.5,budget)
check('fits_physical_scaling',physical['minimum']==10 and physical['maximum']==24 and physical['level']==17)
fits.writeto(OUT/'singleton.fits',cube[np.newaxis],overwrite=True)
check('singleton_axis',science.extract(OUT/'singleton.fits',box,'ACTUAL',2,budget)['shape']==[4,7,8])
check('colour_ranges',science.fraction(3,[0,8])==.375 and science.fraction(3,[2,4])==.5 and science.fraction(1,[1,1])==.5)
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
s.frelled.spectral_stretch=2
s.frelled_analysis.filepath=str(path);s.frelled_mapping.product='RENZOGRAM'
p=s.frelled_mapping.renzogram;p.level=2.25;p.palette='jet'
a=regions.create(bpy.context,'Renzo_001','CUBOID',(4,4,3.5),np.diag((8,8,7)))
check('generate_operator',bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
obs=r.objects(s);check('owner_membership',len(obs)==1 and all(o.get('frelled_mapping_region')==a for o in obs))
check('xy_alignment',all(np.allclose([v.co.x for v in o.data.vertices],2.75) for o in obs))
check('depth_alignment',all(v.co.y==d.value for o in obs for v,d in zip(o.data.vertices,o.data.attributes[rg.CHANNEL].data)))
bpy.context.view_layer.update()
evaluated_count=0
for o in obs:
    evaluated=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated_count+=len(evaluated.to_mesh().vertices);evaluated.to_mesh_clear()
check('generated_mesh_budget',evaluated_count==result['vertices'])
ids=[o.data.as_pointer() for o in obs];p.renzo_thickness=.3
check('live_thickness_no_rebuild',ids==[o.data.as_pointer() for o in obs] and all(abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-.3)<1e-6 for o in obs))
p.renzo_palette='SINGLE';p.renzo_colour=(.2,.4,.8)
check('live_single_colour',all(np.allclose(o.data.materials[0].diffuse_color[:3],(.2,.4,.8)) for o in obs))
p.renzo_display='TRANSPARENT';p.renzo_opacity=.2
check('opaque_contours',all('Opacity' not in o.data.materials[0].node_tree.nodes and
      o.data.materials[0].surface_render_method=='DITHERED' for o in obs))
p.renzo_scaling='NORMALISED';check('scaling_preserves_level',abs(p.level-2.25/7)<1e-6)
p.renzo_scaling='ACTUAL';check('scaling_round_trip',abs(p.level-2.25)<1e-6)
for stretch in (5,0,2):
    s.frelled.spectral_stretch=stretch
    r.update(s)
    check('stretch_'+str(stretch),all(rg.nodes(o)['Spectral stretch'].inputs['Scale'].default_value.y==stretch and abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-.3)<1e-6 for o in obs))
a.name='Renamed_001'
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='RENZOGRAM',target='Renzogram')
check('visibility_hide',all(o.hide_get() and o.hide_render for o in obs))
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('select_keeps_owner',a.select_get() and all(o.select_get() and not o.hide_get() for o in obs))
before=set(bpy.data.objects);p.level=200
fails('regenerate_failure_retains',lambda:r.generate(bpy.context))
check('failed_generation_no_leaks',set(bpy.data.objects)==before)
p.level=2.25
b=regions.create(bpy.context,'ZZOutside_001','CUBOID',(100,100,100),np.diag((8,8,8)))
a.select_set(True);before=set(bpy.data.objects)
fails('multi_owner_rollback',lambda:r.generate(bpy.context))
check('staged_cleanup',set(bpy.data.objects)==before)
regions.remove(b);a.select_set(True)
bpy.context.view_layer.objects.active=a
oldcap=bpy.context.scene.frelled_safety.mesh_vertices;bpy.context.scene.frelled_safety.mesh_vertices=30
fails('budget_retains_existing',lambda:r.generate(bpy.context))
bpy.context.scene.frelled_safety.mesh_vertices=oldcap
check('budget_cleanup',len(r.objects(s))==1)
for field in ('scaling','level','thickness','palette','colour','colour_range'):
    check('tooltip_'+field,'PLACEHOLDER' not in p.bl_rna.properties['renzo_'+field].description)
# Two overlapping owners retain independent appearance and shared selected range.
b=regions.create(bpy.context,'Second_001','CUBOID',(4,3,3.5),np.diag((8,2,7)))
a.select_set(True);p.colour_range='SELECTED';r.generate(bpy.context)
both=r.objects(s)
check('selected_range_shared',all(list(o['frelled_renzogram_ranges']['SELECTED'])==[0,4] for o in both))
b.select_set(False);p.thickness=.7
check('appearance_scoped',all(abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-(.7 if o.get('frelled_mapping_region')==a else .3))<1e-6 for o in both))
p.palette='jet';p.colour_range='LOCAL'
from viewer import palettes
for o in both:
    if o.get('frelled_mapping_region')==a:
        check('local_colour',all(np.allclose(c.color,palettes.table('jet')[round(d.value/4*255)]) for c,d in zip(o.data.color_attributes[rg.COLOUR].data,o.data.attributes[rg.CHANNEL].data)))
b.select_set(True);a.select_set(False);bpy.context.view_layer.objects.active=b
check('delete_operator',bpy.ops.frelled.mapping_placeholder(action='DELETE')=={'FINISHED'})
check('delete_scoped',all(o.get('frelled_mapping_region')==a for o in r.objects(s)))
regions.remove(b);a.select_set(True);bpy.context.view_layer.objects.active=a
# First cube axes ignore the remembered oblique/projection view. Redraw retains its explicit reorientation.
s.frelled_analysis.filepath=str(check_input('M33.fits'))
model=coordinates.build_model(s.frelled_analysis.filepath,s.frelled_analysis.rest_frequency,'PIXELS','NATIVE')
axes.set_view(s,(1,0,0));s['frelled_projection']='ZY'
axes.commit(s,model)
check('first_axes_xy',json.loads(s['frelled_axes_layout'])==['XY',True,'XY',True])
axes.update(s,reorient=True,view_projection='ZY',view_negative=False)
check('redraw_reorients',json.loads(s['frelled_axes_layout'])[0]=='ZY')
axes.dispose(axes.collection(s))
# Replace analytic maps with real M33 contours for visual inspection.
regions.remove(a)
owner=regions.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(150,80,135),np.diag((300,160,270)))
p.level=.2;p.palette='jet';p.display='OPAQUE';p.thickness=.4;p.colour_range='GLOBAL'
check('m33_generate',bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
check('m33_multiple_channels',len(r.objects(s))==1 and len({d.value for d in r.objects(s)[0].data.attributes[rg.CHANNEL].data})>10)
degree=np.zeros(len(r.objects(s)[0].data.vertices),dtype=int)
for edge in r.objects(s)[0].data.edges:
    degree[list(edge.vertices)]+=1
check('m33_closed_loops',np.any(degree==2))
from scipy.ndimage import map_coordinates
with fits.open(s.frelled_analysis.filepath) as hdus:
    data=hdus[0].data
    o=r.objects(s)[0]
    points=np.array([v.co[:] for v in o.data.vertices])
    for channel in sorted(set(points[:,1].astype(int)))[::5]:
        xy=points[points[:,1]==channel]
        values=map_coordinates(data[channel], [xy[:,2]-.5,xy[:,0]-.5],order=1,prefilter=False)
        # Blender stores coordinates as float32. Bound their intensity error
        # using the local gradient rather than a fixed intensity tolerance.
        plane=data[channel]
        ix=np.clip(np.floor(xy[:,0]-.5).astype(int),0,plane.shape[1]-2)
        iy=np.clip(np.floor(xy[:,2]-.5).astype(int),0,plane.shape[0]-2)
        corners=np.array([plane[iy,ix],plane[iy,ix+1],plane[iy+1,ix],plane[iy+1,ix+1]])
        tolerance=2e-5*(1+np.ptp(corners,axis=0))
        check('m33_level_interpolation_'+str(channel),np.isfinite(values).all() and np.all(np.abs(values-.2)<tolerance))
check_save(filepath=str(OUT/'renzograms.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'renzograms.blend'))
s=bpy.context.scene;r.update(s)
check('reopen_owner_and_width',all(o.get('frelled_mapping_region') and abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-.4)<1e-6 for o in r.objects(s)))
viewer.unregister();viewer.register();check('reregister',len(r.objects(s))==1)
# Orthographic front and oblique images use emission colours without scene lights.
for o in s.objects:
    if o.get('frelled_region'):o.hide_render=True
regions.collection(s).hide_render=True
camdata=bpy.data.cameras.new('Check camera');cam=bpy.data.objects.new('Check camera',camdata);s.collection.objects.link(cam);s.camera=cam
camdata.type='ORTHO';camdata.ortho_scale=350
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=8
s.render.resolution_x=850;s.render.resolution_y=850;s.render.resolution_percentage=100
s.world.color=(.015,.015,.015);s.view_settings.view_transform='Standard'
for name,location in [('xy',(150,-600,135)),('oblique',(470,-550,380))]:
    cam.location=location;cam.rotation_euler=(Vector((150,80,135))-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
owner=regions.regions(s)[0];regions.remove(owner)
check('owner_delete_cleanup',not r.objects(s))
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('RENZOGRAM_CHECKS',len(report))
