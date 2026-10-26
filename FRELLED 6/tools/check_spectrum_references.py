"""Compare M2 against immutable historical spectra, without running MIRIAD.

Sum examples may bypass position fitting because its result does not enter Sum
extraction. Do not do this for Point examples with position fitting enabled.
"""
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import hashlib
import json
import re
import sys
import types

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import extract_spectrum, request_from_mbspect
from viewer.spectrum_worker import save_result

OUT = check_work('spectral-extraction/references')


def fixture_path(relative):
    return check_input(Path(relative).name) if relative.endswith('.fits') else ROOT.parent/relative


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
    # Hash all original fixture inputs against M0 before relying on them.
    for fixture in manifest['fixtures']:
        if '--m33-only' in sys.argv and not Path(fixture['path']).name.startswith('M33'): continue
        with (fixture_path(fixture['path'])).open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == fixture['sha256'], fixture['path']
    summary = {}
    for name in ('M33TestOne', 'VirgoGalaxyTestFour', 'VirgoGalaxyTestTwo', 'VirgoGalaxyTestThree'):
        fixture = next(f for f in manifest['fixtures'] if f['path'].endswith(name+'_001_logspec.txt'))
        if '--m33-only' in sys.argv and not name.startswith('M33'): continue
        parameters = dict(fixture['parameters'])
        omitted_position_fit = 'posfit' in parameters['options']
        if omitted_position_fit:
            assert parameters['yaxis'] == 'sum'
            parameters['options'] = 'measure'
        request = request_from_mbspect(fixture_path(fixture['fits']), parameters)
        result = extract_spectrum(request)
        reference = np.loadtxt(fixture_path(fixture['path']))
        assert np.array_equal(reference[:, 0], result.channels)
        delta = result.residual.astype(float)-reference[:, 2]
        axis_delta = result.coordinates.astype(float)-reference[:, 1]
        scale = float(np.max(np.abs(reference[:, 2])))
        # Printed 1pe*.5 intensity rounding plus eight float32 epsilons of
        # peak amplitude for arithmetic. Coordinates have nine decimal digits
        # in the fixtures. These are regression budgets, not a blanket 1% gate.
        intensity_printing = .5*10.**(np.floor(np.log10(np.maximum(np.abs(reference[:, 2]), 1e-30)))-5)
        coordinate_printing = .5*10.**(np.floor(np.log10(np.maximum(np.abs(reference[:, 1]), 1e-30)))-9)
        intensity_budget = intensity_printing+8*np.finfo(np.float32).eps*scale
        coordinate_budget = coordinate_printing+np.abs(np.spacing(result.coordinates))
        assert np.all(np.abs(delta) <= intensity_budget), name+' intensity regression'
        assert np.all(np.abs(axis_delta) <= coordinate_budget), name+' coordinate regression'
        text = (fixture_path(fixture['path'])).read_text()
        count = int(re.search(r'#FN\s+\(\s*(\d+) out of', text).group(1))
        assert int(result.baseline_fit_used.sum()) == count, name+' baseline membership count'
        item = dict(channels=len(result.channels), coordinate_max_abs=float(np.max(np.abs(axis_delta))),
                    intensity_max_abs=float(np.max(np.abs(delta))),
                    intensity_rms_difference=float(np.sqrt(np.mean(delta**2))),
                    intensity_max_abs_over_peak=float(np.max(np.abs(delta))/scale),
                    position_zero_based=result.metadata['position_zero_based'],
                    baseline_fit_count=int(result.baseline_fit_used.sum()),
                    baseline_retained_count=int(result.baseline_retained.sum()),
                    baseline_rms=result.metadata['baseline_rms'],
                    precision_budget_passed=True,
                    sum_position_fit_omitted=omitted_position_fit)
        summary[name] = item
        directory = OUT/name
        directory.mkdir(exist_ok=True)
        save_result(result, directory)
        np.savetxt(directory/'comparison.txt', np.column_stack((reference, result.coordinates,
                    result.residual, axis_delta, delta)), fmt='%.12e',
                    header='channel reference_coordinate reference_intensity python_coordinate python_intensity coordinate_delta intensity_delta')
    (OUT/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
