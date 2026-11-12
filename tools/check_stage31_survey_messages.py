"""Offline survey progress, diagnostics, failure preservation and source labels."""
import json
import os
from pathlib import Path
import runpy
import sys
import time
import traceback
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse

import bpy
import numpy as np
from astropy.io import fits
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import work_paths, survey_worker as worker, surveys, survey_catalog, regions, region_axes, diagnostics

from regression_paths import isolated_job
OUT = isolated_job('stage31-survey-messages')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT/'management.json')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--gui' in sys.argv:
    # Keep the native Analysis sidebar focused on the affected panel for capture.
    for module in list(sys.modules.values()):
        if getattr(module,'__name__','').startswith('viewer.'):
            for cls in getattr(module,'CLASSES',()):
                if (isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and
                    getattr(cls,'bl_category','') == 'FITS Analysis' and cls.__name__ != 'FRELLED_PT_mapping'):
                    cls.poll = classmethod(lambda cls,context:False)
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup):
    bpy.app.timers.unregister(viewer.runtime.setup)
scene = bpy.context.scene
scene['frelled_viewer'] = True
header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='FREQ',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='Hz', CRPIX1=8.5, CRPIX2=6.5, CRPIX3=1.,
    CRVAL1=143.042, CRVAL2=21.5, CRVAL3=1.4e9, CDELT1=-1/3600, CDELT2=1/3600, CDELT3=1e4))
source = OUT/'source.fits'
fits.writeto(source, np.ones((4,12,16), dtype='f4'), header)
scene.frelled_analysis.filepath = str(source)
scene.frelled.spectral_stretch = 1
owner = regions.create(bpy.context, 'Survey_001', 'CUBOID', (8,6,2), np.diag((16,12,4)))
scene.frelled_mapping.product = 'SURVEY'
scene.frelled_mapping.survey.survey = 'DSS2'
checks = []


def check(value, message):
    assert value, message
    checks.append(message)


def request_for(name, rgb):
    directory = OUT/name
    directory.mkdir()
    product = dict(hips='CDS/P/DSS2/'+('color' if rgb else 'red'), rgb=rgb,
                   native=1., variant='DSS2 '+('RGB' if rgb else 'Red'), survey='DSS2')
    return directory, dict(source=str(source), product=product, max_side=64, cache=str(directory/'cache'),
                           regions=[dict(bounds=region_axes.bounds(scene, owner))])


def mirror_fetch(url, path, **kwargs):
    if urlparse(url).hostname == 'alasky.cds.unistra.fr':
        raise URLError('[WinError 10060] controlled primary timeout')
    query = parse_qs(urlparse(url).query)
    if 'ID' in query:
        Path(path).write_text(json.dumps([dict(ID=query['ID'][0], hips_order=10,
            hips_tile_width=512, hips_tile_format='png fits')]))
    elif query['format'] == ['png']:
        Image.new('RGB', (int(query['width'][0]),int(query['height'][0])), (30,90,150)).save(path)
    else:
        shape = (int(query['height'][0]),int(query['width'][0]))
        fits.writeto(path, np.arange(np.prod(shape),dtype='f4').reshape(shape),
                     fits.Header(json.loads(query['wcs'][0])), overwrite=True)


examples = []
for rgb in (False,True):
    directory, request = request_for('mirror-'+str(rgb), rgb)
    statuses = []
    original = worker.write_json
    def capture(path, value):
        if path.name == 'progress.json':
            statuses.append(value['status'])
        original(path, value)
    with patch.object(worker, 'fetch', side_effect=mirror_fetch), patch.object(worker, 'write_json', side_effect=capture):
        result = worker.run(request,directory)
    examples.append((directory,request,result))
    check(statuses.count('CDS main server failed, attempting secondary...') == 1,
          str(rgb)+' failed primary is skipped for the subsequent cutout')
    check(not any('WinError' in s or 'alasky.' in s or 'urlopen' in s for s in statuses),
          str(rgb)+' technical details never enter worker status')
    progress = json.loads((directory/'progress.json').read_text())
    check(len(progress['diagnostics']) == 1 and all('WinError 10060' in d for d in progress['diagnostics']),
          str(rgb)+' failure diagnostic is retained separately')
    check(result['results'][0]['source'] == 'CDS secondary server' and result['results'][0]['product']['rgb'] == rgb,
          str(rgb)+' successful mirror is identified without changing RGB/band mode')
    with patch.object(worker, 'fetch', side_effect=AssertionError('Cached image must not use the network')):
        cached = worker.run(request,directory)
    check(cached['results'][0]['source'] == 'CDS cache', str(rgb)+' cached image is identified')

directory, request = request_for('primary', True)
with patch.object(worker,'fetch',side_effect=lambda url,*args,**kwargs:
                  mirror_fetch(url.replace('alasky.cds.','alaskybis.cds.'),*args,**kwargs)):
    primary = worker.run(request,directory)
