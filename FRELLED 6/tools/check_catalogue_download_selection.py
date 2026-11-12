"""Offline first-download column/preset regression in Blender."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from uuid import uuid4
import json, sys
import bpy
from astropy.table import Table
ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('viewer-checks/advanced-catalogues/download-selection')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import catalogue_queries as q, catalogue_results as r, catalogue_services as s, catalogue_worker as w
from viewer.vizier_mirrors import Client
bpy.context.preferences.use_preferences_save=False
viewer.register();check_setup_project();scene=bpy.context.scene;p=scene.frelled_catalogues
checks={}
def check(name,condition):
    checks[name]=bool(condition)
    (OUT/'checks.json').write_text(json.dumps(checks,indent=2))
    assert condition,name
original_fetch=s.fetch;original_builder=s.builder;original_verify=q.verify_source
s.builder=lambda *args:'SELECT fixture'
q.verify_source=lambda *args:None
try:
    for preset,display_mode in [('RC3','all'),('HIPASS','all'),('CUSTOM','subset'),('RC3','none')]:
        p.preset=preset
        info=s.PRESETS.get(preset,dict(provider='VIZIER',table='fixture',mapping={}))
        p.provider=info['provider'];p.table_name=info['table']
        # More columns than the legacy six-column default, plus valid preset mappings.
        names=list(dict.fromkeys([info['mapping'].get(k) for k in q.ROLE_FIELDS if info['mapping'].get(k)]+['extra_'+str(i) for i in range(12)]))
        table=Table({name:[1.,2.] for name in names})
        q.set_columns(p,r.columns(table));q.set_mapping(p,info['mapping'])
        p.retrieve_all=True;p.display_all=True
        if display_mode!='all':
            p.display_all=False
            if display_mode=='subset': p.columns[-1].display=True
        expected=[c.name for c in p.columns if c.display]
        spec=q.specification(bpy.context)
        folder=OUT/('download-'+uuid4().hex);folder.mkdir()
        def fetch(provider,sql,path,*args,**kwargs):
            r.save_table(table,path);return table
        s.fetch=fetch
        request=dict(action='DOWNLOAD',spec=spec,source=None,entries=[dict(name='3D cursor',field={})])
        # Availability/failover has separate transport checks. Keep this column-selection fixture offline.
        client=Client();client.tap_available=True
        answer=w.download(folder,request,client)
        q.complete(dict(scene=scene,request=request,entries=[(None,None,{})],refresh=True),answer)
        prefix=preset+'_'+display_mode
        check(prefix+'_first_download_display',[c.name for c in p.columns if c.display]==expected)
        check(prefix+'_first_download_preset',p.preset==preset)
        check(prefix+'_retrieved_columns',all(c.retrieve for c in p.columns))
        check(prefix+'_evaluation_display',q.session_settings(p)['display']==expected)
        columns,_,pages=q.result_column_layout(p)
        check(prefix+'_preview_columns',[c.name for c in columns]==expected)
        check(prefix+'_preview_pages_cover_columns',[i for start,end in pages for i in range(start,end)]==list(range(len(expected))))
        session=q.selected_session(p)
        p.preset='CUSTOM';p.display_all=False
        q.load_session(p,session)
        check(prefix+'_reload_display',[c.name for c in p.columns if c.display]==expected)
        check(prefix+'_reload_preset',p.preset==preset)
    manifest_path=Path(session.manifest);manifest=json.loads(manifest_path.read_text())
    manifest.pop('display',None);manifest.pop('preset',None);r.write_json(manifest_path,manifest)
    q.load_session(p,session)
    check('old_cache_default_columns',len([c for c in p.columns if c.display])==6)
    check('old_cache_custom_fallback',p.preset=='CUSTOM')
    manifest['preset']='RC3';manifest['table']='different';r.write_json(manifest_path,manifest)
    q.load_session(p,session)
    check('mismatched_preset_rejected',p.preset=='CUSTOM')
finally:
    s.fetch=original_fetch;s.builder=original_builder;q.verify_source=original_verify
    q.cancel()
print('DOWNLOAD_SELECTION',len(checks),'checks passed')

