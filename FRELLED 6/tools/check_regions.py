"""Bounded region operators, native transforms, M33 mask science and persistence."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys, json
import time
import bpy
import bmesh
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT = check_work('viewer-checks/regions'); OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import regions as r, region_masks as m
viewer.register();check_setup_project()
s = bpy.context.scene; s['frelled_viewer'] = True
s.frelled.filepath = str(check_input('M33.fits'))
p = s.frelled_regions
report = {}

def check(key, test=True):
    assert test, key
    report[key] = True

def close(a,b,tol=2e-4):
    assert np.allclose(a,b,atol=tol,rtol=1e-6), (a,b)

def choose(objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1] if objects else None

def points(ob):
    bpy.context.view_layer.update()
    mat = np.array(ob.matrix_world)
    return r.vertices(ob.data) @ mat[:3,:3].T + mat[:3,3]

def op(action):
    assert bpy.ops.frelled.region(action=action) == {'FINISHED'}

def fails(fn):
    try: fn()
    except (ValueError, RuntimeError): return
    raise AssertionError('Expected rejection')

for ob in list(s.objects): bpy.data.objects.remove(ob,do_unlink=True)
s.frelled.spectral_stretch = 3.75
s.cursor.location = (150,150,135)
original_cursor = tuple(s.cursor.location)
objects = []
for shape in m.SHAPES[:-1]:
    p.shape = shape; p.prefix = shape.title(); p.count = 0
    op('ADD'); ob = bpy.context.object; objects.append(ob)
    close(ob.location, original_cursor); close(ob.dimensions,(5,5,5))
    check('primitive_'+shape, ob.name == shape.title()+'_001' and len(ob.data.polygons)>0)
    ob.rotation_euler = (.24,-.51,.72); ob.scale = (1.3,.7,2.1)
bpy.context.view_layer.update()
before = [points(ob) for ob in objects]
s.frelled.spectral_stretch = 1.25
for ob, expected in zip(objects,before):
    expected = expected.copy(); expected[:,1] /= 3
    close(points(ob),expected)
s.frelled.spectral_stretch = 3.75
for ob, expected in zip(objects,before): close(points(ob),expected)
check('rotated_all_shapes_global_stretch_reversible')
s.frelled.spectral_stretch = 0
for ob in objects: close(points(ob)[:,1],0)
fails(lambda:r.add(bpy.context)); fails(lambda:r.pixel_record(s,objects[0]))
s.frelled.spectral_stretch = 3.75
for ob, expected in zip(objects,before): close(points(ob),expected)
check('zero_stretch_snapshot_restore')

p.shape = 'WHOLE_CUBE'; p.prefix = 'Ignored'; op('ADD')
whole = bpy.context.object
close(whole.location,(150,150,135)); close(whole.dimensions,(300,300,270))
check('whole_cube_analysis_bounds',whole.name=='WholeCube_001' and p.prefix=='WholeCube')
s.frelled.spectral_stretch = 2
bpy.context.view_layer.update(); close(whole.dimensions,(300,160,270)); close(whole.location,(150,80,135))
check('whole_cube_stretches')

p.shape='CUBOID'; p.prefix='Name'; p.count=1; op('ADD'); n1=bpy.context.object
other = bpy.data.scenes.new('Collision scene')
for name in ('Name_003','Name_004'):
    ob=bpy.data.objects.new(name,None); other.collection.objects.link(ob)
p.count=3; op('ADD'); n5=bpy.context.object
check('global_collision_next_count',n5.name=='Name_005')
choose([n1,n5]); p.prefix='Renamed'; p.count=3; op('RENAME')
check('rename_batch_counters',sorted(ob.name for ob in (n1,n5))==['Renamed_003','Renamed_004'])
op('RENAME'); check('rename_idempotent',sorted(ob.name for ob in (n1,n5))==['Renamed_003','Renamed_004'])
for bad in ('FRELLED','AxesLabel','', 'bad name', 'a#b', 'a/b'):
    fails(lambda:m.prefix(bad))
check('reserved_and_unparseable_prefixes')

p.count=0; choose([n1,objects[0]]); op('SELECT')
check('prefix_zero_deselect_selected_only',not n1.select_get() and not n5.select_get() and objects[0].select_get())
op('SELECT'); check('prefix_zero_select_all',n1.select_get() and n5.select_get())
op('SELECT'); check('prefix_zero_deselect_all',not n1.select_get() and not n5.select_get())
p.count=3; op('SELECT'); check('single_toggle_on',n1.select_get()); op('SELECT'); check('single_toggle_off',not n1.select_get())
choose([n1,n5]); p.colour=(.2,.4,.6)
for ob in (n1,n5): close(ob.active_material.diffuse_color,(.2,.4,.6,1))
counts=[(len(ob.data.vertices),len(ob.data.polygons)) for ob in (n1,n5)]
op('WIRE'); check('wire_native_no_topology_change',all(ob.display_type=='WIRE' for ob in (n1,n5)))
op('SOLID'); check('solid_native_no_topology_change',counts==[(len(ob.data.vertices),len(ob.data.polygons)) for ob in (n1,n5)])

choose([objects[0]])
expected=points(objects[0]); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
close(points(objects[0]),expected)
check('native_apply_transforms')
choose([objects[1]])
objects[1].scale.x *= -1
expected=points(objects[1]); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
close(points(objects[1]),expected); r.pixel_record(s,objects[1])
check('mirrored_applied_primitive')
probe=r.create(bpy.context,'Probe_001','CUBOID',(0,0,0),np.eye(3)*5)
bm=bmesh.new(); bm.from_mesh(probe.data)
bmesh.ops.delete(bm,geom=[next(iter(bm.faces))],context='FACES_ONLY')
bm.to_mesh(probe.data);bm.free()
fails(lambda:r.pixel_record(s,probe)); r.remove(probe)
check('face_only_topology_edit_rejected')

exported = sorted(objects+[whole],key=lambda ob:ob.name)
choose(exported)
cursor=tuple(s.cursor.location); nav=tuple(s.frelled_navigation.pixels)
records=[r.pixel_record(s,ob) for ob in exported]
paths=r.export(bpy.context,OUT)
check('export_pair_and_selection_preserved',all(path.exists() for path in paths) and set(r.selected(bpy.context))==set(exported))
check('export_cursor_navigation_unchanged',tuple(s.cursor.location)==cursor and tuple(s.frelled_navigation.pixels)==nav)
pixels=m.read(paths[0]); world=m.read(paths[1]); converter=r.world(s)
for a,b in zip(pixels,world):
    result=converter.restore(b); close(a[3],result[3],1e-5); close(a[4],result[4],2e-5)
check('M33_all_shape_rotated_WCS_roundtrips')
from viewer import coordinates
for projection, offset in coordinates.OFFSETS.items():
    for record in records:
        exported_world=converter.export(record,projection)
        expected=converter.evaluate([record[3][[0,2,1]]-offset])[0]
        close(exported_world[3],expected,1e-7)
        restored=converter.restore(exported_world)
        close(restored[3],record[3],1e-5); close(restored[4],record[4],2e-5)
    check('navigation_aligned_WCS_'+projection)
# Independent finite difference/physical scale check at the cube centre.
src=converter.source; q=np.array((149.5,134.5,39.5)); jac=converter.jacobian(q)
plus=converter.evaluate([q+[.1,0,0]])[0]; minus=converter.evaluate([q-[.1,0,0]])[0]
delta=plus-minus; delta[0]=(delta[0]+180)%360-180
delta[0]*=np.cos(np.deg2rad(converter.evaluate([q])[0,1]))
close(jac[:,0],delta/.2,1e-5)
check('WCS_local_east_north_frequency_derivative')
headerless=OUT/'headerless.txt'
headerless.write_text('\n'.join(line+' # user description' for line in paths[0].read_text().splitlines() if not line.startswith('#')))
check('header_optional_inline_comments',len(m.read(headerless))==len(exported))
empty=OUT/'invalid.txt'; empty.write_text('# Comment only\n')
fails(lambda:m.read(empty))
empty.write_text('broken row\n'); fails(lambda:m.read(empty))
check('malformed_and_empty_preflight')
record=records[0]
fails(lambda:m.validate((record[0],record[1],record[2],record[3],np.zeros((3,3)))))
check('degenerate_geometry_rejected')

second=r.export(bpy.context,OUT)
check('paired_numbered_non_overwriting_exports',second[0]!=paths[0] and paths[0].read_text()==m.text(records))
count=len(r.regions(s))
r.import_records(bpy.context,records,{})
check('conflicts_skip_all',len(r.regions(s))==count)
made=r.import_records(bpy.context,records,{i:'RENAME' for i in range(len(records))})
check('conflicts_rename_all',len(made)==len(records) and all(ob.name!=rec[0] for ob,rec in zip(made,records)))
for ob in made:r.remove(ob)
made=r.import_records(bpy.context,records,{0:'RENAME'})
check('conflicts_individual',len(made)==1)
for ob in made:r.remove(ob)

saved_world=[points(ob) for ob in exported]
for ob in exported:r.remove(ob)
s.frelled.spectral_stretch=5
made=r.import_records(bpy.context,r.prepare(s,paths[1]),{})
for ob, expected in zip(made,saved_world):
    expected=expected.copy(); expected[:,1]*=2.5
    close(points(ob),expected,.001)
check('actual_WCS_import_changed_stretch')
# Failed construction cannot leave half an import or alter prior selection.
choose(made)
original=r.create
def broken(*args):
    if args[1].startswith('Sphere'): raise RuntimeError('injected construction failure')
    return original(*args)
r.create=broken
fails(lambda:r.import_records(bpy.context,records,{i:'RENAME' for i in range(len(records))}))
r.create=original
check('import_construction_rollback',set(r.selected(bpy.context))==set(made) and len(r.regions(s))==len(made)+2)

p.prefix='Keep'; p.count=7; p.colour=(.2,.7,.1)
snapshot={ob.name:points(ob) for ob in r.regions(s)}
blend=OUT/'regions-check.blend'
check_save(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend))
s=bpy.context.scene; p=s.frelled_regions
for name, expected in snapshot.items(): close(points(bpy.data.objects[name]),expected)
check('save_reopen_geometry_settings',p.prefix=='Keep' and p.count==7)
viewer.unregister(); viewer.register()
check('unregister_reregister',bpy.context.scene.frelled_regions.prefix=='Keep')
choose([bpy.data.objects['Renamed_003']]); op('DELETE')
check('delete_selected_regions_only','Renamed_003' not in bpy.data.objects and 'Name_003' in bpy.data.objects)

# Real bounded M33 display lifecycle: regions do not belong to disposable FITS stacks.
from viewer import jobs, modes
jobs.CACHE_ROOT=OUT/'cache'
settings=s.frelled
for kind in ('export','import'):
    for axis in ('xy','xz','zy'):setattr(settings,kind+'_'+axis,axis=='xy')
settings.sparse_factor=40; settings.data_min=0; settings.data_max=100; settings.log_scale=False
before_names={ob.name for ob in r.regions(s)}
def finish():
    deadline=time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline
        jobs.poll_job(); modes.poll(); time.sleep(.01)
    assert not settings.status.startswith('Failed'),settings.status
jobs.start_job(s,'export');finish()
check('real_two_slice_load_preserves_regions',{ob.name for ob in r.regions(s)}==before_names)
choose([r.regions(s)[0]])
for mode in ('2D','3D'):
    modes.request_mode(s,mode);finish()
    check('mode_'+mode+'_preserves_regions',{ob.name for ob in r.regions(s)}==before_names)
    if mode=='3D':
        check('3D_regions_visible',all(not ob.hide_get() for ob in r.regions(s)))
settings.show_fits=False
check('hide_FITS_preserves_regions',all(not ob.hide_get() for ob in r.regions(s)))
settings.show_fits=True
payload=json.dumps([(n,sh,c,centre.tolist(),basis.tolist()) for n,sh,c,centre,basis in records])
count=len(r.regions(s))
assert bpy.ops.frelled.region_conflicts(payload=payload,all_choice='SKIP')=={'FINISHED'}
check('actual_conflict_operator_skip',len(r.regions(s))==count)
assert bpy.ops.frelled.region_conflicts(payload=payload,all_choice='RENAME')=={'FINISHED'}
check('actual_conflict_operator_renumber',len(r.regions(s))==count+len(records))
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('REGION CHECKS PASSED:',len(report))
