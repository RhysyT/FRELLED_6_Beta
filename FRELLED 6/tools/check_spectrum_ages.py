"""M4 fixture serialization and worker lifecycle checks. No Blender/MIRIAD."""
from copy import deepcopy
from dataclasses import asdict, replace
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch

import numpy as np
from astropy.coordinates import Angle
from astropy import units as u

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import extract_spectrum, request_from_mbspect
from viewer.spectrum_ages import (fixed, general, input_parameters, measurement_lines,
    product_name, render_full, render_inputs, save_ages, sexagesimal)

OUT = ROOT/'work/ages-products'
OUT.mkdir(parents=True, exist_ok=True)
WORK = Path(tempfile.mkdtemp(prefix='checks-', dir=OUT))
report = []


def check(label, condition):
    assert condition, label
    report.append(label)


def fails(label, function):
    try:
        function()
    except (ValueError, FileExistsError):
        report.append(label)
    else:
        raise AssertionError(label)


def fixture_path(relative):
    path = ROOT.parent/relative
    if not path.exists() and path.suffix == '.fits':
        path = ROOT.parent/'MiriadReference/Comparisons'/path.name
    return path


def printed_result(result, text):
    """Independent reader of reference numbers, isolating formatting from science."""
    result = deepcopy(result)
    number = r'[-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?'
    def values(tag):
        line = re.search(r'^#'+tag+r'\s+(.*)$', text, re.M)
        return [float(v) for v in re.findall(number, line[1])] if line else None
    m = result.measurements
    for tag, key in [('MX', 'maximum'), ('MN', 'minimum')]:
        m[key] = dict(zip(('value', 'coordinate'), values(tag)))
    for tag, key in [('MM', 'moments'), ('MR', 'robust_moments')]:
        m[key] = dict(available=True, **dict(zip(('integral', 'centre', 'dispersion'), values(tag))))
    m['peak_snr'], m['mean_snr'] = values('SN1')[0], values('SN2')[0]
    result.metadata['baseline_rms'] = values('FR')[0]
    for mode, tag in [('maximised', 'MX'), ('minimised', 'MN')]:
        for key, suffix in [('centre', 'C'), ('width', 'W')]:
            v = values(tag+suffix)
            if v:
                for f, value in zip(('50', '20'), v):
                    m['widths'][mode][f][key] = value
    p = result.position_fit.get('physical')
    if p:
        for tag, keys in [('P1', ('peak', 'peak_error')), ('P2', ('integrated_flux',)),
                          ('P7', ('angle_degrees', 'angle_error_degrees')), ('P8', ('offset', 'offset_error'))]:
            p.update(zip(keys, values(tag)))
        p['positional_errors_arcsec'] = values('P3')
        p['sky_degrees'] = [Angle(re.search(r'^#P4.*?([\d:]+\.\d+)', text, re.M)[1], unit=u.hourangle).degree,
                            Angle(re.search(r'^#P5.*?([+-][\d:]+\.\d+)', text, re.M)[1], unit=u.deg).degree]
        for key, line in zip(('major', 'minor'), re.findall(r'^#P6\s+(.*)$', text, re.M)):
            p[key+'_fwhm_arcsec'], p[key+'_error_arcsec'] = map(float, re.findall(number, line))
    spectrum = np.loadtxt(io.StringIO(text))
    result.channels, result.coordinates, result.residual = spectrum.T
    return result


manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
for fixture in manifest['fixtures']:
    with fixture_path(fixture['path']).open('rb') as stream:
        check('immutable hash '+Path(fixture['path']).name,
              hashlib.file_digest(stream, 'sha256').hexdigest() == fixture['sha256'])

