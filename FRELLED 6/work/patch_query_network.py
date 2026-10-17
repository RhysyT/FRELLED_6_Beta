from pathlib import Path
root=Path('FRELLED 6/viewer')
def replace(path,old,new):
    source=path.read_text(encoding='utf-8-sig')
    if old not in source: raise RuntimeError('Missing edit block: '+str(path))
    path.write_text(source.replace(old,new,1),encoding='utf-8')
p=root/'query_catalog.py'
replace(p,'from urllib.request import Request, urlopen\n','')
replace(p,'from . import query_footprint, query_types, simbad_types','from . import query_footprint, query_transport, query_types, simbad_types')
replace(p,"""def fetch_page(provider, field, settings, after=None):
    request = Request(ENDPOINTS[provider], data=urlencode(dict(REQUEST='doQuery', LANG='ADQL',
        FORMAT='csv', MAXREC=PAGE_SIZE+1, QUERY=adql(provider, field, settings, after))).encode('utf-8'),
        headers={'User-Agent': 'FRELLED/6', 'Content-Type': 'application/x-www-form-urlencoded'})
    with urlopen(request, timeout=60) as response:
        body = response.read(8*1024*1024+1)
    return parse(provider, body)
""","""def fetch_page(provider, field, settings, after=None, status=None, job_state=None):
    parameters=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=PAGE_SIZE+1,
                    QUERY=adql(provider,field,settings,after))
    if provider=='NED' and field['radius']>=1:
        body=query_transport.async_ned(parameters,status,job_state)
    else:
        body,_=query_transport.request(ENDPOINTS[provider],data=urlencode(parameters).encode(),status=status)
    return parse(provider, body)
""")
replace(p,'def fetch(provider, field, settings, sky_wcs=None, limit=LIMIT, progress=None):','def fetch(provider, field, settings, sky_wcs=None, limit=LIMIT, progress=None,status=None,job_state=None):')
replace(p,'        page = fetch_page(provider,field,settings,after)',"""        page_number=retrieved//PAGE_SIZE+1
        def page_status(message):
            status(f'{provider}, page {page_number} ({len(result)} retained): {message}')
        if status: page_status('Requesting catalogue page...')
        options=dict(status=page_status if status else None,job_state=job_state) if status or job_state else {}
        page = fetch_page(provider,field,settings,after,**options)""")
replace(root/'query_transport.py',"    if isinstance(exc,ssl.SSLCertVerificationError): return False", "    if isinstance(exc,ssl.SSLCertVerificationError): return False\n    if isinstance(exc,ssl.SSLEOFError): return True")
p=root/'query_worker.py'
replace(p,'    results = []','''    results = []
    def status(message):
        temporary=directory/'progress.tmp'
        temporary.write_text(json.dumps({'status':message}),encoding='utf-8')
        temporary.replace(directory/'progress.json')
    def job_state(url):
        path=directory/'tap-job.json'
        if url:
            temporary=directory/'tap-job.tmp'
            temporary.write_text(json.dumps({'url':url}),encoding='utf-8')
            temporary.replace(path)
        else: path.unlink(missing_ok=True)''')
replace(p,"""            (directory/'progress.json').write_text(json.dumps({'status':
                f'Querying {provider} for {entry["name"]}...'}), encoding='utf-8')
            def progress(retrieved,accepted):
                (directory/'progress.json').write_text(json.dumps({'status':
                    f'{provider} for {entry["name"]}: {retrieved} retrieved, {accepted} inside filters.'}),encoding='utf-8')
            rows.extend(query_catalog.fetch(provider, entry['field'], request['settings'], sky_wcs,
                limit=entry.get('allowance',query_catalog.LIMIT)-len(rows),progress=progress))""","""            status(f'Querying {provider} for {entry["name"]}...')
            def progress(retrieved,accepted):
                status(f'{provider} for {entry["name"]}: {retrieved} retrieved, {accepted} retained from completed pages.')
            rows.extend(query_catalog.fetch(provider, entry['field'], request['settings'], sky_wcs,
                limit=entry.get('allowance',query_catalog.LIMIT)-len(rows),progress=progress,
                status=status,job_state=job_state))""")
p=root/'query_import.py'
replace(p,'active = None\n','active = None\ncleanup_jobs = []\n')
replace(p,"""def release(job):
    tree=job.get('tree')
    if tree:
        try:
            if job['process'].poll() is None: tree.stop()
        finally: tree.close(); job['tree']=None
    if job.get('log'): job['log'].close(); job['log']=None
""","""def cleanup_poll():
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
""")
replace(p,'atexit.register(cancel)','atexit.register(stop_cleanup)\natexit.register(cancel)')
replace(p,"appearance=appearance,process=process,tree=tree,log=log,started=time.monotonic())","appearance=appearance,process=process,tree=tree,log=log,started=time.monotonic(),\n        last_activity=time.monotonic(),progress_stamp=None)")
replace(p,"""        if time.monotonic()-job['started'] > max(240,120*len(job['entries'])*len(job['request']['providers'])):
            raise ValueError('Catalogue query timed out.')
        if job['process'].poll() is None:
            path=job['directory']/'progress.json'
            if path.is_file():
                try: scene.frelled_queries.status=json.loads(path.read_text(encoding='utf-8'))['status']
                except (OSError,ValueError,KeyError): pass
            return .1""","""        if job['process'].poll() is None:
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
            return .1""")
print('Updated catalogue, worker, transport and lifecycle sources.')
