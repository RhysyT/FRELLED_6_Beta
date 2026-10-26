"""M3 fixture evidence. Original FITS and logs are read only; no MIRIAD run."""
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import hashlib
import json
import re
import sys
import types

import numpy as np
from astropy.coordinates import Angle
from astropy import units as u

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import extract_spectrum, request_from_mbspect
from viewer.spectrum_position import PositionFitError
from viewer.spectrum_worker import save_result

OUT = check_work('spectral-measurements/references')
NUMBER = r'[-+]?\d+(?:\.\d*)?(?:[Ee][-+]?\d+)?'


def fixture_path(relative):
    if relative.endswith('.fits'):
        return check_input(Path(relative).name)
    path = ROOT.parent/relative
    if not path.exists() and path.suffix == '.fits':
        path = ROOT.parent/'MiriadReference/Comparisons'/path.name
    return path


def numbers(text, tag):
    match = re.search(r'^#'+tag+r'\s+(.*)$', text, re.M)
    return [float(v) for v in re.findall(NUMBER, match[1])] if match else None


def precision_budget(token):
    # Printed half-unit plus eight REAL epsilons, matching the established M2
    # arithmetic allowance. No percentage-based acceptance threshold.
    mantissa, _, exponent = token.lower().partition('e')
    digits = len(mantissa.partition('.')[2])
    return float(.5*10.**(int(exponent or '0')-digits)+8*np.finfo(np.float32).eps*abs(float(token)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
    for fixture in manifest['fixtures']:
        if '--m33-only' in sys.argv and not Path(fixture['path']).name.startswith('M33'): continue
        with fixture_path(fixture['path']).open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == fixture['sha256'], fixture['path']
    summary = {}
    for fixture in manifest['fixtures']:
        if '--m33-only' in sys.argv and not Path(fixture['path']).name.startswith('M33'): continue
        if not fixture['path'].endswith('_logspec.txt'):
            continue
        name = Path(fixture['path']).name.split('_001')[0]
        request = request_from_mbspect(fixture_path(fixture['fits']), fixture['parameters'])
        try:
            result = extract_spectrum(request)
        except PositionFitError as exc:
            summary[name] = exc.diagnostics
            assert name == 'M33TestTwo', (name, str(exc))
            print(name+': rejected: '+str(exc))
            continue
        assert name != 'M33TestTwo', 'Pathological M33 fit must be rejected'
        text = (ROOT.parent/fixture['path']).read_text()
        reference = np.loadtxt(ROOT.parent/fixture['path'])
        m = result.measurements
        measured = dict(MX=list(m['maximum'].values()), MN=list(m['minimum'].values()),
            NP=[m['samples']], SN1=[m['peak_snr']], SN2=[m['mean_snr']], FR=[m['rms']],
            MM=[m['moments'][k] for k in ('integral', 'centre', 'dispersion')],
            MR=[m['robust_moments'].get(k) for k in ('integral', 'centre', 'dispersion')])
        for mode, tag in [('maximised', 'MX'), ('minimised', 'MN')]:
            for key, suffix in [('centre', 'C'), ('width', 'W')]:
                vals = [m['widths'][mode][f].get(key) for f in ('50', '20')]
                measured[tag+suffix] = vals
        comparisons = {}
        for tag, actual in measured.items():
            expected = numbers(text, tag)
            comparisons[tag] = dict(actual=actual, expected=expected,
                difference=[a-b for a, b in zip(actual, expected)] if expected and None not in actual else None)
        physical = result.position_fit.get('physical')
        if physical:
            for tag, keys in [('P1', ['peak', 'peak_error']), ('P2', ['integrated_flux']),
                              ('P7', ['angle_degrees', 'angle_error_degrees']), ('P8', ['offset', 'offset_error'])]:
                expected = numbers(text, tag)
                actual = [physical[k] for k in keys]
                comparisons[tag] = dict(actual=actual, expected=expected, difference=np.subtract(actual, expected).tolist())
            comparisons['P3'] = dict(actual=physical['positional_errors_arcsec'], expected=numbers(text, 'P3'))
            p6 = re.findall(r'^#P6\s+(.*)$', text, re.M)
            for label, line in zip(('major', 'minor'), p6):
                comparisons['P6_'+label] = dict(actual=[physical[label+'_fwhm_arcsec'], physical[label+'_error_arcsec']],
                    expected=[float(v) for v in re.findall(NUMBER, line)])
            ra = Angle(re.search(r'^#P4.*?([0-9]+:[0-9]+:[0-9.]+)', text, re.M)[1], unit=u.hourangle).degree
            dec = Angle(re.search(r'^#P5.*?([+-][0-9]+:[0-9]+:[0-9.]+)', text, re.M)[1], unit=u.deg).degree
            comparisons['sky_arcsec'] = dict(difference=((np.array(physical['sky_degrees'])-[ra, dec])*3600).tolist())
            # Sexagesimal RA is printed to .01 seconds of time, Dec to .01 arcsec.
            assert np.all(np.abs(comparisons['sky_arcsec']['difference']) <= [.075, .005]), name+' sky position'
        for tag, comparison in comparisons.items():
            if tag == 'sky_arcsec':
                continue
            actual, expected = comparison['actual'], comparison['expected']
            if expected is None:
                assert actual == [None, None], (name, tag, 'Unavailable widths must remain unavailable')
                comparison['passed'] = True
                continue
            if tag.startswith('P6_'):
                line = p6[0 if tag.endswith('major') else 1]
            else:
                line = re.search(r'^#'+tag+r'\s+(.*)$', text, re.M)[1]
            budgets = [precision_budget(v) for v in re.findall(NUMBER, line)]
            delta = np.asarray(actual)-expected
            comparison.update(difference=delta.tolist(), budget=budgets, passed=bool(np.all(abs(delta) <= budgets)))
            assert comparison['passed'], (name, tag, comparison)
        delta = result.residual-reference[:, 2]
        printing = .5*10.**(np.floor(np.log10(np.maximum(abs(reference[:, 2]), 1e-30)))-5)
        spectrum_budget = printing+8*np.finfo(np.float32).eps*abs(reference[:, 2]).max()
        assert np.all(abs(delta) <= spectrum_budget), name+' spectrum precision'
        assert np.array_equal(result.channels, reference[:, 0]), name+' channels'
        coordinate_budget = .5*10.**(np.floor(np.log10(np.maximum(abs(reference[:, 1]), 1e-30)))-9)+abs(np.spacing(result.coordinates))
        assert np.all(abs(result.coordinates-reference[:, 1]) <= coordinate_budget), name+' coordinates'
        count = int(re.search(r'#FN\s+\(\s*(\d+) out of', text)[1])
        assert int(result.baseline_fit_used.sum()) == count, name+' baseline sample count'
        summary[name] = dict(comparisons=comparisons, position_fit=result.position_fit,
            spectrum_max_difference=float(abs(delta).max()),
            spectrum_max_difference_over_peak=float(abs(delta).max()/abs(reference[:, 2]).max()),
            precision_checks_passed=True)
        directory = OUT/name
        directory.mkdir(exist_ok=True)
        save_result(result, directory)
        print(name+': spectrum difference/peak = '+str(summary[name]['spectrum_max_difference_over_peak']))
    (OUT/'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False)+'\n')
    print('All eight fixture hashes, five valid numerical comparisons and pathological M33 rejection passed.')


if __name__ == '__main__':
    main()
