"""Asynchronous TAP import lifecycle for catalogue markers."""
from pathlib import Path
import atexit
import json
import time
from uuid import uuid4

import bpy
import numpy as np

from . import query_markers, region_axes
from .process_tree import ProcessTree

ROOT = Path(__file__).resolve().parents[1]
active = None
cleanup_jobs = []


def cleanup_poll():
    for cleanup in list(cleanup_jobs):
        if cleanup['process'].poll() is None:
            if time.monotonic()-cleanup['started']<30: continue
            cleanup['tree'].stop()
        cleanup['tree'].close(); cleanup['log'].close()
        cleanup_jobs.remove(cleanup)
    return .2 if cleanup_jobs else None


def remote_cleanup(job):
    path=job['directory']/'tap-job.json'
    if not path.is_file(): return
    python=Path(bpy.app.binary_path).parent/f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
    log=(job['directory']/'tap-cleanup.log').open('w',encoding='utf-8')
    tree=None
    try:
        tree=ProcessTree(1)
        process=tree.start([str(python),str(Path(__file__).with_name('query_transport.py')),'--cleanup',str(path)],log)
        cleanup_jobs.append(dict(tree=tree,process=process,log=log,started=time.monotonic()))
        if not bpy.app.background and not bpy.app.timers.is_registered(cleanup_poll):
            bpy.app.timers.register(cleanup_poll,first_interval=.2)
    except Exception as exc:
        if tree: tree.close()
        log.close()
        print('FRELLED TAP cleanup could not start:',exc)


def stop_cleanup():
    for cleanup in list(cleanup_jobs):
        try:
            if cleanup['process'].poll() is None: cleanup['tree'].stop()
        finally:
            cleanup['tree'].close(); cleanup['log'].close()
            cleanup_jobs.remove(cleanup)


def release(job):
    tree=job.get('tree')
    if tree:
        try:
            if job['process'].poll() is None: tree.stop()
        finally: tree.close(); job['tree']=None
        remote_cleanup(job)
    if job.get('log'): job['log'].close(); job['log']=None


def cancel(message='Catalogue import cancelled. Previous objects retained.'):
    global active
    job=active; active=None
    if job:
        release(job)
        try: job['scene'].frelled_queries.status=message
        except ReferenceError: pass
    if bpy.app.timers.is_registered(poll): bpy.app.timers.unregister(poll)


atexit.register(stop_cleanup)
atexit.register(cancel)


def start(context, entries, settings, history_links=None):
    global active
    from . import catalogue_queries
    if active or catalogue_queries.active: raise ValueError('Wait for the current catalogue query or cancel it first.')
    if not entries or any(owner is None for owner,_,_ in entries):
        raise ValueError('Select a region to import catalogue markers. Cursor queries cannot create markers.')
    scene=context.scene
    selected=settings.get('object_provider','BOTH')
    if selected not in ('BOTH','NED','SIMBAD'):
        raise ValueError('Choose NED, SIMBAD or both for "Objects catalogue".')
    providers=['NED','SIMBAD'] if selected == 'BOTH' else [selected]
    from . import work_paths
    directory=work_paths.job('query-import')
    source=Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve()
    stat=source.stat()
    request=dict(providers=providers,settings=settings,source=[str(source),stat.st_size,stat.st_mtime_ns],
        entries=[dict(name=owner.name if owner else '3D cursor',field=field,
            allowance=None)
            for owner,_,field in entries])
    (directory/'request.json').write_text(json.dumps(request,allow_nan=False),encoding='utf-8')
    python=Path(bpy.app.binary_path).parent/f'{bpy.app.version[0]}.{bpy.app.version[1]}/python/bin/python.exe'
    log=(directory/'worker.log').open('w',encoding='utf-8'); tree=None
    try:
        tree=ProcessTree(1)
        process=tree.start([str(python),str(Path(__file__).with_name('query_worker.py')),str(directory)],log)
    except Exception:
        if tree: tree.close()
        log.close(); raise
    p=scene.frelled_queries
    appearance=dict(marker=p.marker,marker_size=p.marker_size,text_size=p.text_size,
                    label_position=p.label_position,colour=list(p.colour))
    active=dict(scene=scene,entries=entries,request=request,directory=directory,
        appearance=appearance,process=process,tree=tree,log=log,started=time.monotonic(),
        last_activity=time.monotonic(),progress_stamp=None)
    p.status='Querying catalogue tables...'
    from . import region_history
    region_history.basic_query(scene,[owner.name for owner,_,_ in entries],request['settings'],
        links=history_links,appearance=appearance,source=request['source'])
    if not bpy.app.background: bpy.app.timers.register(poll,first_interval=.1)


