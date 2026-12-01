"""External TAP coordinator; never imports Blender or edits the scene."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
from pathlib import Path
import json
import sys
import types
import traceback

if __package__ in (None, ''):
    package = types.ModuleType('viewer')
    package.__path__ = [str(Path(__file__).parent)]
    sys.modules['viewer'] = package
    __package__ = 'viewer'
from . import query_catalog, survey_science


def main(directory):
    directory = Path(directory)
    request = json.loads((directory/'request.json').read_text(encoding='utf-8'))
    sky_wcs,_ = survey_science.celestial(request['source'][0])
    results = []; field_status = []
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
        else: path.unlink(missing_ok=True)
    for entry in request['entries']:
        rows = []; succeeded = []; failures = []
        for provider in request['providers']:
            status(f'Querying {provider} for {entry["name"]}...')
            def progress(retrieved,accepted):
                status(f'{provider} for {entry["name"]}: {retrieved} retrieved, {accepted} retained from completed pages.')
            from .query_transport import waiting_limit
            try:
                with waiting_limit(request.get('catalogue_retries',10)):
                    fetched = query_catalog.fetch(provider, entry['field'], request['settings'], sky_wcs,
                        limit=(max(0,entry['allowance']-len(rows)) if entry.get('allowance') is not None else None),progress=progress,
                        status=status,job_state=job_state)
                rows.extend(fetched); succeeded.append(provider)
            except Exception as exc:
                failures.append(dict(provider=provider, error=str(exc)))
                print(f'FRELLED query: {provider} for {entry["name"]} failed: {exc}', flush=True)
                traceback.print_exc()
        results.append(rows)
        field_status.append(dict(name=entry['name'], succeeded=succeeded, failures=failures))
    outcome = dict(results=results, field_status=field_status)
    if not any(item['succeeded'] for item in field_status):
        outcome['error'] = 'No catalogue service was available. Previous objects retained. See the console for details.'
    (directory/'result.json').write_text(json.dumps(outcome,allow_nan=False),encoding='utf-8')


if __name__ == '__main__':
    if '--contained' in sys.argv:
        if not wait_for_start(): sys.exit(2)
    try:
        main(sys.argv[1])
    except Exception as exc:
        (Path(sys.argv[1])/'result.json').write_text(json.dumps({'error':str(exc)}),encoding='utf-8')
        raise
