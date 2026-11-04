"""Small synthetic isosurface and legend lifecycle checks; no display-volume import."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import sys, json
import bpy
import numpy as np
from astropy.io import fits
from scipy.ndimage import map_coordinates

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/isosurfaces');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import isosurfaces as iso, isosurface_science as science, isosurface_legend as legend
from viewer import renzograms, renzogram_legend, regions, region_axes, mapping, axes, coordinates
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
def fails(name,fn):
    try:fn()
    except ValueError:report[name]=True
    else:raise AssertionError(name)

z,y,x=np.indices((5,8,9));cube=((x-4)**2+(y-3.5)**2+(z-2)**2).astype(np.float32)
path=OUT/'radial.fits';fits.writeto(path,cube,header=fits.Header({'BUNIT':'Jy/beam'}),overwrite=True)
s.frelled_analysis.filepath=str(path);s.frelled.spectral_stretch=2
s.frelled_analysis.convention='PIXELS'
axes.commit(s,coordinates.build_model(str(path),convention='PIXELS'))
p=s.frelled_mapping.isosurfaces;p.minimum=4;p.maximum=12;p.step=4;p.palette='jet'
check('fresh_iso_max_opacity',p.iso_opacity==1)
result=science.extract(path,[[0,0,0],[9,8,5]],p,mapping.check_mesh_budget)
check('three_levels',[v[0] for v in result['surfaces']]==[4,8,12])
check('finite_geometry',all(np.isfinite(v).all() for _,v,_ in result['surfaces']))
check('coordinate_range',all(v[:,0].min()>=.5 and v[:,0].max()<=8.5 and v[:,1].min()>=0 and v[:,1].max()<=4 and v[:,2].min()>=.5 and v[:,2].max()<=7.5 for _,v,_ in result['surfaces']))
for level,vertices,_ in result['surfaces']:
    data=map_coordinates(cube,[vertices[:,1],vertices[:,2]-.5,vertices[:,0]-.5],order=1,prefilter=False)
    check('interpolated_level_'+str(level),np.max(np.abs(data-level))<2e-5)
hole=cube.copy();hole[:,3,:]=np.nan;hole[2,2,2]=np.inf
fits.writeto(OUT/'holes.fits',hole,overwrite=True)
holes=science.extract(OUT/'holes.fits',[[0,0,0],[9,8,5]],p,mapping.check_mesh_budget)
check('holes_finite',all(np.isfinite(v).all() for _,v,_ in holes['surfaces']))
# Preserve small physical differences above a large FITS zero point.
offset=fits.PrimaryHDU(np.rint(cube*10).astype(np.int16))
offset.header['BSCALE']=.1;offset.header['BZERO']=1000000.
offset.writeto(OUT/'scaled.fits',overwrite=True)
p.minimum=1000004;p.maximum=1000012;p.step=4
scaled=science.extract(OUT/'scaled.fits',[[0,0,0],[9,8,5]],p,mapping.check_mesh_budget)
check('physical_scaling',len(scaled['surfaces'])==3 and abs(scaled['minimum']-1000000.2)<.02)
p.minimum=4;p.maximum=12;p.step=4
p.scaling='NORMALISED';p.minimum=.2;p.maximum=.8;p.step=.3
normal=science.extract(path,[[0,0,0],[9,8,5]],p,mapping.check_mesh_budget)
check('normalised_levels',len(normal['surfaces'])==3 and normal['surfaces'][0][0]>normal['minimum'])
p.scaling='ACTUAL';p.minimum=4;p.maximum=12;p.step=4
p.spacing='MULTIPLY';p.minimum=2;p.maximum=20;p.factor=2
check('multiply_levels',science.levels(p,0,32)==[2,4,8,16])
p.spacing='ADD';p.minimum=4;p.maximum=12
owner=regions.create(bpy.context,'Iso_001','CUBOID',(4.5,4,5),np.diag((9,10,8)))
region_axes.generate(bpy.context)
s.frelled_mapping.product='ISOSURFACES'
check('generate_operator',bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
obs=iso.objects(s);check('mesh_count',len(obs)==3)
check('level_order_saved',sorted(o['frelled_isosurface_index'] for o in obs)==[0,1,2] and all(o['frelled_isosurface_count']==3 for o in obs))
check('multiply_uses_level_rank',abs(iso.level_opacity({'frelled_isosurface_index':1,'frelled_isosurface_count':4})-.4)<1e-6)
check('owner_tags',all(o.get('frelled_mapping_region')==owner for o in obs))
check('stretch',all(o.scale.y==2 for o in obs))
coll=legend.collections(s)[0]
check('legend_labels',len([o for o in coll.objects if 'frelled_legend_label' in o])==4)
bar=next(o for o in coll.objects if o.get('frelled_legend_part')=='bar')
check('bar_vertical',bar.scale.z>bar.scale.x)
model=json.loads(region_axes.collections(s)[0]['frelled_region_axes_model'])
entries=axes.layout(model,'XY',True,'XY')
right=[o for o in region_axes.collections(s)[0].objects if 'axes_label' in o and o['axes_label']<len(entries) and entries[o['axes_label']]['axis']==1 and entries[o['axes_label']]['outward'][0]>.5]
check('right_labels_replaced',bool(right) and all(o.hide_get() for o in right))
main=axes.collection(s);main_entries=axes.layout(axes.model(s),'XY',True,'XY')
main_right=[o for o in main.objects if 'axes_label' in o and o['axes_label']<len(main_entries) and main_entries[o['axes_label']]['axis']==1 and main_entries[o['axes_label']]['outward'][0]>.5]
check('main_right_replaced',bool(main_right) and all(o.hide_get() for o in main_right))
sizes=[o.data.size for o in coll.objects if 'frelled_legend_label' in o]
s.frelled_mapping.axes.label_size=1.5;legend.update(s)
check('live_label_size',np.allclose([o.data.size for o in coll.objects if 'frelled_legend_label' in o],np.array(sizes)*1.5))
p.iso_display='TRANSPARENT'
ordered=sorted(obs,key=lambda o:o['frelled_isosurface_level'])
def alphas():return [o.data.materials[0].node_tree.nodes['View opacity'].inputs[0].default_value for o in ordered]
check('legacy_floor_and_full_peak',np.allclose(alphas(),(.1,.55,1)))
check('edge_shader',all(o.data.materials[0].surface_render_method=='BLENDED' and
    o.data.materials[0].node_tree.nodes['Surface'].inputs['Alpha'].is_linked and
    o.data.materials[0].node_tree.nodes['View opacity'].inputs[1].is_linked and
    abs(o.data.materials[0].node_tree.nodes['Edge falloff'].inputs[2].default_value-.2)<1e-6 for o in obs))
old=ordered[0];old_mesh=old.data.as_pointer();old_mat=old.data.materials[0].as_pointer()
nodes=old.data.materials[0].node_tree.nodes
for name in ('View geometry','View normal dot','Absolute facing','Rim factor','Edge falloff','View opacity'):
    nodes.remove(nodes[name])
del old['frelled_isosurface_index'];del old['frelled_isosurface_count']
nodes['Surface'].inputs['Alpha'].default_value=.4
iso.update(s)
check('saved_material_upgrade',old.data.as_pointer()==old_mesh and old.data.materials[0].as_pointer()==old_mat and
    nodes.get('View opacity') is not None and np.allclose(alphas(),(.1,.55,1)))
check('saved_rank_upgrade',old['frelled_isosurface_index']==0 and old['frelled_isosurface_count']==3)
p.iso_opacity=.25
check('live_blended_alpha',np.allclose(alphas(),(.1,.175,.25)))
s.frelled.clip_alpha=.6
check('clip_lower_two',all(o.hide_get() and o.hide_render for o in ordered[:2]) and not ordered[2].hide_get())
check('clip_keeps_bar',legend.visible(s,coll))
s.frelled.clip_alpha=.5
check('clip_lower_one',ordered[0].hide_get() and all(not o.hide_get() for o in ordered[1:]))
s.frelled.clip_alpha=0
check('clip_restore',all(not o.hide_get() for o in ordered))
p.iso_colour=(.2,.4,.6);p.iso_palette='SINGLE'
check('live_colour',all(np.allclose(o.data.materials[0].diffuse_color[:3],(.2,.4,.6)) for o in obs))
p.iso_display='OPAQUE'
check('opaque',all(o.data.materials[0].surface_render_method=='DITHERED' and
    o.data.materials[0].node_tree.nodes['View opacity'].inputs[0].default_value==1 and
    o.data.materials[0].node_tree.nodes['Edge falloff'].inputs[2].default_value==1 for o in obs))
s.frelled.clip_alpha=.6
check('opaque_still_clips_levels',all(o.hide_get() for o in ordered[:2]) and not ordered[2].hide_get())
s.frelled.clip_alpha=0
area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
area.spaces.active.shading.color_type='OBJECT';area.spaces.active.shading.light='MATCAP'
with bpy.context.temp_override(area=area):bpy.ops.frelled.shading(mode='SOLID')
check('plain_material_studio',area.spaces.active.shading.color_type=='MATERIAL' and area.spaces.active.shading.light=='STUDIO')
s.frelled.spectral_stretch=3
check('stretch_live',all(o.scale.y==3 for o in obs))
owner.select_set(True);bpy.context.view_layer.objects.active=owner
s.frelled_mapping.product='RENZOGRAM';rp=s.frelled_mapping.renzogram;rp.level=8;rp.palette='jet'
renzograms.generate(bpy.context)
rc=renzogram_legend.collections(s)[0]
check('iso_precedence',legend.visible(s,coll) and not renzogram_legend.visible(s,rc))
s.frelled_mapping.product='ISOSURFACES';iso.action(bpy.context,'VISIBILITY')
check('renzo_revealed',not legend.visible(s,coll) and renzogram_legend.visible(s,rc))
check('right_labels_remain_replaced',all(o.hide_get() for o in right))
check('main_labels_remain_replaced',all(o.hide_get() for o in main_right))
iso.action(bpy.context,'VISIBILITY')
before=set(bpy.data.objects);p.minimum=999
fails('failed_regeneration',lambda:iso.generate(bpy.context))
check('rollback',set(bpy.data.objects)==before)
p.minimum=4
outside=regions.create(bpy.context,'Outside_001','CUBOID',(100,100,100),np.diag((8,8,8)))
owner.select_set(True)
before=set(bpy.data.objects);beforecoll=set(bpy.data.collections);beforemats=set(bpy.data.materials)
fails('multi_region_rollback',lambda:iso.generate(bpy.context))
check('multi_region_cleanup',set(bpy.data.objects)==before and set(bpy.data.collections)==beforecoll and set(bpy.data.materials)==beforemats)
regions.remove(outside);owner.select_set(True);bpy.context.view_layer.objects.active=owner
old=bpy.context.scene.frelled_safety.mesh_vertices;bpy.context.scene.frelled_safety.mesh_vertices=10
fails('budget',lambda:iso.generate(bpy.context));bpy.context.scene.frelled_safety.mesh_vertices=old
check('budget_retains_maps',len(iso.objects(s))==3)
p.minimum=8;p.maximum=8;p.palette='jet';iso.generate(bpy.context)
check('single_level',len(iso.objects(s))==1)
coll=legend.collections(s)[0]
bar=next(o for o in coll.objects if o.get('frelled_legend_part')=='bar')
pixels=np.array(bar.data.materials[0].node_tree.nodes['Ramp'].image.pixels[:]).reshape(-1,4)
check('single_level_constant_bar',np.allclose(pixels,pixels[0]))
p.minimum=4;p.maximum=12;iso.generate(bpy.context)
check('multiple_restored',len(iso.objects(s))==3)
for field in ('scaling','spacing','palette','colour','display','opacity'):
    check('tooltip_'+field,'PLACEHOLDER' not in p.bl_rna.properties['iso_'+field].description)
check_save(filepath=str(OUT/'isosurfaces.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'isosurfaces.blend'))
s=bpy.context.scene;iso.update(s);coll=legend.collections(s)[0]
check('reopen_geometry',len(iso.objects(s))==3)
check('reopen_bar',legend.visible(s,coll) and next(o for o in coll.objects if o.get('frelled_legend_part')=='bar').data.materials[0].node_tree.nodes['Ramp'].image.packed_file is not None)
check('reopen_priority',not renzogram_legend.visible(s,renzogram_legend.collections(s)[0]))
viewer.unregister();viewer.register();iso.update(s)
check('reregister',len(iso.objects(s))==3 and len(legend.collections(s))==1)
owner=regions.regions(s)[0];owner.select_set(True);bpy.context.view_layer.objects.active=owner
iso.action(bpy.context,'DELETE')
check('delete_restores_renzo',not legend.collections(s) and renzogram_legend.visible(s,renzogram_legend.collections(s)[0]))
check('delete_cleanup',not any(im.get('frelled_isosurface_legend') for im in bpy.data.images))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('ISOSURFACE_CHECKS',len(report))
