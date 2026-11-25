"""Offline CDS refusals, malformed responses and cumulative checkbox updates."""
import json
import os
from pathlib import Path
import sys
import time
import uuid
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs

import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import survey_worker as worker, survey_backups as backups, survey_sources, surveys, work_paths, diagnostics

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/mirrors')
viewer.register()
bpy.context.preferences.use_preferences_save = False
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {'checks': {}}
wcs = WCS(naxis=3)
wcs.wcs.ctype = ['RA---TAN','DEC--TAN','FREQ']
wcs.wcs.crpix = [4.5,4.5,1]
wcs.wcs.crval = [143.,21.,1.4e9]
wcs.wcs.cdelt = [-1/60,1/60,1e4]
source = OUT/'source.fits'
fits.writeto(source, np.ones((2,8,8),dtype='f4'), wcs.to_header(), overwrite=True)
props = bpy.context.window_manager.frelled_survey_mirrors


def check(name, value):
    assert value, name
    report['checks'][name] = True


def request(name, fixed=False):
    directory = OUT/(name+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(exist_ok=True)
    enabled = dict.fromkeys(dict(survey_sources.SOURCES), False)
    enabled.update(cds_main=True, cds_secondary=True, sdss=True)
    product = dict(survey='SDSS', hips='CDS/P/SDSS9/color', rgb=True, native=.396, variant=name)
    req = dict(source=str(source), cache=str(directory/'cache'), product=product,
        max_side=16, enabled_sources=enabled, fix_sources=fixed,
        regions=[dict(bounds=[[0,0,0],[8,8,2]]) for _ in range(3)])
    return directory, req


def backup(provider, product, grid, *args):
    return dict(source=provider, grid=grid)


for code in (401,403):
    check('access_refusal_'+str(code), worker.offline(HTTPError('url',code,'refused',{},None)))
for code in (400,404,413,422):
    check('request_refusal_preserved_'+str(code), not worker.offline(HTTPError('url',code,'request',{},None)))

directory, req = request('metadata-down')
def metadata_down(url, path, **kwargs):
    if url.startswith(worker.METADATA_ENDPOINTS[0]):
        raise HTTPError(url,403,'Forbidden',{},None)
    raise URLError('controlled secondary timeout')
with patch.object(worker,'fetch',side_effect=metadata_down) as calls, patch.object(backups,'cutout',side_effect=backup):
    result = worker.run(req,directory)
check('metadata_attempts_once_for_three_regions', calls.call_count == 2 and len(result['results']) == 3)
check('metadata_timeout_bounded', all(c.kwargs['timeout']==10 for c in calls.call_args_list))
check('metadata_records_both_failures', json.loads((directory/'progress.json').read_text())['failed_sources']==list(worker.CDS_KEYS))
props.fix_sources=False;props.cds_main=True;props.cds_secondary=True
surveys.progress(dict(scene=scene,directory=directory))
check('both_native_checkboxes_disabled', not props.cds_main and not props.cds_secondary)

for fixed in (False, True):
    directory, req = request('cutout-down-'+str(fixed), fixed)
    def cutout_down(url, path, **kwargs):
        if url.startswith(worker.ENDPOINTS[0]):
            raise HTTPError(url,403,'Forbidden',{},None)
        raise TimeoutError('controlled secondary timeout')
    with patch.object(worker,'metadata',return_value=({},1.)), patch.object(worker,'fetch',side_effect=cutout_down) as calls, patch.object(backups,'cutout',side_effect=backup):
        result = worker.run(req,directory)
    check('cutout_retry_policy_'+str(fixed), calls.call_count==(6 if fixed else 2))
    props.fix_sources=fixed;props.cds_main=True;props.cds_secondary=True
    surveys.progress(dict(scene=scene,directory=directory))
    check('fixed_checkbox_policy_'+str(fixed), props.cds_main==fixed and props.cds_secondary==fixed)
props.fix_sources=False

directory, req = request('invalid-metadata')
def metadata_response(url, path, **kwargs):
    query = parse_qs(url.split('?',1)[1])
    if url.startswith(worker.METADATA_ENDPOINTS[0]):
        Path(path).write_text('<html>Server error</html>')
    elif 'ID' in query:
        Path(path).write_text(json.dumps([dict(ID=query['ID'][0],hips_order=10,hips_tile_format='png fits')]))
    else:
        Image.new('RGB',(int(query['width'][0]),int(query['height'][0]))).save(path)
with patch.object(worker,'fetch',side_effect=metadata_response) as calls:
    result = worker.run(req,directory)
check('invalid_metadata_source_skipped_for_all_cutouts', sum(c.args[0].startswith(worker.METADATA_ENDPOINTS[0]) or c.args[0].startswith(worker.ENDPOINTS[0]) for c in calls.call_args_list)==1)
check('secondary_still_serves_all_regions', result['results'][0]['source']=='CDS secondary server' and
      all(r['source'] in {'CDS secondary server','CDS cache'} for r in result['results']))

directory, req = request('invalid-cutouts')
with patch.object(worker,'metadata',return_value=({},1.)), patch.object(worker,'fetch',side_effect=lambda url,path,**kw: Path(path).write_bytes(b'invalid')), patch.object(worker,'validate',side_effect=ValueError('Returned survey WCS differs')), patch.object(backups,'cutout',side_effect=backup):
    worker.run(req,directory)
check('invalid_cutout_response_records_both_failures', json.loads((directory/'progress.json').read_text())['failed_sources']==list(worker.CDS_KEYS))

# Worker exits between the first progress read and its process-status poll.
directory, req = request('final-progress-race')
worker.write_json(directory/'progress.json',dict(status='waiting',diagnostics=[],failed_sources=['cds_main']))
worker.write_json(directory/'result.json',dict(error='controlled failure',service_error=True,message='failed'))
class Process:
    def poll(self):
        worker.write_json(directory/'progress.json',dict(status='done',diagnostics=[],failed_sources=list(worker.CDS_KEYS)))
        return 0
props.cds_main=True;props.cds_secondary=True
job = dict(scene=scene,directory=directory,started=time.monotonic(),owners=[None],process=Process())
surveys.active=job
with patch.object(surveys,'release'), patch.object(diagnostics,'report_error'):
    surveys.poll()
check('exit_race_relays_final_failure', not props.cds_main and not props.cds_secondary and surveys.active is None)
report['passed'] = True
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print('MIRROR_FAILURES', len(report['checks']), 'checks passed', flush=True)
viewer.unregister()
