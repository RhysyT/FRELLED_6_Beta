"""Contained external catalogue worker. Never imports bpy or changes a scene."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import types
from uuid import uuid4

if __package__ in (None,''):
    package=types.ModuleType('viewer'); package.__path__=[str(Path(__file__).parent)]
    sys.modules['viewer']=package; __package__='viewer'
import numpy as np
from . import catalogue_results as results, catalogue_services as services, catalogue_html
from . import query_footprint, survey_science, simbad_service

def status(directory,message):
    results.write_json(directory/'progress.json',dict(status=message))

def state(directory,job):
    path=directory/'tap-job.json'
    if job: results.write_json(path,job)
    else: path.unlink(missing_ok=True)

def download(directory,request,mirror_client=None):
    spec=request['spec']; datasets=[]
    for number,entry in enumerate(request['entries']):
        folder=directory/('result-'+str(number)); folder.mkdir()
        result_id=uuid4().hex
        adql=spec['adql'] if spec.get('expert') else services.builder(spec,entry['field'])
        def tap():
            # Match the basic NED route for small, spatially bounded object
            # queries. Expert/large queries keep the asynchronous service.
            small_ned=(spec['provider']=='NED' and not spec.get('expert') and
                       spec['table'].split('.')[-1]=='objdir' and
                       spec['mapping'].get('ra') and spec['mapping'].get('dec') and entry['field']['radius']<1)
            return services.fetch(spec['provider'],adql,folder/'table.vot',spec['row_limit'],spec['byte_limit'],
                status=lambda m:status(directory,entry['name']+': '+m),job_state=lambda job:state(directory,job),
                asynchronous_query=not small_ned)
        if spec['provider']=='VIZIER':
            from .vizier_mirrors import Client
            if mirror_client is None: mirror_client=Client(status=lambda m:status(directory,m))
            table=mirror_client.fetch(spec,entry['field'],folder/'table.vot',tap)
        else: table=tap()
        metadata=results.columns(table)
        simbad_root=simbad_service.current() if spec['provider']=='SIMBAD' else None
        mapping=services.validate_mapping(spec['mapping'],metadata)
        manifest=dict(version=results.VERSION,id=result_id,provider=spec['provider'],table=spec['table'],
            adql=adql,complete=True,count=len(table),columns=metadata,mapping=mapping,
            preset=spec.get('preset','CUSTOM'),display=spec.get('display'),
            mapping_confirmed=all(mapping.get(k) for k in ('ra','dec')),
            expert=spec.get('expert',False),retrieval_budgets=dict(rows=spec['row_limit'],bytes=spec['byte_limit']),
            remote_conditions=spec['remote_conditions'],rules=spec['rules'],
            source=request.get('source'),field=entry['field'],bounds=entry.get('bounds'),
            owner=entry['name'],completed_utc=datetime.now(timezone.utc).isoformat(),
            links=[dict(label=services.service(spec['provider'])['label'],url=services.service(spec['provider'])['web']),
                   dict(label='Catalogue documentation',url=services.catalogue_url(spec['provider'],spec['table']))])
        if simbad_root:
            manifest['simbad_root']=simbad_root
            for link in manifest['links']:
                link['url']=simbad_service.route(link['url'],simbad_root)
            manifest['links'][1]['url']=services.catalogue_url(spec['provider'],spec['table'],simbad_root)
        if spec['provider']=='VIZIER':
            manifest.update(vizier_root=mirror_client.root,protocol=mirror_client.protocol)
            manifest['links'][0]['url']=mirror_client.root
            manifest['links'][1]['url']=services.catalogue_url('VIZIER',spec['table'],vizier_root=mirror_client.root)
            if mirror_client.protocol=='ASU':
                manifest['retrieval_note']='VizieR ASU mirror. Complete candidate field checked against budgets before local PRE filtering. ADQL below describes the builder intent and was not sent to this mirror.'
        results.write_json(folder/'manifest.json',manifest)
        datasets.append(dict(manifest=str(folder/'manifest.json'),id=result_id,entry=number))
    return dict(datasets=datasets)

def evaluate(directory,request):
    pending=[]; candidates={}; mapped={}
    for entry in request['sessions']:
        path=Path(entry['manifest']); manifest=json.loads(path.read_text(encoding='utf-8'))
        if manifest.get('version')!=results.VERSION or not manifest.get('complete'):
            raise ValueError('Unsupported or incomplete cached result.')
        table=results.load_table(path.with_name('table.vot'))
        settings=entry['settings']; mask=results.evaluate(table,settings['post_conditions'])
        rows=None; mapping=settings['mapping']
        if all(mapping.get(k) for k in ('ra','dec')):
            rows=results.mapped_rows(table,mapping,manifest['provider'],manifest['id'])
            valid=[r for r in rows if r['ra'] is not None and r['dec'] is not None]
            source=manifest.get('source')
            wcs=survey_science.celestial(source[0])[0] if source and 'pixel_bounds' in manifest['field'] else None
            clipped=query_footprint.filter_rows(valid,manifest['field'],wcs)
            indices={r['row_index'] for r in clipped}
            mask &= np.array([i in indices for i in range(len(table))], dtype=bool)
            rows=[r for r in rows if mask[r['row_index']]]
            for row in rows: row['owner_key']=entry['owner_key']
            candidates.setdefault(entry['owner_key'],[]).extend(rows)
            mapped[manifest['id']]=rows
        matches=np.flatnonzero(mask).tolist()
        pending.append((entry,manifest,table,matches,rows))
    for row in request.get('existing',[]):
        owner=row['owner_key']
        if row.get('ra') is None and row.get('pixels') is not None:
            sky=survey_science.celestial(request['source'][0])[0].pixel_to_world(*row['pixels'][:2]).icrs
            row['ra']=float(sky.ra.deg); row['dec']=float(sky.dec.deg)
        if row.get('ra') is not None and row.get('dec') is not None: candidates.setdefault(owner,[]).append(row)
    suppression=request.get('suppression',{})
    hidden={}
    if suppression.get('enabled'):
        for rows in candidates.values():
            hidden.update(results.suppress(rows,suppression['angular'],suppression['speed'],suppression['prefixes'],
                                           major_only=suppression.get('major_only',False),
                                           preferred=suppression.get('preference')=='MAJOR_REDSHIFT_RANDOM'))
    reports=[]
    for entry,manifest,table,matches,rows in pending:
        settings=entry['settings']; row_hidden={}
        for r in rows or []:
            if r['row_key'] in hidden: row_hidden[str(r['row_index'])]=hidden[r['row_key']]
        table_visible=list(matches)
        sort=settings.get('sort')
        if sort:
            if sort not in table.colnames: raise ValueError('Sort column was not retrieved.')
            def key(i):
                value=results.scalar(table[sort][i])
                return (value is None,value if isinstance(value,(int,float,str)) else str(value))
            table_visible.sort(key=key,reverse=settings.get('descending',False))
        visible=[i for i in table_visible if str(i) not in row_hidden]
        view=dict(version=results.VERSION,id=manifest['id'],matched=matches,visible=visible,hidden=row_hidden,
            table_visible=table_visible,settings=dict(settings,suppression=suppression))
        view_path=directory/(manifest['id']+'-view.json'); results.write_json(view_path,view)
        display=settings['display']
        preview=results.preview(table,table_visible,display[:6],settings.get('page',0),detail=settings.get('detail'))
        for item in preview['rows']:
            item['suppression']=row_hidden.get(str(item['index']))
        if settings.get('detail') is not None:
            preview['detail_suppression']=row_hidden.get(str(settings['detail']))
        visible_set=set(visible)
        normalized=[r for r in rows or [] if r['row_index'] in visible_set]
        report=dict(id=manifest['id'],view=str(view_path),preview=preview,count=len(table),matched=len(matches),
            visible=len(visible),suppressed=len(row_hidden),mapping_confirmed=rows is not None,
            mapping=settings['mapping'],marker_rows=normalized,settings=settings)
        if request.get('html') and manifest['id']==request.get('active_id'):
            report['html']=catalogue_html.snapshot(Path(entry['manifest']).parent/'html'/directory.name,table,manifest,view,display,request.get('html_display'))
        reports.append(report)
    return dict(reports=reports,existing_hidden={r['row_key']:hidden[r['row_key']] for r in request.get('existing',[]) if r['row_key'] in hidden},
                suppression=suppression)

def main(directory):
    directory=Path(directory); request=json.loads((directory/'request.json').read_text(encoding='utf-8'))
    action=request['action']
    from .vizier_mirrors import Client
    client=Client(request.get('catalogue_sources'),status=lambda m:status(directory,m))
    try:
        if action=='DISCOVER':
            answer=services.discover(request['provider'],directory,request.get('search',''),request.get('table',''),
                                     status=lambda m:status(directory,m),mirror_client=client)
        elif action=='DOWNLOAD':
            from .query_transport import waiting_limit
            with waiting_limit(request.get('catalogue_retries',10)):
                answer=download(directory,request,client)
        elif action=='EVALUATE': answer=evaluate(directory,request)
        else: raise ValueError('Unknown catalogue worker action.')
    finally:
        results.write_json(directory/'sources.json',dict(failed_sources=sorted(client.failed)))
    results.write_json(directory/'result.json',answer)

if __name__=='__main__':
    if '--contained' in sys.argv and not wait_for_start(): sys.exit(2)
    if '--cleanup' in sys.argv:
        path=Path(sys.argv[sys.argv.index('--cleanup')+1]); job=json.loads(path.read_text(encoding='utf-8'))
        services.cleanup(job['url'],job['provider']); path.unlink(missing_ok=True)
    else:
        try: main(sys.argv[1])
        except Exception as exc:
            results.write_json(Path(sys.argv[1])/'result.json',dict(error=str(exc)))
            raise

