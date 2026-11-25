"""Single-object channel visibility with real sparse slices and saved viewers."""
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from astropy.io import fits
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (component_controls, geometry, jobs, modes, project_folder,
                    query_links, regions, renzograms as r, renzogram_geometry as rg,
                    renzogram_legend, saving, work_paths)

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/renzograms'
    if os.environ.get('FRELLED_OS_CHECK_OUT') else 'Stage29 renzogram checks')
checks = []
def check(name, value):
    assert value, name
    checks.append(name)

def finish():
    deadline = time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline, 'Cube preparation timed out'
        jobs.poll_job(); modes.poll(); time.sleep(.005)

def evaluated(ob):
    bpy.context.view_layer.update()
    return ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data

def channels(ob):
    mesh = evaluated(ob)
    return {d.value for d in mesh.attributes[rg.CHANNEL].data} if len(mesh.vertices) else set()

viewer.register()
bpy.context.preferences.use_preferences_save = False
scene = bpy.context.scene; scene['frelled_viewer'] = True
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
z,y,x = np.indices((12,16,24))
data = np.exp(-((x-12)**2/30+(y-8)**2/15+(z-6)**2/100)).astype('f4')
source = OUT/'contours.fits'; fits.writeto(source, data, overwrite=True)
scene.frelled.filepath = scene.frelled_analysis.filepath = str(source)
p = scene.frelled_mapping.renzogram; p.level = .2; p.thickness = .15; p.palette = 'jet'
scene.frelled_mapping.product = 'RENZOGRAM'
owner = regions.create(bpy.context, 'Zeta_001', 'CUBOID', (12,5.5,8), np.diag((24,12,16)))
r.generate(bpy.context)
ob = r.objects(scene)[0]
check('One mesh owns every contour channel', len(r.objects(scene))==1 and ob.type=='MESH')
check('All twelve channels visible in 3D', channels(ob)==set(range(12)))
check('Channel locking defaults off', not p.lock_to_channel)
original = np.array([v.co[:] for v in ob.data.vertices])
full_count = len(evaluated(ob).vertices)
check('Closed contour edges retained', len(ob.data.edges)==len(ob.data.vertices))
check('Four bevel vertices per source point', full_count==4*len(original))
for colour_range, limits in [('GLOBAL',(0,12)),('LOCAL',(-.5,11.5)),('SELECTED',(-.5,11.5))]:
    p.colour_range=colour_range
    from viewer import palettes
    expected = palettes.table('jet')[np.rint(np.clip((original[:,1]-limits[0])/(limits[1]-limits[0]),0,1)*255).astype(int)]
    actual = np.array([c.color[:] for c in ob.data.color_attributes[rg.COLOUR].data])
    check(colour_range+' channel colours', np.allclose(actual,expected))
p.colour_range='GLOBAL'
scene.frelled.spectral_stretch = 2.3; r.update(scene)
ids = ob.data.as_pointer()
for stretch in (0., 2.3):
    scene.frelled.spectral_stretch=stretch; r.update(scene)
    check('Stretch preserves width '+str(stretch), len(evaluated(ob).vertices)==full_count and
          abs(rg.nodes(ob)['Thickness'].inputs['Radius'].default_value-.15)<1e-6)
bpy.context.view_layer.update(); depsgraph=bpy.context.evaluated_depsgraph_get()
r.update(scene); bpy.context.view_layer.update()
check('Idle update avoids persistent graph changes', not any(u.id.original==ob for u in depsgraph.updates))

# Export a real sparse cube and use the ordinary mode/frame/projection path.
scene.frelled.sparse_factor=3
scene.frelled['live_low']=0.; scene.frelled['live_high']=1.
scene.frelled.scheme='GREY'
jobs.start_job(scene, 'export'); finish()
modes.request_mode(scene,'2D'); finish()
geometry.apply_projection(scene,'XY',False)
scene.frelled.spectral_stretch=2.3; r.update(scene)
scene.frame_set(2)
check('Unlocked 2D retains every contour', channels(ob)==set(range(12)))
p.lock_to_channel = True
for frame, channel in enumerate(modes.manifest(scene)['indices']['XY'],1):
    scene.frame_set(frame)
    check('Frame '+str(frame)+' selects original sparse channel '+str(channel), channels(ob)=={channel})
    mesh=evaluated(ob)
    expected=palettes.table('jet')[round(channel/12*255)]
    check('Evaluated colour survives filtering '+str(channel), all(np.allclose(c.color,expected) for c in mesh.color_attributes[rg.COLOUR].data))
    check('Contour sits on the slice '+str(channel), all(abs(v.co.y-channel*2.3)<=p.thickness*1.01 for v in mesh.vertices))
