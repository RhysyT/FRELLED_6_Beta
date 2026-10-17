"""Check warning-with-measurements versus hard position-fit failure reports."""
from dataclasses import asdict
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import request_from_mbspect
from viewer.spectrum_position import legacy_warning_fallback
from viewer.spectrum_terminal import position_lines

OUT = ROOT/'work/spectral-measurements/failure-reporting'
OUT.mkdir(parents=True, exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='check-', dir=OUT))
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def worker(name, request):
    path = run/(name+'.json')
    path.write_text(json.dumps(request), encoding='utf-8')
    output = run/name
    process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
        '--request', str(path), '--output', str(output)], capture_output=True, text=True)
    return process, output, json.loads((output/'status.json').read_text())


manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
fixture = next(f for f in manifest['fixtures'] if f['path'].endswith('M33TestTwo_001_logspec.txt'))
request = request_from_mbspect(ROOT.parent/fixture['fits'], fixture['parameters'])
process, output, status = worker('large-position-error', asdict(request))
check('large error still fails analysis', process.returncode == 1 and status['status'] == 'failed')
check('fallback labelled diagnostic only', status['diagnostic_fallback']['diagnostic_only'])
check('fallback uses original position', status['diagnostic_fallback']['position_zero_based'] == status['position_fit']['initial_position_zero_based'])
check('fallback warning printed', 'reverting to input coordinates for diagnostic measurements only' in process.stdout)
check('rejected parameters labelled', 'POSITION FITTING (REJECTED ATTEMPT)' in process.stdout)
check('fallback not saved as success products', all(not (output/name).exists() for name in ('spectrum.txt', 'measurements.json', 'metadata.json')))
check('terminal text preserved', (output/'failure-diagnostics.txt').read_text() == process.stdout)
reference = (ROOT.parent/fixture['path']).read_text()
number = r'[-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?'
for tag in ('FR', 'FN', 'MX', 'MN', 'NP', 'SN1', 'SN2', 'MM', 'MR'):
    def values(text):
        line = re.search(r'^#'+tag+r'\s+(.*)$', text, re.M)[1]
        return [float(v) for v in re.findall(number, line)]
    check('printed fallback agrees '+tag, values(process.stdout) == values(reference))
for fraction in ('20', '50'):
    for mode in ('max', 'min'):
        check('unavailable width '+fraction+mode, f'Unable to determine {fraction}% {mode}' in process.stdout)
check('rejected RA printed sexagesimal', bool(re.search(r'^#P4.*\d{2}:\d{2}:\d{2}\.\d{2}$', process.stdout, re.M)))
check('rejected Dec printed sexagesimal', bool(re.search(r'^#P5.*[+-]\d{2}:\d{2}:\d{2}\.\d{2}$', process.stdout, re.M)))

hard = asdict(request); hard['position_max_evaluations'] = 1
process, output, status = worker('non-convergence', hard)
check('hard failure still fails analysis', process.returncode == 1 and status['status'] == 'failed')
check('hard failure has no fallback', 'diagnostic_fallback' not in status)
check('hard failure warning only', 'Non-convergence' in process.stdout and 'SPECTRAL FITTING' not in process.stdout)
check('hard failure no spectrum', not (output/'spectrum.txt').exists())
invalid = dict(solver_status=1, parameters=[1.]*7, uncertainties=None)
check('invalid covariance has no fallback', not legacy_warning_fallback(invalid))
invalid['uncertainties'] = [1.]*7
check('additional guards do not automatically fallback', not legacy_warning_fallback(invalid))

saved = json.loads((ROOT/'work/spectral-measurements/examples/01_VirgoGalaxyTestOne/result/measurements.json').read_text())
position = '\n'.join(position_lines(saved['position_fit']))
check('accepted RA matches printed fixture', '12:48:22.60' in position)
check('accepted Dec matches printed fixture', '+08:29:18.14' in position)
batch, output, status = worker('batch', dict(regions=[asdict(request), hard,
    dict(source=request.source, position=[150, 135], widths=[3, 3], weighting='average', measure=False)]))
check('batch continues after both failure classes', [r['status'] for r in status['regions']] == ['failed', 'failed', 'complete'])
check('batch fallback remains marked failed', status['status'] == 'partial_failure' and batch.returncode == 1)

(OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print(f'{len(report)} failure-reporting checks passed.')
