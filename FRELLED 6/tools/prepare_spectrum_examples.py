"""Build the three M2 comparison requests and Python outputs for Rhys."""
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import extract_spectrum, request_from_mbspect
from viewer.spectrum_worker import save_result

OUT = ROOT/'work/spectral-extraction/examples'
cases = [
    ('01_M33_point', 'FRELLED_v5.0.2_reference/M33.fits',
     dict(coord='1:34:0.0,30:40:0.0', width='25,25', yaxis='point',
          xrange='-2309.63,1690.37', hann='1', order='-1', mask='-376.81,-242.46')),
    ('02_Virgo_sum_radio', 'MiriadReference/AGESVC1_Virgo_h3_p2.fits',
     dict(coord='12:48:20.76,8:28:30.72', width='23,23', xaxis='radio', yaxis='sum',
          xrange='400,2800', hann='5', order='-2', mask='680,1350')),
    ('03_Virgo_average_frequency', 'MiriadReference/AGESVC1_Virgo_h3_p2.fits',
     dict(coord='12:13:0.29,7:2:40.11', width='13,13', xaxis='frequency', yaxis='average',
          xrange='1407,1418', hann='3', order='-0', mask='1409.2,1412.0')),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    instructions = ['# M2: three independent MIRIAD comparison runs', '',
        'Run these in a fresh working directory containing the MIRIAD cubes, or replace',
        'the `in=` paths. If conversion is needed, use MIRIAD `fits op=xyin` on the exact',
        'FITS files listed below. In particular, use the original **300 x 270 x 80 M33**,',
        'not `AGESM33_Smaller.fits`. Do not resample, regrid or change beam/rest headers.', '',
        'All commands omit position fitting and measurements. `log=` writes the',
        'three-column spectrum directly. No graphical device or AGES wrapper is needed.',
        'Use fresh log filenames, since MIRIAD refuses an existing log.', '',
        'Coordinates and masks are in km/s except case 3, where they are in **MHz**.',
        'Negative `order` selects baseline-subtracted display. `order=-0` explicitly',
        'enables a constant baseline. It must not be omitted or changed to a blank.', '']
    summary = []
    for name, relative, parameters in cases:
        directory = OUT/name
        directory.mkdir(exist_ok=True)
        source = ROOT.parent/relative
        payload = dict(source='../../../../../'+relative, mbspect=parameters)
        (directory/'request.json').write_text(json.dumps(payload, indent=2)+'\n')
        result = extract_spectrum(request_from_mbspect(source, parameters))
        save_result(result, directory)
        mir = 'M33.mir' if name.startswith('01') else 'AGESVC1_Virgo_h3_p2.mir'
        log = name+'_mbspect.txt'
        command = 'mbspect in='+mir+' '+' '.join(k+'='+v for k, v in parameters.items())+' log='+log
        (directory/'mbspect-command.txt').write_text(command+'\n')
        instructions += ['## '+name, '', f'FITS input: `{relative}`.', '', '```text', command, '```', '',
                         f'Python output: [{name}/spectrum.txt]({name}/spectrum.txt).', '',
                         f'Expected {len(result.channels)} rows, channels {result.channels[0]} through {result.channels[-1]}.', '']
        summary.append(dict(name=name, rows=len(result.channels), first=int(result.channels[0]),
                            last=int(result.channels[-1]), units=result.metadata['intensity_unit'],
                            coordinate_unit=result.metadata['coordinate_unit']))
    instructions += ['## Return for comparison', '',
        'Return the three `*_mbspect.txt` files, plus console output if there are warnings.',
        'The MIRIAD version and converted cube header (`prthd`) are helpful if results differ.',
        'Compare matching channel numbers and coordinates first, then intensities.',
        'Percentage errors near zero are misleading, so report absolute differences,',
        'RMS differences and differences relative to peak absolute intensity as well.', '',
        '`FRELLED 6/tools/compare_spectra.py --python <spectrum.txt> --miriad <log.txt>`',
        'produces those metrics with the bundled Python interpreter.', '',
        'These are diagnostic text products. AGES log formatting and parameter measurements',
        'remain later milestones. No numerical acceptance is implied for cases 2 and 3',
        'until the new MIRIAD runs have been compared.', '']
    (OUT/'README.md').write_text('\n'.join(instructions))
    (OUT/'cases.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