def commit(job, results, object_mode=None):
    scene=job['scene']; request=job['request']; source=Path(request['source'][0])
    stat=source.stat()
    if [str(source),stat.st_size,stat.st_mtime_ns] != request['source'] or \
            Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve() != source:
        raise ValueError('Analysis FITS changed during the catalogue query.')
    if len(results) != len(job['entries']): raise ValueError('Incomplete catalogue results.')
    for owner,bounds,_ in job['entries']:
        if owner and (owner.name not in scene.objects or not np.allclose(region_axes.bounds(scene,owner),bounds,rtol=1e-6,atol=1e-4)):
            raise ValueError('A selected region changed during the catalogue query. Run it again.')
    from . import catalogue_queries
    records=catalogue_queries.basic_cache(job,results)
    count=query_markers.commit(scene,job['entries'],results,job['appearance'],object_mode)
    for record in records:
        catalogue_queries.add_session(scene,record,job['entries'][record['entry']][0])
    scene.frelled_queries.status=f'Imported {count} catalogue object(s) into {len(results)} field(s).'


def poll():
    global active
    if active is None: return None
    job=active; scene=job['scene']
    try:
        if job['process'].poll() is None:
            path=job['directory']/'progress.json'
            if path.is_file():
                try:
                    stamp=path.stat().st_mtime_ns
                    message=json.loads(path.read_text(encoding='utf-8'))['status']
                    if stamp!=job.get('progress_stamp'):
                        job['progress_stamp']=stamp; job['last_activity']=time.monotonic()
                    scene.frelled_queries.status=message
                except (OSError,ValueError,KeyError): pass
            if time.monotonic()-job.get('last_activity',job['started'])>240:
                raise ValueError('Catalogue worker stopped reporting progress for four minutes. Run the query again.')
            return .1
        release(job)
        result=json.loads((job['directory']/'result.json').read_text(encoding='utf-8'))
        if 'error' in result: raise ValueError(result['error'])
        job['results']=result['results']
        with bpy.context.temp_override(scene=scene): bpy.ops.frelled.query_commit()
        if job.get('commit_error'): raise ValueError(job['commit_error'])
    except Exception as exc:
        release(job)
        scene.frelled_queries.status='Catalogue objects not updated. '+str(exc)
        print('FRELLED query:',scene.frelled_queries.status)
    active=None
    return None


class FRELLED_OT_query_commit(bpy.types.Operator):
    bl_idname='frelled.query_commit'
    bl_label='Import catalogue objects'
    bl_options={'UNDO','INTERNAL'}

    def execute(self,context):
        if active is None or 'results' not in active: return {'CANCELLED'}
        try: commit(active,active['results'])
        except Exception as exc:
            from . import safety_limits
            if isinstance(exc, safety_limits.ObjectLimit):
                job = active
                if safety_limits.choose(job['scene'], str(exc),
                        lambda mode: commit(job, job['results'], mode), objects=True,
                        cancel=lambda: setattr(job['scene'].frelled_queries, 'status', 'Catalogue import cancelled. Previous objects retained.')):
                    return {'FINISHED'}
            active['commit_error']=str(exc)
            return {'CANCELLED'}
        return {'FINISHED'}


CLASSES=(FRELLED_OT_query_commit,)
