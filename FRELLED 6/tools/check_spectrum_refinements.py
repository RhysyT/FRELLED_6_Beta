"""M6 refinement checks: plotting, combined modes, clean folders and systemic centres."""
from regression_paths import work as check_work
import copy
import json
import os
from pathlib import Path
import sys
import types
from unittest.mock import patch
from uuid import uuid4
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('spectral-controls')/('refinements-'+uuid4().hex[:10]); OUT.mkdir(parents=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]; sys.modules['viewer'] = package
from viewer import spectrum_job as job, spectrum_worker as worker
from viewer.spectrum_controls import AnalysisAxis, build_request, fitted_location
from viewer.spectrum_baseline import baseline_settings
from viewer.spectrum_plot import PlotOptions, PlotEntry, make_figure, draw_spectrum, position_description
from viewer.spectrum_science import extract_spectrum

checks = {}
def check(name, value):
    assert value, name; checks[name] = True
def fails(name, fn):
    try: fn()
    except (ValueError, FileExistsError): checks[name] = True
    else: raise AssertionError(name)
fixture = sorted((check_work('spectral-controls')).glob('science-*/quick-batch/job-request.json'), key=lambda p:p.stat().st_mtime)[-1]
snapshot = json.loads(fixture.read_text())
snapshot['targets'] = [snapshot['targets'][0]]
snapshot['all_regions'] = snapshot['targets']
snapshot['settings'].update(position_fit=True, mask_auto=False)
snapshot['output_root'] = str(OUT/'Mbspect')
snapshot['save_mode'] = 'full'
payload, _ = build_request(snapshot, snapshot['targets'][0])
result = extract_spectrum({k:v for k,v in payload.items() if k not in ('name', 'plot')})
check('accepted fit fixture', result.position_fit['accepted'])
entry = PlotEntry('Target_001', result, PlotOptions())
figure = make_figure(entry); ax = figure.axes[0]
check('X range extends beyond cube', np.allclose(ax.get_xlim(), [-1500,2500]))
check('only available channels are drawn', np.min(ax.lines[0].get_xdata()) == 0 and np.max(ax.lines[0].get_xdata()) == 1000)
description = figure.texts[0].get_text()
check('original and fitted sky position in description', 'Original RA, Dec:' in description and 'Fitted:' in description and 'Fitted RA' not in description)
check('third description line gives arc separation', len(description.splitlines()) == 3 and 'Separation:' in description and '′' in description and '″' in description)
from astropy.coordinates import SkyCoord
from astropy import units as u
angle = SkyCoord(*result.metadata['initial_sky_degrees'],unit=u.deg).separation(SkyCoord(*result.position_fit['physical']['sky_degrees'],unit=u.deg))
check('decimal separation is spherical sky distance', f'Separation: {angle.degree:.7f}°' in position_description(result,False))
rejected = copy.deepcopy(result); rejected.position_fit['accepted'] = False
check('rejected fit has unavailable separation', position_description(rejected).endswith('Separation: unavailable'))
check('sexagesimal default', ':' in position_description(result))
decimal = position_description(result, False)
check('decimal degrees available', '°' in decimal and f'{result.metadata["initial_sky_degrees"][0]:.7f}' in decimal)
before = result.residual.copy(); draw_spectrum(figure, entry, PlotOptions(sexagesimal=False))
check('coordinate toggle leaves science unchanged', np.array_equal(before, result.residual))
figure.savefig(OUT/'positions-decimal.png', dpi=150)
draw_spectrum(figure, entry); figure.savefig(OUT/'positions-sexagesimal.png', dpi=150)
figure.canvas.draw()
check('description inside saved image', figure.texts[0].get_window_extent(figure.canvas.get_renderer()).y0 >= 0)
for order, expected in [('', (False,0,False)), ('0',(True,0,False)), ('-0',(True,0,True)), ('-2',(True,2,True)), ('2',(True,2,False))]:
    v = baseline_settings(order)
    check('baseline order '+repr(order), (v['enabled'],v['degree'],v['subtract_for_display']) == expected)
failed = copy.deepcopy(snapshot); failed['settings'].update(x_auto=False,symmetric=True,x_half=123, x_centre=-999)
p, _ = build_request(failed, failed['targets'][0])
check('Range means region centre plus/minus entry', p['spectral_range'] == [377,623])