check(primary['results'][0]['source'] == 'CDS main server', 'Primary success is identified')
check(not json.loads((directory/'progress.json').read_text())['diagnostics'], 'Primary success produces no failure diagnostics')

# Exercise the real worker entry point with controlled failures, including its result envelope.
failure_dir, failure_request = request_for('failure', True)
worker.write_json(failure_dir/'request.json', failure_request)
with (patch('urllib.request.urlopen', side_effect=URLError('[WinError 10060] controlled connection failure')),
      patch.object(sys, 'argv', [str(Path(worker.__file__)), str(failure_dir)])):
    runpy.run_module('viewer.survey_worker', run_name='__main__')
failure = json.loads((failure_dir/'result.json').read_text())
check(failure['service_error'] and failure['message'] == 'Survey image query failed. Please try again later.',
      'Failed worker returns a concise public message')
check(all(host in failure['error'] for host in ('alasky.cds.unistra.fr','alaskybis.cds.unistra.fr')),
      'Failed worker retains both host errors')


def job_for(directory, request, running=False):
    return dict(scene=scene, owners=[owner], bounds=[region_axes.bounds(scene,owner)],
                request=request, directory=directory, started=time.monotonic(),
                appearance=surveys.settings(scene.frelled_mapping.survey),
                process=SimpleNamespace(poll=lambda: None if running else 0))


if '--gui' not in sys.argv:
    directory, request, result = examples[1]
    worker.write_json(directory/'result.json', result)
    surveys.active = job_for(directory,request)
    surveys.poll()
    previous = set(surveys.objects(scene))
    check(len(previous) == 1 and 'Source: CDS secondary server.' in scene.frelled_mapping.status,
          'Actual completed map reports the successful image server')
    diagnostics.log_path = str(OUT/'console.log')
    check(diagnostics.set_logging(True), 'Optional diagnostic logging starts in the isolated work directory')
    surveys.active = job_for(failure_dir,failure_request,True)
    with patch.object(diagnostics,'report_error',wraps=diagnostics.report_error) as relay:
        surveys.poll()
        surveys.poll()
        check(relay.call_count == 4, 'Each CDS and backup diagnostic is relayed once across repeated polls')
        check('secondary' not in scene.frelled_mapping.status and 'WinError' not in scene.frelled_mapping.status,
              'Final progress contains no raw network errors')
        surveys.active['process'] = SimpleNamespace(poll=lambda:0)
        surveys.poll()
        check(relay.call_count == 4, 'Completion does not repeat already-relayed service failures')
    diagnostics.drain()
    check('WinError 10060' in diagnostics.last_message, 'Blender controls retains the detailed diagnostic')
    check(all(s in (OUT/'console.log').read_text(encoding='utf-8') for s in
              ('alasky.cds.unistra.fr','alaskybis.cds.unistra.fr','WinError 10060')),
          'Optional console log contains both detailed host failures')
    diagnostics.close_log()
    check(surveys.active is None and set(surveys.objects(scene)) == previous, 'Failure clears busy state and preserves previous maps')
    check(scene.frelled_mapping.status == failure['message'], 'Region mapping displays only the simple failure message')
    # Older/unexpected worker errors also stay out of the panel and retain diagnostics.
    worker.write_json(failure_dir/'result.json',dict(error='InternalError: detailed unexpected worker failure'))
    surveys.active = job_for(failure_dir,failure_request)
    surveys.poll()
    check('InternalError' not in scene.frelled_mapping.status and 'InternalError' in diagnostics.last_message,
          'Unexpected worker errors remain technical diagnostics rather than panel text')
    (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
    (work_paths.root()/'stage31-survey-messages-latest.txt').write_text(str(OUT))
    print('STAGE31 SURVEY MESSAGE CHECKS PASSED:',len(checks),flush=True)
    viewer.unregister()
else:
    # Native capture of the actual Region mapping sidebar and its wrapped message.
    scene.frelled_mapping.status = failure['message']
    window = bpy.context.window
    state = dict(step=0)
    def tick():
        try:
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                if state['step'] == 0:
                    area.spaces.active.show_region_ui = True
                    state['step'] = 1
                    return 1
                if state['step'] == 1:
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
                    state['step'] = 2
                    return 1
                bpy.ops.screen.screenshot(filepath=str(OUT/'failure-panel.png'))
                (OUT/'gui-checks.json').write_text(json.dumps(dict(status=scene.frelled_mapping.status, count=len(checks), checks=checks),indent=2))
                (work_paths.root()/'stage31-survey-messages-gui-latest.txt').write_text(str(OUT))
                bpy.ops.wm.quit_blender()
                return None
        except Exception:
            (OUT/'gui-error.txt').write_text(traceback.format_exc())
            traceback.print_exc()
            bpy.ops.wm.quit_blender()
            return None
    bpy.app.timers.register(tick, first_interval=1)
