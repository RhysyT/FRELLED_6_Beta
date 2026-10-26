"""Legend science, appearance, ownership, saving and XY render checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys,json,time
import numpy as np
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/renzogram-legend');OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import renzograms as r,renzogram_legend as l,region_axes as ra,regions,coordinates,axes
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
report={}
def check(name,value):
    assert value,name
    report[name]=True
s.frelled.spectral_stretch=3.75
s.frelled_analysis.filepath=str(check_input('M33.fits'))
s.frelled_mapping.product='RENZOGRAM';p=s.frelled_mapping.renzogram;p.level=.2;p.palette='jet';p.thickness=.4
a=regions.create(bpy.context,'Legend_001','CUBOID',(150,150,135),np.diag((200,300,240)))
ra.generate(bpy.context);r.generate(bpy.context)
coll=l.collections(s)[0];model=json.loads(coll['frelled_legend_model'])
full=coordinates.build_model(s.frelled_analysis.filepath,s.frelled_analysis.rest_frequency,bounds=model['bounds'],projections=('XY',))
check('same_spectral_axis_model',model['edge']==next(e for e in full['projections']['XY']['edges'] if e['axis']==2 and e['sides']==[0,0]))
src=coordinates.Source(s.frelled_analysis.filepath,s.frelled_analysis.rest_frequency)
for i,t in enumerate(model['edge']['ticks']):
    expected=src.evaluate([np.array(t['anchor'])-coordinates.OFFSETS['XY']])[0,2]
    check('wcs_tick_'+str(i),abs(expected-t['value'])<model['edge']['step']*1e-5)
check('spectral_title',model['edge']['title']==src.spec_title)
labels=[o for o in coll.objects if 'frelled_legend_label' in o]
bar=next(o for o in coll.objects if o.get('frelled_legend_part')=='bar')
check('bar_vertical',bar.scale.z==240 and bar.scale.x<bar.scale.z)
sizes=[o.data.size for o in labels];s.frelled_mapping.axes.label_size=1.7
check('live_label_size',np.allclose([o.data.size for o in labels],np.array(sizes)*1.7))
poses=[(tuple(o.location),tuple(o.rotation_quaternion)) for o in labels]
s['frelled_projection']='ZY';axes.set_view(s,(1,0,0));r.update(s)
check('static_projection',poses==[(tuple(o.location),tuple(o.rotation_quaternion)) for o in labels])
entries=axes.layout(json.loads(ra.collections(s)[0]['frelled_region_axes_model']),'XY',True,'XY')
right=[o for o in ra.collections(s)[0].objects if 'axes_label' in o and o['axes_label']<len(entries) and entries[o['axes_label']]['axis']==1 and entries[o['axes_label']]['outward'][0]>.5]
check('right_labels_replaced',bool(right) and all(o.hide_get() for o in right))
r.action(bpy.context,'VISIBILITY')
check('hidden_restores_declination',all(not o.hide_get() for o in right) and all(o.hide_get() for o in coll.objects))
r.action(bpy.context,'VISIBILITY')
check('shown_replaces_declination',all(o.hide_get() for o in right))
image=bar.data.materials[0].node_tree.nodes['Ramp'].image
p.colour_range='LOCAL'
values=np.array(image.pixels[:]).reshape(-1,4)
from viewer import palettes
check('local_bar_endpoints',np.allclose(values[[0,-1]],palettes.table('jet')[[0,-1]]))
p.palette='SINGLE';p.colour=(.2,.4,.6)
check('single_colour',np.allclose(np.array(image.pixels[:]).reshape(-1,4)[:,:3],(.2,.4,.6)))
p.palette='jet';p.colour_range='GLOBAL'
oldz=bar.location.z;s.frelled.spectral_stretch=0
check('zero_stretch_keeps_bar',bar.location.y==0 and bar.location.z==oldz and not bar.hide_get())
s.frelled.spectral_stretch=3.1
# Count persistent rounding mismatches in the old update condition.
old_writes=sum(o.location.y!=o['frelled_renzogram_channel']*s.frelled.spectral_stretch for o in r.objects(s))
check('old_depth_rewrite_reproduced',old_writes>0)
bpy.context.view_layer.update();depsgraph=bpy.context.evaluated_depsgraph_get()
r.update(s);bpy.context.view_layer.update()
check('new_depth_update_is_idle',not any(u.id.original in r.objects(s) for u in depsgraph.updates))
report['old_repeated_depth_writes_per_tick']=old_writes
before=set(bpy.data.objects);beforecoll=set(bpy.data.collections)
oldbuild=l.build
def fail(*args,**kwargs):raise ValueError('Injected legend failure')
l.build=fail
try:r.generate(bpy.context)
except ValueError:pass
finally:l.build=oldbuild
check('generation_rollback',set(bpy.data.objects)==before and set(bpy.data.collections)==beforecoll)
a.name='Renamed_001';check('renamed_owner',coll.get('frelled_mapping_region')==a)
# Recompute under another spectral convention on explicit generation.
s.frelled_analysis.convention='FREQ';r.generate(bpy.context)
check('frequency_title','MHz' in json.loads(l.collections(s)[0]['frelled_legend_model'])['edge']['title'])
s.frelled_analysis.convention='DEFAULT';s.frelled_mapping.axes.label_size=.65
s.frelled.spectral_stretch=3.75;r.generate(bpy.context)
check_save(filepath=str(OUT/'legend.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'legend.blend'))
s=bpy.context.scene;l.update(s);coll=l.collections(s)[0]
check('reopen_packed',next(o for o in coll.objects if o.get('frelled_legend_part')=='bar').data.materials[0].node_tree.nodes['Ramp'].image.packed_file is not None)
viewer.unregister();viewer.register();l.update(s);check('reregister',len(l.collections(s))==1)
regions.collection(s).hide_render=True
camdata=bpy.data.cameras.new('Legend camera');cam=bpy.data.objects.new('Legend camera',camdata);s.collection.objects.link(cam);s.camera=cam
cam.location=(170,-650,135);cam.rotation_euler=(Vector((170,0,135))-cam.location).to_track_quat('-Z','Y').to_euler()
camdata.type='ORTHO';camdata.ortho_scale=410
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=8
s.render.resolution_x=1100;s.render.resolution_y=900;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.render.filepath=str(OUT/'xy.png');bpy.ops.render.render(write_still=True)
owner=regions.regions(s)[0];owner.select_set(True);bpy.context.view_layer.objects.active=owner
r.action(bpy.context,'DELETE')
check('delete_legend_cleanup',not l.collections(s) and not any(im.get('frelled_renzogram_legend') for im in bpy.data.images))
check('delete_restores_labels',all(not ob.hide_get() for ob in ra.collections(s)[0].objects if 'axes_label' in ob))
(OUT/'checks.json').write_text(json.dumps(report,indent=2));print('LEGEND_CHECKS',len(report))
