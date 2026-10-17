"""Bounded end-to-end background TAP import around NGC 4698."""
from pathlib import Path
import json
import sys
import time

import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/query-import'
OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import query_import, query_markers, queries

viewer.register()
scene=bpy.context.scene; scene['frelled_viewer']=True
w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']
w.wcs.cunit=['deg','deg','Hz']; w.wcs.crval=[192.099625,8.4874083,1.42e9/1.00337]
w.wcs.crpix=[20.5,16.5,2]; w.wcs.cdelt=[-1/3600,1/3600,1e5]
header=w.to_header(); header['RESTFRQ']=1.42e9
path=OUT/'ngc4698.fits'
fits.writeto(path,np.zeros((3,32,40),dtype='f4'),header,overwrite=True)
scene.frelled_analysis.filepath=str(path)
field=dict(ra=192.099625,dec=8.4874083,radius=.025,redshift_range=[.0033,.00345])
settings=dict(ned=True,simbad=True,types=['GROUPS:GALAXIES'],
              redshifts_only=True,in_range=True)
query_import.start(bpy.context,[(None,None,field)],settings)
deadline=time.monotonic()+100
while query_import.active and time.monotonic()<deadline:
    time.sleep(.1)
    query_import.poll()
assert query_import.active is None,'worker timed out'
assert 'Imported 2' in scene.frelled_queries.status,scene.frelled_queries.status
coll=query_markers.collections(scene)
markers=[ob for c in coll for ob in c.objects if ob.get('frelled_query_marker')]
assert len(coll)==1 and len(markers)==2
assert {ob['frelled_query_provider'] for ob in markers}=={'NED','SIMBAD'}
print('PIXELS',[(ob.name,list(ob['frelled_query_pixels'])) for ob in markers])
assert all(abs(ob['frelled_query_pixels'][0]-19.5)<20 for ob in markers)
assert all(abs(ob['frelled_query_pixels'][1]-15.5)<1 for ob in markers)
assert all(abs(ob['frelled_query_pixels'][2]-1)<1 for ob in markers)
assert abs(markers[0]['frelled_query_pixels'][0]-markers[1]['frelled_query_pixels'][0])<.2
saved=OUT/'ngc4698-import.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(saved))
opened=[]
queries.webbrowser.open=lambda url: opened.append(url) or True
bpy.ops.mesh.primitive_cube_add(location=(34.5,1,15.5))
owner=bpy.context.object; owner.name='NGC 4698 test region'; owner.scale=(18,1.2,18)
owner['frelled_region']='CUBOID'
p=scene.frelled_queries; p.ned=p.simbad=p.images=False; p.import_objects=True
p.redshifts_only=True; p.in_range=True; p.fov=3
item=p.types.add(); item.key='GROUPS:GALAXIES'; item.label='Galaxies and parts'
p.object_provider='NED'; p.colour=(1,0,0)
for provider,colour in (('NED',(1,0,0)),('SIMBAD',(0,0,1))):
    p.object_provider=provider; p.colour=colour
    assert bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'}
    deadline=time.monotonic()+100
    while query_import.active and time.monotonic()<deadline:
        time.sleep(.1)
        query_import.poll()
    assert query_import.active is None,'operator worker timed out'
    assert 'Imported ' in p.status,p.status
owned=[c for c in query_markers.collections(scene) if c.get('frelled_query_region')==owner]
owned_markers=[o for c in owned for o in c.objects if o.get('frelled_query_marker')]
assert len(owned)==2 and len(owned_markers)>=2
assert {o['frelled_query_provider'] for o in owned_markers if '4698' in o['frelled_query_name']}=={'NED','SIMBAD'}
assert all(tuple(c['frelled_query_colour'])==(0,0,1) for c in owned)
assert all(not o.data.body.startswith(('NED:','SIMBAD:')) for c in owned for o in c.objects if o.get('frelled_query_label'))
assert not opened
saved_region=OUT/'ngc4698-additive.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(saved_region))
report=dict(status=scene.frelled_queries.status,providers=sorted(ob['frelled_query_provider'] for ob in markers),
            pixels=[list(ob['frelled_query_pixels']) for ob in markers],blend=str(saved),
            additive_blend=str(saved_region),region_operator='two additive objects-only runs passed')
(OUT/'end-to-end.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_IMPORT_END_TO_END',json.dumps(report))