for projection in ('XZ','ZY'):
    modes.project(scene,projection,False)
    check(projection+' follows the spectral channel lock', channels(ob)=={r.visible_channel(scene)})
modes.project(scene,'XY',True)
check('Reversed XY retains per-channel filtering', len(channels(ob))==1)
scene.frame_set(3)
check('Frame handler filters without the live timer', channels(ob)=={6})
scene['frelled_slice_error']=True; r.update(scene)
check('Unavailable slice shows no contours', not channels(ob))
del scene['frelled_slice_error']; r.update(scene)
check('Slice recovery restores the current contour', channels(ob)=={6})
from viewer import navigation
for projection in ('XY','XZ','ZY'):
    modes.project(scene,projection,False)
    scene.frelled.show_fits = False
    scene.cursor.location = (123.,234.,345.)
    for frame in (1,2):
        scene.frame_set(frame)
        navigation.lock_cursor_to_slice(scene)
        check('Hidden FITS leaves cursor free '+projection+str(frame), tuple(scene.cursor.location)==(123.,234.,345.))
        check('Hidden FITS still filters contours '+projection+str(frame), channels(ob)=={r.visible_channel(scene)})
    p.lock_to_channel = False
    check('Unlocked hidden FITS shows all contours '+projection, channels(ob)==set(range(12)))
    p.lock_to_channel = True
    scene.frelled.show_fits = True
    navigation.lock_cursor_to_slice(scene)
    axis = geometry.AXES[projection]
    index = modes.manifest(scene)['indices'][projection][scene.frame_current-1]
    expected = index*scene.frelled.spectral_stretch if projection=='XY' else index
    check('Visible FITS locks cursor '+projection, abs(scene.cursor.location[axis]-expected)<1e-4)
modes.project(scene,'XY',False);scene.frame_set(3)
scene.frelled.show_fits = False
scene['frelled_slice_error'] = True;r.update(scene)
check('Missing hidden FITS does not hide the locked contour',channels(ob)=={6})
del scene['frelled_slice_error'];scene.frelled.show_fits=True
r.action(bpy.context,'VISIBILITY')
check('Local hide still hides the mesh', ob.hide_get() and ob.hide_render)
scene.frame_set(2)
check('Channel change preserves local hide', ob.hide_get() and ob.hide_render)
r.action(bpy.context,'VISIBILITY')
component_controls.set_group_visible(scene,'maps',False)
check('Generated maps master gate hides the mesh', ob.hide_viewport and ob.hide_render)
scene.frame_set(3)
component_controls.set_group_visible(scene,'maps',True)
r.update(scene)
check('Master gate restoration preserves current channel', not ob.hide_viewport and not ob.hide_render and channels(ob)=={6})
p.thickness=.3; p.palette='SINGLE'; p.colour=(.1,.7,.2)
check('Appearance keeps the same editable mesh', ob.data.as_pointer()==ids and abs(rg.nodes(ob)['Thickness'].inputs['Radius'].default_value-.3)<1e-6)
check('Single colour reaches evaluated geometry', all(np.allclose(c.color,(.1,.7,.2,1)) for c in evaluated(ob).color_attributes[rg.COLOUR].data))
modes.request_mode(scene,'3D'); finish(); r.update(scene)
for shown in (False,True):
    scene.frelled.show_fits=shown
    scene.frame_set(2);r.update(scene)
    check('3D channel lock is independent of Show FITS '+str(shown),channels(ob)=={3})
p.lock_to_channel=False;scene.frelled.show_fits=True
check('Disabling lock in 3D restores all channels',channels(ob)==set(range(12)))
check('Filtering preserves original editable contours', np.array_equal(original,np.array([v.co[:] for v in ob.data.vertices])))