record = dict(status='complete', request=payload, position_fit=result.position_fit, measurements=result.measurements)
position = fitted_location(record)
w50 = result.measurements['widths']['maximised']['50']['centre']
check('fit spectral position uses maximised W50', abs(position[2]-w50/10) < 1e-5)
check('fit sky position retained', np.allclose(position[:2], result.position_fit['attempted_position_zero_based']))
for convention in ('FREQ', 'FELO', 'REDSHIFT', 'PIXELS'):
    snap = copy.deepcopy(snapshot); snap['convention'] = convention
    p, _ = build_request(snap, snap['targets'][0]); r = extract_spectrum({k:v for k,v in p.items() if k not in ('name','plot')})
    rr = dict(status='complete', request=p, position_fit=r.position_fit, measurements=r.measurements)
    fit = fitted_location(rr); axis = AnalysisAxis(p['source'], p['analysis_coordinates'])
    check('W50 pixel conversion '+convention, np.isclose(axis.values([fit[2]+1])[0],r.measurements['widths']['maximised']['50']['centre']))
bad = copy.deepcopy(record); bad['measurements']['widths']['maximised']['50']['available'] = False
fails('missing W50 rejects position action', lambda: fitted_location(bad))

captured = []
def preview(entries, directory):
    captured.extend(entries)
for mode, extension in [('graphical_png','.png'), ('graphical_postscript','.ps'), ('none',None)]:
    snap = copy.deepcopy(snapshot); snap['settings']['plot_mode'] = mode; snap['run_id'] = 'run-'+mode
    directory = Path(snap['output_root'])/'Target_001'/'Diagnostics'/snap['run_id']; directory.mkdir(parents=True)
    job.write_json(directory/'job-request.json', snap)
    with patch.object(worker, 'show_graphical', preview):
        check(mode+' completes', job.run(directory) == 0)
    status = job.read_status(directory); r = status['regions'][0]
    results = Path(r['results_directory']); diag = Path(r['directory'])
    check(mode+' Results in region directory', results == OUT/'Mbspect/Target_001/Results')
    check(mode+' science files exist', all(Path(p).exists() for p in r['products']))
    check(mode+' no JSON or directories in Results', all(p.is_file() and p.suffix in ('.txt','.png','.ps') for p in results.iterdir()))
    check(mode+' Diagnostics have no successful science files', not list(diag.glob('*.txt')) and not list(diag.glob('*.png')) and not list(diag.glob('*.ps')))
    check(mode+' published provenance paths', str(results) in (diag/next(p.name for p in diag.glob('*provenance.json'))).read_text().replace('\\\\','\\'))
    if extension:
        check(mode+' preview also receives entry', captured[-1].name == 'Target_001')
        check(mode+' saved plot matches result folder', Path(r['plotting']['path']).parent == results and Path(r['plotting']['path']).suffix == extension)
        check(mode+' Save As defaults to region Results', captured[-1].result.metadata['results_directory'] == str(results))
    check(mode+' reconcile finds committed split-folder result', job.reconcile(directory,status)['regions'][0]['status'] == 'complete')
check('repeat runs overwrite clean science names', sorted(p.name for p in results.iterdir()) == ['Target_001_logspec.txt','Target_001_mbspect.txt'])
key = next(results.parent.glob('.*.region.json'))
check('lookup key contains stable identity', json.loads(key.read_text())['id'] == snapshot['targets'][0]['id'])
if os.name == 'nt':
    import ctypes
    check('lookup key hidden in Explorer', bool(ctypes.windll.kernel32.GetFileAttributesW(str(key)) & 2))

# Interrupt replacement and prove rollback restores the previous run's files.
snap = copy.deepcopy(snapshot); snap['run_id'] = 'collision'; snap['settings']['plot_mode'] = 'png'
directory = OUT/'Mbspect/Target_001/Diagnostics/collision'; directory.mkdir(parents=True)
job.write_json(directory/'job-request.json',snap)
results = OUT/'Mbspect/Target_001/Results'
(results/'Target_001.png').write_bytes(b'previous PNG')
(results/'Target_001.ps').write_bytes(b'previous Postscript')
previous = {p.name:p.read_bytes() for p in results.iterdir()}
replace = os.replace; replacements = []
def interrupt(source, destination):
    if Path(destination).parent == results:
        replacements.append(destination)
        if len(replacements) == 2:
            raise OSError('Simulated interrupted publication')
    return replace(source,destination)