results = {}
for fixture in manifest['fixtures']:
    if not fixture['path'].endswith('_logspec.txt') or 'M33TestTwo' in fixture['path']:
        continue
    name = Path(fixture['path']).name.removesuffix('_logspec.txt')
    request = request_from_mbspect(fixture_path(fixture['fits']), fixture['parameters'])
    result = extract_spectrum(request)
    params = input_parameters(request, result, name, fixture['parameters'])
    text = fixture_path(fixture['path']).read_text()
    expected = text.replace('#in='+fixture['parameters']['in']+'\n', '#in='+params['in']+'\n')
    expected = expected.replace('#File: '+fixture['parameters']['in']+'\n', '#File: '+params['in']+'\n')
    expected = expected.replace('#BPA=0.0\n', '#      Width minimiser:\n')
    # TestTwo's historical spectrum comment names TestOne despite its own input
    # comment naming TestTwo. Preserve the current input, not that stale label.
    if name == 'VirgoGalaxyTestTwo_001':
        expected = expected.replace('# VirgoGalaxyTestOne_001\n', '# VirgoGalaxyTestTwo_001\n')
    actual = render_full(printed_result(result, text), params)
    if actual != expected:
        import difflib
        (WORK/(name+'-format.diff')).write_text(''.join(difflib.unified_diff(
            expected.splitlines(True), actual.splitlines(True), fromfile='fixture', tofile='writer')))
    check(name+' exact fixture layout with printed reference values', actual == expected)
    quick_expected = '#INPUT PARAMETERS\n'+'\n'.join(line[1:] for line in expected.splitlines()[1:17])+'\n'
    check(name+' exact Quick input order and whitespace', render_inputs(params) == quick_expected)
    full = render_full(result, params)
    rows = [line for line in full.splitlines() if not line.startswith('#')]
    check(name+' all spectrum rows fixed 48 characters', all(len(line) == 48 for line in rows))
    check(name+' three-column numeric reader', np.loadtxt(io.StringIO(full)).shape == (len(result.channels), 3))
    check(name+' input section is commented Quick verbatim', full.startswith(''.join(
        (line if line.startswith('#') else '#'+line)+'\n' for line in render_inputs(params).splitlines())))
    check(name+' no native diagnostic keys in Full', 'position_tolerance' not in full and 'VOPT' not in full)
    results[name] = (request, result, params)

request, result, params = results['VirgoGalaxyTestOne_001']
for mode in ('quick', 'full'):
    folder = WORK/mode/'Mbspect'
    files = save_ages(request, result, folder, 'Object_001', mode=mode)
    expected_files = {'Object_001_mbspect.txt', 'Object_001_provenance.json'}
    if mode == 'full':
        expected_files.add('Object_001_logspec.txt')
    check(mode+' product selection', {Path(p).name for p in files} == expected_files)
    content = (folder/'Object_001_mbspect.txt').read_bytes()
    check(mode+' deterministic CRLF', b'\r\n' in content and b'\n' not in content.replace(b'\r\n', b''))
    check(mode+' actual FITS in=', ('in='+result.metadata['source']).encode() in content)
    before = {p.name: p.read_bytes() for p in folder.iterdir()}
    fails(mode+' refuses overwrites', lambda: save_ages(request, result, folder, 'Object_001', mode=mode))
    check(mode+' existing outputs preserved', before == {p.name: p.read_bytes() for p in folder.iterdir()})
    provenance = json.loads((folder/'Object_001_provenance.json').read_text())
    check(mode+' native settings retained separately', provenance['request']['position_tolerance'] == 3.)
    check(mode+' preview explicitly deferred', provenance['plotting_performed'] is False)
    check(mode+' measurement persistence policy', ('measurements' in provenance) == (mode == 'full'))

for name in ('../escape', 'CON', 'con.txt', 'bad/name', 'bad\\name', 'bad\nname', 'bad:', 'name.', ''):
    fails('reject unsafe filename '+repr(name), lambda: product_name(name))
fails('reject multiline comments', lambda: input_parameters(request, result, 'Object', {'comment': 'a\n#MM injected'}))
fails('reject disabled measurements', lambda: save_ages(replace(request, measure=False), result, WORK/'disabled', 'x', mode='full'))
rejected = deepcopy(result); rejected.position_fit['accepted'] = False
fails('reject unaccepted fit before writing', lambda: save_ages(request, rejected, WORK/'rejected', 'x', mode='full'))
check('rejected fit leaves no directory', not (WORK/'rejected').exists())
original_open = Path.open
def fail_full_write(path, *args, **kwargs):
    if path.name.endswith('_logspec.txt'):
        raise OSError('Simulated write failure')
    return original_open(path, *args, **kwargs)
with patch.object(Path, 'open', fail_full_write):
    try:
        save_ages(request, result, WORK/'write-failure', 'x', mode='full')
    except OSError:
        pass
    else:
        raise AssertionError('Expected simulated failure')
check('write failure removes newly published partial products', not list((WORK/'write-failure').iterdir()))

# Native requests preserve distinct no-fit, zero order, signed zero, and settings
# not represented by the original GUI. These are input-only formatting checks.
for enabled, degree, subtract, expected in ((False, 0, True, ' '), (True, 0, True, '-0'),
        (True, 0, False, '0'), (True, 2, True, '-2'), (True, 2, False, '2')):
    r = replace(request, baseline_enabled=enabled, baseline_degree=degree, subtract_for_display=subtract)
    p = input_parameters(r, result, 'x')
    check('baseline serialization '+repr(expected), p['order'] == expected)
    back = request_from_mbspect(request.source, p)
    check('baseline roundtrip '+repr(expected), back.baseline_enabled == enabled and
          (not enabled or (back.baseline_degree == degree and back.subtract_for_display == subtract)))
