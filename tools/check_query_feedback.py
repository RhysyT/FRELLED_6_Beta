"""Offline native SDSS choice, partial catalogue results and query defaults."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch
from urllib.parse import urlparse
from urllib.request import url2pathname
import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import (queries,query_links,query_import,query_worker,query_catalog,query_markers,
                    survey_sources,survey_mirrors,survey_backups,project_folder,regions,
                    region_axes,navigation,navigation_coordinates,query_footprint,survey_science)

OUT=Path(os.environ['FRELLED_QUERY_OUT'])
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
viewer.register()
scene=bpy.context.scene
checks={}


def check(name,value):
    assert value,name
    checks[name]=True


def run_worker(name,providers,entries,fetch):
    folder=OUT/name; folder.mkdir()
    request=dict(source=identity,settings=settings,providers=providers,
                 entries=[dict(name=label,field=field,allowance=None) for label in entries])
    (folder/'request.json').write_text(json.dumps(request))
    with patch.object(query_catalog,'fetch',side_effect=fetch): query_worker.main(folder)
    return json.loads((folder/'result.json').read_text())


try:
    project_folder.set_directory(scene,str(OUT/'project'),adopt=False)
    for ob in list(scene.objects): bpy.data.objects.remove(ob,do_unlink=True)
    w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']; w.wcs.cunit=['deg','deg','Hz']
    w.wcs.crval=[30,20,1.42e9]; w.wcs.crpix=[7,7,1]; w.wcs.cdelt=[-.01,.01,-1e4]
    header=w.to_header(); header['RESTFRQ']=1.42e9
    source=OUT/'cube.fits'; fits.writeto(source,np.zeros((5,13,13),dtype='float32'),header)
    scene.frelled_analysis.filepath=str(source)
    identity=[str(source),source.stat().st_size,source.stat().st_mtime_ns]
    owner=regions.create(bpy.context,'Query_001','CUBOID',(6.5,2,6.5),np.diag([9,4,9]))
    owner.select_set(True); bpy.context.view_layer.objects.active=owner
    bounds=region_axes.bounds(scene,owner)
    field=query_links.footprint(w.celestial,bounds)
    prepared=query_footprint.prepare(w.celestial,bounds,field,True)
    p=scene.frelled_queries
    p.redshifts_only=False; p.in_range=False; p.import_objects=True
    check('Objects enables Redshifts',p.redshifts_only)
    p.redshifts_only=False
    check('Redshifts can be disabled afterwards',p.import_objects and not p.redshifts_only)
    p.ned=False; p.simbad=False
    check('unrelated query edits preserve override',not p.redshifts_only)
    p.import_objects=False; p.import_objects=True
    check('enabling Objects again restores Redshifts',p.redshifts_only)
    props=bpy.context.window_manager.frelled_survey_mirrors
    check('SDSS default is DR19',props.sdss_release=='19' and survey_sources.sdss_release()==19)
    image_source=survey_backups.SDSS
    settings=dict(ned=False,simbad=False,images=True,image_server='SDSS',redshifts_only=True,in_range=True,
                  ned_mode='MODERN',types=[],object_provider='BOTH')
    for release in survey_sources.SDSS_RELEASES:
        props.sdss_release=str(release)
        check('SDSS setting persists DR'+str(release),survey_sources.image_repository.settings()['sdss_query_release']==release)
        link=query_links.links(field,dict(settings,sdss_release=release))[0]
        page='VisualTools/explore/chartinfo' if release>=17 else 'en/tools/chart/chartinfo.aspx'
        check('SDSS URL DR'+str(release),link['url'].startswith(f'https://skyserver.sdss.org/dr{release}/'+page+'?') and f'DR{release}' in link['label'])
    survey_sources.opening(10)
    check('mirror reset preserves SDSS choice',props.sdss_release=='12')
    check('image retrieval endpoint unchanged',survey_backups.SDSS==image_source and '/dr20/' in image_source)
    props.sdss_release='16'
    p.images=True; p.image_server='SDSS'; p.import_objects=False
    opened=[]
    with patch.object(queries.webbrowser,'open',side_effect=lambda url: opened.append(url) or True):
        check('Basic query executes selected SDSS release',bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'})
    destination=(Path(url2pathname(urlparse(opened[0]).path)).read_text()
                 if len(opened)==1 and opened[0].startswith('file:') else ''.join(opened))
    check('Basic query opens legacy DR16 page','/dr16/en/tools/chart/chartinfo.aspx?' in destination)
    p.images=False; p.import_objects=True
    sky=w.celestial.pixel_to_world(6,6).icrs
    src=navigation.source(scene); z=navigation_coordinates.to_redshift(src,src.evaluate([[6,6,2]])[0,2])
    row=dict(name='Offline galaxy',ra=sky.ra.deg,dec=sky.dec.deg,redshift=z,object_type='G',catalogue_id=1)
    Path(os.environ['FRELLED_QUERY_ROW']).write_text(json.dumps(row))
    def available(provider,*args,**kwargs): return [dict(row,provider=provider)]
    for failed in ('NED','SIMBAD'):
        available_provider='SIMBAD' if failed=='NED' else 'NED'
        def partial(provider,*args,**kwargs):
            if provider==failed: raise ValueError(f'{provider} fixture HTTP 503 after retries')
            return available(provider)
        result=run_worker('partial-'+failed,['NED','SIMBAD'],['Query_001'],partial)
        check(f'{failed} outage preserves other provider',not result.get('error') and result['results'][0][0]['provider']==available_provider)
        check(f'{failed} outage recorded',result['field_status'][0]['failures'][0]['provider']==failed)
        job=dict(request=dict(providers=['NED','SIMBAD']),all_field_status=result['field_status'])
        check(f'{failed} concise panel warning',query_import.partial_warning(job)==f'Warning : {failed} unavailable, showing results from {available_provider} only.')
    result=run_worker('both-ok',['NED','SIMBAD'],['Query_001'],available)
    check('both healthy providers retained',len(result['results'][0])==2 and not query_import.partial_warning(dict(all_field_status=result['field_status'])))
    def down(provider,*args,**kwargs): raise ValueError(provider+' fixture unavailable')
    result=run_worker('both-down',['NED','SIMBAD'],['Query_001'],down)
    check('both unavailable still reported as failure','error' in result and not result['results'][0])
    result=run_worker('one-down',['NED'],['Query_001'],down)
    check('single selected provider unavailable is failure','error' in result)
    def empty(provider,*args,**kwargs):
        if provider=='NED': raise ValueError('NED fixture unavailable')
        return []
    result=run_worker('empty-success',['NED','SIMBAD'],['Query_001'],empty)
    check('empty successful response is not a service failure',not result.get('error') and result['field_status'][0]['succeeded']==['SIMBAD'])
    # Give a completed poll one wholly unavailable field and one usable field.
    failed_owner=regions.create(bpy.context,'Unavailable_002','CUBOID',(6.5,2,6.5),np.diag([9,4,9]))
    entries=[(failed_owner,bounds,prepared),(owner,bounds,prepared)]
    mix_folder=OUT/'mixed'; mix_folder.mkdir()
    failures=[dict(provider=p,error=p+' unavailable') for p in ('NED','SIMBAD')]
    fields=[dict(name=failed_owner.name,succeeded=[],failures=failures),dict(name=owner.name,succeeded=['SIMBAD'],failures=failures[:1])]
    (mix_folder/'result.json').write_text(json.dumps(dict(results=[[],[dict(row,provider='SIMBAD')]],field_status=fields)))
    class Process:
        def poll(self): return 0
    captured=[]
    query_import.active=dict(scene=scene,entries=entries,request=dict(providers=['NED','SIMBAD']),directory=mix_folder,process=Process(),tree=None,log=None)
    with patch.object(query_import,'commit',side_effect=lambda job,rows: captured.append((job,list(rows)))):
        query_import.poll()
    check('fully unavailable fields excluded from commit',len(captured)==1 and captured[0][0]['entries'][0][0]==owner and len(captured[0][1])==1)
    check('mixed field warning is concise','Some catalogue queries failed' in query_import.partial_warning(captured[0][0]))
    bpy.data.objects.remove(failed_owner,do_unlink=True)
    owner.select_set(True); bpy.context.view_layer.objects.active=owner
    # Actual contained worker + native scene/cache commit, without live services.
    original=query_import.runtime_locations.worker_command
    def command(script,*args,**kwargs):
        return original(REPO/'tools/query_feedback_worker.py' if str(script)=='query_worker.py' else script,*args,**kwargs)
    query_import.runtime_locations.worker_command=command
    settings.update(images=False,redshifts_only=True)
    query_import.start(bpy.context,[(owner,bounds,prepared)],settings)
    native_job=query_import.active
    deadline=time.monotonic()+35
    phase=0
except Exception:
    (OUT/'error.txt').write_text(traceback.format_exc()); raise


def tick():
    global phase
    try:
        assert time.monotonic()<deadline,'Catalogue check timeout'
        if phase==0:
            if query_import.active is not None:
                query_import.poll(); return .2
            markers=[ob for coll in query_markers.collections(scene) for ob in coll.objects if ob.get('frelled_query_marker')]
            check('partial service worker imports actual markers',len(markers)==1 and markers[0]['frelled_query_provider']=='SIMBAD')
            check('native panel shows concise outage warning',p.status=='Warning : NED unavailable, showing results from SIMBAD only.')
            caches=list(OUT.rglob('catalogue-*/manifest.json'))
            # Worker diagnostics live beneath work_paths/Jobs, outside project assets.
            if not caches: caches=list(Path(os.environ['FRELLED_WORK_DIR']).rglob('catalogue-*/manifest.json'))
            manifest=json.loads(caches[-1].read_text())
            check('cache identifies actual available provider',manifest['provider']=='SIMBAD' and manifest['providers_succeeded']==['SIMBAD'])
            check('cache preserves failed provider provenance',manifest['providers_requested']==['NED','SIMBAD'] and manifest['provider_failures'][0]['provider']=='NED')
            warning=p.status
            reverse=dict(native_job,directory=OUT/'partial-SIMBAD',process=Process(),tree=None,log=None)
            query_import.active=reverse; query_import.poll()
            markers=[ob for coll in query_markers.collections(scene) for ob in coll.objects if ob.get('frelled_query_marker')]
            check('reverse outage also imports native NED markers',{ob['frelled_query_provider'] for ob in markers}=={'NED','SIMBAD'})
            check('reverse outage panel warning',p.status=='Warning : SIMBAD unavailable, showing results from NED only.')
            failed=dict(native_job,directory=OUT/'both-down',process=Process(),tree=None,log=None)
            query_import.active=failed
            with patch.object(query_import,'commit') as commit: query_import.poll()
            check('both unavailable never commits',not commit.called)
            check('both unavailable retains previous markers',all(ob.name in scene.objects for ob in markers))
            check('both unavailable panel uses short failure','No catalogue service was available.' in p.status and 'fixture' not in p.status)
            p.status=warning
            panels=(survey_mirrors.FRELLED_PT_survey_mirrors,queries.FRELLED_PT_queries)
            for name in dir(bpy.types):
                cls=getattr(bpy.types,name)
                if isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and name.startswith('FRELLED_PT') and getattr(cls,'bl_category','') in {'FITS Management','FITS Analysis'} and cls.is_registered:
                    bpy.utils.unregister_class(cls)
            for cls in panels:
                cls.bl_options=set(); cls.bl_idname=cls.__name__+'_feedback'; bpy.utils.register_class(cls)
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D':
                    area.spaces.active.show_region_ui=True
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Management'
            phase=1; return .6
        if phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'survey-mirrors.png'))
            for area in bpy.context.screen.areas:
                if area.type=='VIEW_3D': next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
            phase=2; return .6
        bpy.ops.screen.screenshot(filepath=str(OUT/'query-warning.png'))
        (OUT/'checks.json').write_text(json.dumps(checks,indent=2))
        bpy.ops.wm.quit_blender(); return None
    except Exception:
        query_import.cancel(); (OUT/'error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender(); return None


bpy.app.timers.register(tick,first_interval=.5)