# A failed second region or legend must retain every prior object/resource.
def resources():
    return tuple(set(group) for group in (bpy.data.objects,bpy.data.meshes,bpy.data.materials,bpy.data.node_groups,bpy.data.collections))
before=resources()
with patch.object(renzogram_legend,'build',side_effect=ValueError('Injected legend failure')):
    try:r.generate(bpy.context)
    except ValueError:pass
    else:raise AssertionError('Injected failure was ignored')
check('Failed generation cleans staged meshes, materials and node groups',resources()==before)
stretch=scene.frelled.spectral_stretch
second=regions.create(bpy.context,'Alpha_001','CUBOID',(12,5.5*stretch,8),np.diag((24,12*stretch,16)))
owner.select_set(True); r.generate(bpy.context)
check('Multiple regions each have one renzogram mesh',len(r.objects(scene))==2)
second.select_set(False); bpy.context.view_layer.objects.active=owner
p.thickness=.6
check('Appearance applies only to selected regions',all(abs(rg.nodes(o)['Thickness'].inputs['Radius'].default_value-(.6 if o.get('frelled_mapping_region')==owner else .3))<1e-6 for o in r.objects(scene)))

# Legacy curve maps in existing viewers remain supported without conversion.
curve=bpy.data.curves.new('Old renzogram','CURVE'); curve.dimensions='3D'
spline=curve.splines.new('POLY'); spline.points.add(1)
spline.points[0].co=(0,0,0,1); spline.points[1].co=(1,0,1,1)
legacy=bpy.data.objects.new('Old channel 3',curve);scene.collection.objects.link(legacy)
legacy['frelled_renzogram_channel']=3;legacy['frelled_mapping_region']=owner
legacy['frelled_mapping_product']='RENZOGRAM'
legacy['frelled_renzogram_ranges']=dict(GLOBAL=[0,12],LOCAL=[0,12],SELECTED=[0,12])
mat=bpy.data.materials.new('Old renzogram colour');mat.use_nodes=True
mat.node_tree.nodes.clear()
emission=mat.node_tree.nodes.new('ShaderNodeEmission');emission.name='Colour'
output=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
curve.materials.append(mat)
modes.request_mode(scene,'2D');finish();modes.project(scene,'XY',False)
p.lock_to_channel=True
scene.frame_set(1);check('Legacy other-channel curves hidden',legacy.hide_get() and legacy.hide_render)
scene.frame_set(2);check('Legacy current-channel curve shown',not legacy.hide_get() and not legacy.hide_render)
check('Legacy stretch retained',abs(legacy.location.y-3*scene.frelled.spectral_stretch)<1e-6)
saved=OUT/'Project/Animations/Display/renzograms.blend'
saved.parent.mkdir(parents=True,exist_ok=True)
saving.save_project(filepath=str(saved))
bpy.ops.wm.open_mainfile(filepath=str(saved))
scene=bpy.context.scene; r.update(scene)
combined=[o for o in r.objects(scene) if o.get('frelled_renzogram_combined')]
check('Saved meshes reopen with channel filtering',len(combined)==2 and all(channels(o)=={3} for o in combined))
scene.frame_set(4)
check('Reopened viewers follow another sparse channel',all(channels(o)=={9} for o in combined))
owner=next(o for o in regions.regions(scene) if o.name=='Zeta_001')
groups=set(bpy.data.node_groups);regions.remove(owner)
check('Deleting owner removes combined and legacy maps',len(r.objects(scene))==1)
check('Deleting owner releases its node group',len(set(bpy.data.node_groups))==len(groups)-1)

field=dict(ra=0.,dec=0.,width=.1,height=.1,radius=.1)
entries=[(name,field,[]) for name in ('zeta','beta','Alpha','alpha','A & B')]
before=list(entries)
html=query_links.index(OUT/'HTML',iter(entries)).read_text(encoding='utf-8')
names=['A &amp; B','Alpha','alpha','beta','zeta']
check('Multi-region HTML sorts names without case and escapes text', [html.index('<h2>'+name+'</h2>') for name in names]==sorted(html.index('<h2>'+name+'</h2>') for name in names))
check('HTML sorting does not change caller order',entries==before)
(OUT/'checks.json').write_text(json.dumps(dict(checks=checks,count=len(checks)),indent=2))
print('STAGE29_RENZOGRAM_CHECKS',len(checks))