for convention, keyword in [('optical', 'FELO'), ('vopt', 'VOPT'), ('radio', 'VRAD'), ('relativistic', 'VELO')]:
    r = replace(request, convention=convention)
    p = input_parameters(r, result, 'x')
    check(convention+' native axis keyword', p['xaxis'] == keyword)
    check(convention+' Full retains explicit axis spelling', '#MC   xaxis: '+keyword+'\n' in render_full(result, p))
check('negative zero declination preserved', sexagesimal((0, -.001), input_style=True) == '0:0:0.0,-00:0:3.6')
check('positive zero declination preserved', sexagesimal((0, .001), input_style=True) == '0:0:0.0,0:0:3.6')
check('sexagesimal carry through RA midnight', sexagesimal((359.9999999, -0.0)) == ('00:00:00.00', '-00:00:00.00'))
check('sexagesimal carry through Dec degree', sexagesimal((15, 8.9999999))[1] == '+09:00:00.00')
check('Fortran fixed overflow stars', fixed(1e12, 10, 3) == '*'*10)
check('Fortran G fixed fractional', general(.125, 12, 4) == '  0.1250    ')
check('Fortran G exponential', general(.0125, 12, 4) == '  1.2500E-02')

partial = deepcopy(result)
partial.measurements['widths']['maximised']['20'] = dict(available=False)
partial.measurements['widths']['minimised']['20'] = dict(available=False)
partial.measurements['robust_moments'] = dict(available=False)
lines = '\n'.join(measurement_lines(partial))
check('partial maximum keeps unavailable numeric slot', re.search(r'^#MXW.*NaN$', lines, re.M) is not None)
check('partial minimum omitted as in source', '#MNW' not in lines)
check('unavailable moments retain numeric columns', re.search(r'^#MR\s+NaN\s+NaN\s+NaN$', lines, re.M) is not None)
check('unavailable warnings retain legacy spelling', '#Unable to determine 20% max width' in lines)
changed = deepcopy(result); changed.display[:] = 999
check('Full always exports residual not display', render_full(result, params) == render_full(changed, params))

for convention, axis, unit in [('channel', 'channel', 'chan'), ('frequency', 'FREQ', 'MHz'), ('radio', 'VRAD', 'km/s')]:
    r = replace(request, convention=convention, spectral_range=None, profile=None, masks=(), position_fit=False)
    res = extract_spectrum(r)
    p = input_parameters(r, res, 'Native')
    full = render_full(res, p)
    check(convention+' legacy label', '#MC   xaxis: '+axis+'\n' in full)
    check(convention+' measurement units', unit in next(line for line in full.splitlines() if line.startswith('#MX ')))
    check(convention+' input roundtrip', request_from_mbspect(r.source, p).convention == p['xaxis'])

# Worker checks include failure isolation, collision preflight and Quick no-spectrum.
bad = next(f for f in manifest['fixtures'] if f['path'].endswith('M33TestTwo_001_logspec.txt'))
payload = dict(regions=[dict(name='Rejected', source=str(fixture_path(bad['fits'])), mbspect=bad['parameters']),
                       dict(name='Accepted', **asdict(request))])
request_file = WORK/'batch.json'; request_file.write_text(json.dumps(payload))
for mode in ('quick', 'full'):
    target = WORK/('worker-'+mode)
    proc = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'), '--request', str(request_file),
        '--output', str(target), '--save-mode', mode], capture_output=True, text=True)
    (WORK/(mode+'-terminal.txt')).write_text(proc.stdout+proc.stderr)
    status = json.loads((target/'status.json').read_text())
    check(mode+' failed batch exit', proc.returncode == 1)
    check(mode+' batch continues', [v['status'] for v in status['regions']] == ['failed', 'complete'])
    check(mode+' no AGES for rejected region', not list((target/'Mbspect').glob('Rejected*')))
    check(mode+' accepted inputs', (target/'Mbspect/Accepted_mbspect.txt').exists())
    check(mode+' Full-only combined spectrum', (target/'Mbspect/Accepted_logspec.txt').exists() == (mode == 'full'))
    check(mode+' no diagnostic spectrum products', not list(target.rglob('spectrum.txt')) and not list(target.rglob('*.npz')))
payload['regions'][1]['name'] = 'rejected'
request_file.write_text(json.dumps(payload))
proc = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'), '--request', str(request_file),
    '--output', str(WORK/'collision'), '--save-mode', 'full'], capture_output=True, text=True)
check('batch collision detected before output', proc.returncode != 0 and not (WORK/'collision').exists())

(WORK/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
(OUT/'latest-checks.json').write_text(json.dumps(dict(checks=len(report), evidence=str(WORK)), indent=2)+'\n')
print(f'{len(report)} M4 AGES checks passed. Evidence: {WORK}')