with patch.object(job.os,'replace',interrupt):
    check('interrupted overwrite reports failure', job.run(directory) == 1)
check('rollback restores previous science files', previous == {p.name:p.read_bytes() for p in results.iterdir()})
check('interrupted overwrite removes staging', not list(directory.glob('.pending-*')))

snap['run_id'] = 'quick'; snap['save_mode'] = 'quick'; snap['settings']['plot_mode'] = 'none'
directory = results.parent/'Diagnostics/quick'; directory.mkdir(parents=True); job.write_json(directory/'job-request.json',snap)
check('Quick rerun completes', job.run(directory) == 0)
check('Quick removes obsolete Full spectrum', sorted(p.name for p in results.iterdir()) == ['Target_001_mbspect.txt'])

from viewer import spectrum_outputs as outputs
identity = snapshot['targets'][0]['id']
shared = OUT/'Mbspect/Unrenamed_001/Diagnostics/batch'; shared.mkdir(parents=True)
job.write_json(shared/'job-status.json',job.read_status(directory))
paths,names = outputs.rename_outputs(OUT/'Mbspect',[(identity,'Target_001','Renamed_001')])
renamed = OUT/'Mbspect/Renamed_001'
check('rename moves region folder and clean science names', not results.parent.exists() and (renamed/'Results/Renamed_001_mbspect.txt').is_file())
key = next(renamed.glob('.*.region.json'))
check('rename updates hidden lookup name and identity', key.name.startswith('.Renamed_001_') and json.loads(key.read_text()) == dict(id=identity,name='Renamed_001'))
status = job.read_status(renamed/'Diagnostics/quick'); r = status['regions'][0]
check('rename relocates saved status and products', r['name'] == 'Renamed_001' and Path(r['results_directory']) == renamed/'Results' and all(Path(p).is_file() for p in r['products']))
check('rename relocates diagnostic filenames', bool(list(renamed.glob('Diagnostics/*/analysis/Renamed_001_provenance.json'))))
shared_result = job.read_status(shared)['regions'][0]
check('rename updates batch records outside moved folder', shared_result['name'] == 'Renamed_001' and all(Path(p).exists() for p in shared_result['products']))
(OUT/'Mbspect/Occupied_001').mkdir()
fails('rename preflight rejects occupied folder', lambda: outputs.rename_outputs(OUT/'Mbspect',[(identity,'Renamed_001','Occupied_001')]))
check('rename rejection preserves original folder', renamed.is_dir())
results = renamed/'Results'

# A batch may exchange names. References to both regions must follow the exchange.
other = OUT/'Mbspect/Other_001'; (other/'Results').mkdir(parents=True)
outputs.hidden_key(other, dict(name='Other_001',id='second'))
(other/'Results/Other_001_mbspect.txt').write_text('other')
record_path = renamed/'Diagnostics/exchange.json'
job.write_json(record_path,dict(products=[str(results/'Renamed_001_mbspect.txt'), str(other/'Results/Other_001_mbspect.txt')]))
outputs.rename_outputs(OUT/'Mbspect',[(identity,'Renamed_001','Other_001'),('second','Other_001','Renamed_001')])
exchange = json.loads((other/'Diagnostics/exchange.json').read_text())
check('batch exchanges preserve identities', json.loads(next(other.glob('.*.region.json')).read_text())['id'] == identity and json.loads(next(renamed.glob('.*.region.json')).read_text())['id'] == 'second')
check('batch exchanges relocate every product reference', all(Path(p).exists() for p in exchange['products']) and exchange['products'][0] != exchange['products'][1])
results = other/'Results'

# Multiple-file interrupted publication recovery.
directory = OUT/'recovery'; directory.mkdir(); job.write_json(directory/'job-request.json',snapshot)
stage = directory/'.pending-0000'; stage.mkdir()
items = []
for i in range(2):
    name = f'pending-{i}.txt'; (stage/name).write_text('ours'); os.link(stage/name, results/name)
    items.append(dict(filename=name,destination=str(results/name)))
job.write_json(stage/'publication.json',items); job.cleanup_pending(directory)
check('cancel removes all pending science files', all(not Path(i['destination']).exists() for i in items))
job.write_json(OUT/'checks.json',checks)
print(json.dumps(dict(passed=len(checks),directory=str(OUT))))
