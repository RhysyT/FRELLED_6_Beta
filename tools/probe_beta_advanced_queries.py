"""Small live metadata and NED UWS diagnostic, with a ten-wait ceiling."""
import json
import os
from pathlib import Path
import sys
import types

REPO = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import catalogue_services as services, catalogue_results as results, work_paths

os.environ['FRELLED_WORK_DIR'] = str(REPO.parent/'Beta Release Testing/OS1')
OUT = work_paths.job('adv-live')
report = {}
for provider in (('SIMBAD',) if '--simbad-only' in sys.argv else ('SIMBAD', 'NED')):
    folder = OUT/provider; folder.mkdir()
    try:
        preset = services.PRESETS[provider]
        metadata = services.discover(provider, folder, table_name=preset['table'])
        report[provider] = metadata
        roles = preset['mapping']
        print(provider, 'mapping metadata', [c for c in metadata['columns'] if c['name'] in roles.values()], flush=True)
        if provider == 'NED':
            waits = []
            def status(message):
                print(message, flush=True)
                if 'Waiting for' in message:
                    waits.append(message)
                    if len(waits) >= 10: raise TimeoutError('Diagnostic stopped after ten service waits.')
            table = services.fetch(provider, 'SELECT TOP 1 objid,ra,dec FROM objdir WHERE '+
                "CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',23.4621,30.6599,0.001))=1",
                folder/'sample.vot', row_limit=2, byte_limit=1048576, status=status)
            report[provider]['sample_rows'] = len(table)
        else:
            selected={roles[k] for k in ('ra','dec','name','id','type','spectral')}
            spec=dict(provider=provider,table=preset['table'],mapping=roles,columns=metadata['columns'],
                      retrieve=list(selected),remote_conditions=dict(column='rvz_redshift',op='KNOWN'))
            field=dict(ra=23.4621,dec=30.6599,radius=.001)
            adql=services.builder(spec,field)
            table=services.fetch(provider,adql,folder/'sample.vot',row_limit=100,byte_limit=1048576,
                                 asynchronous_query=False)
            report[provider]['sample_rows']=len(table)
            report[provider]['sample_adql']=adql
            print(provider,'preset query passed:',len(table),'rows',flush=True)
            table=services.fetch(provider,adql,folder/'sample-async.vot',row_limit=100,byte_limit=1048576,
                                 status=lambda message:print(message,flush=True))
            report[provider]['sample_async_rows']=len(table)
            print(provider,'advanced asynchronous preset passed:',len(table),'rows',flush=True)
    except Exception as exc:
        report.setdefault(provider, {})['error'] = str(exc)
        print(provider, type(exc).__name__, str(exc), flush=True)
(OUT/'report.json').write_text(json.dumps(report, indent=2)+'\n')
print('ADVANCED_PROBE', OUT, flush=True)
