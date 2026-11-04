"""Bounded offline TAP/Blender marker checks; no catalogue network requests."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from astropy.io import fits
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/query-import')
OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False

import viewer
from viewer import query_catalog, query_markers, navigation, navigation_coordinates, coordinates, regions

report={}
def check(name,condition):
    assert condition,name
    report[name]=True


viewer.register();check_setup_project()
scene=bpy.context.scene; scene['frelled_viewer']=True
w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']
w.wcs.cunit=['deg','deg','Hz']; w.wcs.crval=[23.4621,30.66,1.42e9]
w.wcs.crpix=[20.5,16.5,1]; w.wcs.cdelt=[-1/3600,1/3600,1e5]
header=w.to_header(); header['RESTFRQ']=1.42e9
path=OUT/'small.fits'
fits.writeto(path,np.zeros((3,32,40),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path)
scene.cursor.location=navigation.to_world(scene,[20,16,1])
field=dict(ra=23.4621,dec=30.66,radius=.02,redshift_range=[-.001,.001])
settings=dict(types=['NED:G','SIMBAD:G'],redshifts_only=True,in_range=True)
ned=query_catalog.adql('NED',field,settings)
simbad=query_catalog.adql('SIMBAD',field,settings)
check('ned_primary_type_and_range',"prefphytype IN ('G')" in ned and 'z >= -0.001' in ned and 'z <= 0.001' in ned)
check('simbad_primary_subtypes',"'Sy2'" in simbad and "'QSO'" not in simbad and 'rvz_redshift' in simbad)
check('foreign_only_is_unfiltered',query_catalog.type_codes('NED',['SIMBAD:PN']) is None)
ned_csv=b'prefname,ra,dec,prefphytype,z\r\n"M33",23.4621,30.66,"G",-0.0006\r\n'
simbad_csv=b'main_id,ra,dec,otype,rvz_redshift\r\n"M33",23.4621,30.66,"G",\r\n'
rows=query_catalog.parse('NED',ned_csv)+query_catalog.parse('SIMBAD',simbad_csv)
check('parsed_provenance_and_unknown_z',len(rows)==2 and rows[0]['redshift']==-.0006 and rows[1]['redshift'] is None)
check('large_tap_cone',"5.0000000000" in query_catalog.adql('NED',dict(field,radius=5),settings))
sky=w.celestial.pixel_to_world(20,16).icrs
for row in rows: row['ra']=sky.ra.deg; row['dec']=sky.dec.deg
source=coordinates.Source(str(path),scene.frelled_analysis.rest_frequency,'DEFAULT','ICRS')
z=navigation_coordinates.to_redshift(source,source.evaluate([[20,16,1]])[0,2])
rows[0]['redshift']=z
appearance=dict(marker='CIRCLE',colour=[1,.8,.15],marker_size=3,text_size=2)
try:
    query_markers.commit(scene,[(None,None,field)],[rows],appearance)
except ValueError:
    check('cursor_marker_import_rejected',True)
else:
    raise AssertionError('Cursor marker import must require a region')
owner=regions.create(bpy.context,'Catalogue_001','CUBOID',(20,1,16),np.diag((40,3,32)))
count=query_markers.commit(scene,[(owner,[[0,0,0],[40,32,3]],field)],[rows],appearance)
coll=query_markers.collections(scene)[0]
markers=[ob for ob in coll.objects if ob.get('frelled_query_marker')]
labels=[ob for ob in coll.objects if ob.get('frelled_query_label')]
check('two_catalogue_objects',count==2 and len(markers)==2 and len(labels)==2 and
      {ob['frelled_query_provider'] for ob in markers}=={'NED','SIMBAD'})
check('sky_and_spectral_pixels',all(np.allclose(ob['frelled_query_pixels'],[20,16,1],atol=1e-5) for ob in markers))
check('plain_names_and_z_metadata',any(not ob['frelled_query_redshift_known'] for ob in markers) and
      all(ob.data.body=='M33' for ob in labels) and
      {ob['frelled_query_provider'] for ob in markers}=={'NED','SIMBAD'})
coll['frelled_query_version']=1
labels[0].data.body='NED: M33'; labels[1].data.body='SIMBAD: M33'
query_markers.update(scene,coll)
check('saved_prefix_migration',all(ob.data.body=='M33' for ob in labels) and
      coll['frelled_query_version']==2)
p=scene.frelled_queries
p.marker_size=4; p.text_size=3
check('live_sizes',all(abs(ob.scale.x-4)<1e-6 for ob in markers) and
      all(abs(ob.data.size-3)<1e-6 for ob in labels))
for position,axis,sign,x_align,y_align in (
        ('ABOVE','z',1,'CENTER','BOTTOM'),('RIGHT','x',1,'LEFT','CENTER'),
        ('BELOW','z',-1,'CENTER','TOP'),('LEFT','x',-1,'RIGHT','CENTER')):
    p.label_position=position
    label=labels[0]; marker=markers[0]
    bpy.context.view_layer.update()
    extent=np.array([list(label.matrix_world @ Vector(corner)) for corner in label.bound_box])
    centred_axis=2 if axis=='x' else 0
    check('label_visible_centre_'+position,
          abs((extent[:,centred_axis].min()+extent[:,centred_axis].max())/2-
              marker.location[centred_axis])<.15*p.text_size)
    diff=getattr(label.location,axis)-getattr(marker.location,axis)
    other='x' if axis=='z' else 'z'
    check('label_position_'+position,sign*diff>2 and
          abs(getattr(label.location,other)-getattr(marker.location,other))<1e-6 and
          label.data.align_x==x_align and label.data.align_y==y_align)
query_markers.action(bpy.context,'LABELS')
check('label_visibility',all(ob.hide_get() for ob in labels) and all(not ob.hide_get() for ob in markers))
query_markers.action(bpy.context,'MARKERS')
check('marker_visibility',all(ob.hide_get() for ob in markers) and all(ob.hide_get() for ob in labels))
query_markers.action(bpy.context,'MARKERS')
check('marker_restore',all(not ob.hide_get() for ob in markers))
query_markers.action(bpy.context,'LABELS')
query_markers.action(bpy.context,'MARKERS')
check('independent_visibility',all(ob.hide_get() for ob in markers) and all(not ob.hide_get() for ob in labels))
query_markers.action(bpy.context,'MARKERS')
scene.frelled.spectral_stretch=2
check('spectral_stretch',all(abs(ob.location.y-2)<1e-5 for ob in markers))
before=[tuple(ob.location) for ob in markers]
scene['frelled_projection']='XZ'; query_markers.sync_projection(scene)
check('projection_offsets',all(abs(ob.location.y-point[1]-1)<1e-5 and
      abs(ob.location.z-point[2]+.5)<1e-5 for ob,point in zip(markers,before)))
scene['frelled_projection']='XY'; query_markers.sync_projection(scene)
query_markers.action(bpy.context,'DELETE')
check('delete',not query_markers.collections(scene))
bpy.ops.mesh.primitive_cube_add()
owner=bpy.context.object; owner['frelled_region']='CUBOID'
bounds=[[5,5,0],[35,25,4]]
for shape in ('SPHERE','CUBE','BOX','CIRCLE'):
    appearance['marker']=shape
    count=query_markers.commit(scene,[(owner,bounds,field)],[[rows[1]]],appearance)
    coll=query_markers.collections(scene)[-1]
    marker=next(ob for ob in coll.objects if ob.get('frelled_query_marker'))
    check('shape_'+shape,count==1 and coll['frelled_query_shape']==shape and marker.data is not None)
    if shape == 'BOX': check('box_has_twelve_edges',len(marker.data.splines)==12)
    check('unknown_redshift_midpoint_'+shape,abs(marker['frelled_query_pixels'][2]-1.5)<1e-8)
check('additive_batches',len(query_markers.collections(scene))==4)
p.marker_size=6; p.text_size=4; p.label_position='ABOVE'
check('live_region_appearance',all(abs(ob.scale.x-6)<1e-6 for coll in query_markers.collections(scene)
      for ob in coll.objects if ob.get('frelled_query_marker')) and
      all(abs(ob.data.size-4)<1e-6 and ob.data.align_y=='BOTTOM'
      for coll in query_markers.collections(scene) for ob in coll.objects if ob.get('frelled_query_label')))
original_limit=bpy.context.scene.frelled_safety.marker_objects
bpy.context.scene.frelled_safety.marker_objects=4
try:
    try: query_markers.commit(scene,[(owner,bounds,field)],[[rows[1]]],appearance)
    except ValueError: pass
    else: raise AssertionError('Cumulative object limit was ignored')
    check('cumulative_limit_retains_batches',len(query_markers.collections(scene))==4)
finally:
    bpy.context.scene.frelled_safety.marker_objects=original_limit
deleted=query_markers.action(bpy.context,'DELETE')
check('delete_all_batches',deleted==4 and not query_markers.collections(scene))
query_markers.commit(scene,[(owner,bounds,field)],[[rows[1]]],appearance)
query_markers.remove_owner(owner)
check('owner_cleanup',not query_markers.collections(scene))
bpy.ops.mesh.primitive_cube_add()
orphan_owner=bpy.context.object; orphan_owner['frelled_region']='CUBOID'
query_markers.commit(scene,[(orphan_owner,bounds,field)],[[rows[1]]],appearance)
orphan_coll=query_markers.collections(scene)[0]
bpy.data.objects.remove(orphan_owner,do_unlink=True)
query_markers.sync_orphans(scene)
check('native_owner_orphan_hidden',all(ob.hide_get() for ob in orphan_coll.objects))
query_markers.remove(orphan_coll)
bpy.ops.mesh.primitive_cube_add()
rollback_owner=bpy.context.object; rollback_owner['frelled_region']='CUBOID'
query_markers.commit(scene,[(rollback_owner,bounds,field)],[[rows[1]]],appearance)
previous=query_markers.collections(scene)[0]
bad=dict(rows[1],ra=float('nan'))
try: query_markers.commit(scene,[(rollback_owner,bounds,field)],[[bad]],appearance)
except ValueError: pass
else: raise AssertionError('Invalid position was accepted')
check('failed_replacement_retains_previous',query_markers.collections(scene)==[previous] and len(previous.objects)==2)
query_markers.remove_owner(rollback_owner)
(OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_IMPORT_CHECKS',len(report))
