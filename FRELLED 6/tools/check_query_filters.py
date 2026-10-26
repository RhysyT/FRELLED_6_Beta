"""Bounded rectangular footprint, adaptive paging and Blender colour checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json
import sys
from unittest.mock import patch

import bpy
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/query-filters')
OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import coordinates, query_catalog, query_footprint, query_links, query_markers

viewer.register();check_setup_project()
scene=bpy.context.scene; scene['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True

w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']
w.wcs.cunit=['deg','deg','Hz']; w.wcs.crval=[359.8,65,1.42e9]
w.wcs.crpix=[50.5,10.5,1]; w.wcs.cdelt=[-.1,.1,1e5]
angle=np.deg2rad(23)
w.wcs.pc=[[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]]
header=w.to_header(); header['RESTFRQ']=1.42e9
path=OUT/'elongated.fits'
fits.writeto(path,np.zeros((3,20,100),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path)
bounds=[[0,0,0],[100,20,3]]
field=query_footprint.prepare(w.celestial,bounds,query_links.footprint(w.celestial,bounds),True)
check('tan_polygon_and_pixel_bounds',len(field['polygon'])==4 and field['pixel_bounds']==[[-.5,-.5],[99.5,19.5]])
check('ra_wrap',min(p[0] for p in field['polygon'])<20 and max(p[0] for p in field['polygon'])>340)
pixels=[(49.5,9.5),(-.5,-.5),(99.5,19.5),(49.5,-2),(49.5,21),(-2,9.5),(101,9.5)]
def row_at(pixel,i=0,name='NGC test',provider='NED'):
    sky=w.celestial.pixel_to_world(*pixel).icrs
    return dict(provider=provider,name=name,ra=float(sky.ra.deg),dec=float(sky.dec.deg),
                object_type='G',redshift=None,catalogue_id=i)
rows=[row_at(point,i) for i,point in enumerate(pixels)]
filtered=query_footprint.filter_rows(rows,field,w.celestial)
check('elongated_rotated_clip_including_edges',[r['catalogue_id'] for r in filtered]==[0,1,2])
centre=SkyCoord(field['ra']*u.deg,field['dec']*u.deg)
check('outside_rows_were_inside_old_cone',all(SkyCoord(row['ra']*u.deg,row['dec']*u.deg).separation(centre).deg<field['radius'] for row in rows[3:5]))
sinw=w.celestial.deepcopy(); sinw.wcs.ctype=['RA---SIN','DEC--SIN']
sinfield=query_footprint.prepare(sinw,bounds,query_links.footprint(sinw,bounds),True)
check('curved_projection_cone_fallback','polygon' not in sinfield and 'pixel_bounds' in sinfield)
sinrows=[]
for i,pixel in enumerate(pixels):
    sky=sinw.pixel_to_world(*pixel).icrs
    sinrows.append(dict(rows[i],ra=sky.ra.deg,dec=sky.dec.deg))
check('curved_projection_exact_clip',[r['catalogue_id'] for r in query_footprint.filter_rows(sinrows,sinfield,sinw)]==[0,1,2])
manual=dict(ra=.1,dec=89,width=10,height=2,radius=5.2)
manual=query_footprint.prepare(w.celestial,None,manual,False)
origin=SkyCoord(.1*u.deg,89*u.deg)
offset=SkyCoord(lon=[0,4.9,0,5.1]*u.deg,lat=[0,.9,1.1,0]*u.deg,frame=origin.skyoffset_frame()).icrs
manualrows=[dict(rows[0],ra=float(ra),dec=float(dec),catalogue_id=i) for i,(ra,dec) in enumerate(zip(offset.ra.deg,offset.dec.deg))]
check('manual_fov_at_pole',[r['catalogue_id'] for r in query_footprint.filter_rows(manualrows,manual)]==[0,1])
for provider in ('NED','SIMBAD'):
    sql=query_catalog.adql(provider,field,dict(exclude_sdss=True,exclude_wise=True),after=25)
    id_column='objid' if provider=='NED' else 'oid'
    name_column='prefname' if provider=='NED' else 'main_id'
    check('polygon_and_survey_sql_'+provider,'POLYGON(' in sql and 'CIRCLE(' not in sql and
          f"{name_column} NOT LIKE 'SDSS%'" in sql and f"{name_column} NOT LIKE 'WISE%'" in sql and
          f'{id_column} > 25' in sql and sql.endswith('ORDER BY '+id_column))

# Over 1,000 retrieved rows can produce a tiny valid import. Full pages of
# rejected rows must not stop pagination or consume the retained allowance.
pages=[[row_at(pixels[3],i) for i in range(1,1001)],
       [row_at(pixels[0],i,name='WISEA J0000') for i in range(1001,2001)],
       [row_at(pixels[0],2001,name='NGC retained'),row_at(pixels[0],2002,name='sdss lowercase')]]
calls=[]
def page(provider,field,settings,after=None):
    calls.append(after)
    return pages[len(calls)-1]
with patch.object(query_catalog,'fetch_page',side_effect=page):
    result=query_catalog.fetch('NED',field,dict(exclude_wise=True,exclude_sdss=True),w.celestial,limit=1)
check('adaptive_2002_raw_one_import',len(result)==1 and result[0]['name']=='NGC retained' and calls==[None,1000,2000])
with patch.object(query_catalog,'PAGE_SIZE',1), patch.object(query_catalog,'fetch_page',side_effect=[[rows[0]],[dict(rows[0],catalogue_id=10)],[]]):
    try: query_catalog.fetch('NED',field,{},w.celestial,limit=1)
    except ValueError as exc: overflow='allowance' in str(exc)
    else: overflow=False
check('overflow_after_filtering',overflow)
with patch.object(query_catalog,'PAGE_SIZE',1), patch.object(query_catalog,'fetch_page',side_effect=[[rows[0]],[rows[0]]]):
    try: query_catalog.fetch('NED',field,{},w.celestial)
    except ValueError as exc: stalled='unordered' in str(exc)
    else: stalled=False
check('stalled_paging_rejected',stalled)
with patch.object(query_catalog,'fetch_page',return_value=[]):
    check('empty_filtered_result',query_catalog.fetch('NED',field,{},w.celestial,limit=0)==[])

bpy.ops.mesh.primitive_cube_add()
owner=bpy.context.object; owner['frelled_region']='CUBOID'
appearance=dict(marker='CIRCLE',colour=[1,0,0],marker_size=3,text_size=2)
# The commit stage clips defensively before counting, even if a worker sends
# unfiltered rows. No Blender object should be constructed for a rejected row.
with patch.object(query_markers,'MAX_OBJECTS_PER_FIELD',3):
    count=query_markers.commit(scene,[(owner,bounds,field)],[rows],appearance)
check('commit_clips_before_cap',count==3 and len(query_markers.targets(scene,[owner]))==1)
query_markers.commit(scene,[(owner,bounds,field)],[[dict(rows[0],provider='SIMBAD')]],dict(appearance,colour=[0,0,1]))
cursor=query_markers.build(scene,None,None,[rows[0]],w.celestial,
    coordinates.Source(str(path),'1.42 GHz','DEFAULT','ICRS'),
    dict(appearance,colour=[1,1,0]))
p=scene.frelled_queries; p.colour=(.2,.4,.8)
owned=query_markers.targets(scene,[owner])
def matches(coll,colour):
    return (np.allclose(coll['frelled_query_colour'],colour) and
            all(np.allclose(mat.diffuse_color,(*colour,1)) and
                all(np.allclose(node.inputs['Color'].default_value,(*colour,1)) for node in mat.node_tree.nodes if node.type=='EMISSION')
                for ob in coll.objects for mat in ob.data.materials))
check('live_colour_all_region_batches',len(owned)==2 and all(matches(c,(.2,.4,.8)) for c in owned))
check('colour_leaves_other_owner',matches(cursor,(1,1,0)))
owner.select_set(False)
p.colour=(.8,.3,.1)
check('live_cursor_colour',matches(cursor,(.8,.3,.1)) and all(matches(c,(.2,.4,.8)) for c in owned))
check_save(filepath=str(OUT/'filters.blend'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_FILTER_CHECKS',len(report))
