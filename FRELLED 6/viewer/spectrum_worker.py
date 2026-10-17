"""Standalone spectra: --request settings.json --output NEW_DIRECTORY.

Default saves numerical diagnostics. --save-mode quick/full saves AGES products.
"""
import argparse
from dataclasses import fields, replace
import json
from pathlib import Path
import sys
import types

import numpy as np

if __package__ in (None, ''):
    package = types.ModuleType('viewer')
    package.__path__ = [str(Path(__file__).parent)]
    sys.modules['viewer'] = package
    __package__ = 'viewer'

from .spectrum_science import SpectrumRequest, SpectrumResult, extract_spectrum, request_from_mbspect
from .spectrum_position import PositionFitError, legacy_warning_fallback
from .spectrum_terminal import measurement_lines, position_lines
from .spectrum_ages import product_name, save_ages
from .spectrum_plot import PlotEntry, automatic_plot, options_from_payload, show_graphical

FRELLED_DIRECTORY = Path(__file__).resolve().parents[1]


def graphical_preview(entries, directory, output):
    """Track preview failures separately from the already completed analyses."""
    path = output/'plot-preview-status.json'
    status = dict(status='opening' if entries else 'no_successful_regions',
                  regions=[entry.name for entry in entries])
    path.write_text(json.dumps(status, indent=2)+'\n', encoding='utf-8')
    if not entries:
        return True
    try:
        show_graphical(entries, directory)
    except Exception as exc:
        status.update(status='failed', error=str(exc))
        print('Graphical preview failed: '+str(exc), file=sys.stderr)
        success = False
    else:
        status['status'] = 'closed'
        success = True
    path.write_text(json.dumps(status, indent=2)+'\n', encoding='utf-8')
    return success


def save_result(result, directory):
    directory = Path(directory)
    arrays = {f.name: getattr(result, f.name) for f in fields(SpectrumResult)
              if isinstance(getattr(result, f.name), np.ndarray)}
    for i, item in enumerate(result.passes, 1):
        for key in ('used', 'retained', 'coefficients'):
            arrays[f'pass_{i}_{key}'] = item[key]
    np.savez_compressed(directory/'diagnostics.npz', **arrays)
    metadata = dict(result.metadata)
    metadata['measurements'] = result.measurements
    metadata['position_fit'] = result.position_fit
    metadata['baseline_passes'] = [dict(pass_number=i, rms=p['rms'], used=int(p['used'].sum()),
                                       retained=int(p['retained'].sum()))
                                   for i, p in enumerate(result.passes, 1)]
    (directory/'metadata.json').write_text(json.dumps(metadata, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    (directory/'measurements.json').write_text(json.dumps(dict(measurements=result.measurements,
        position_fit=result.position_fit), indent=2, allow_nan=False)+'\n', encoding='utf-8')
    np.savetxt(directory/'spectrum.txt', np.column_stack((result.channels, result.coordinates, result.residual)),
               fmt=['%d', '%.10e', '%.10e'],
               header=f'channel coordinate[{metadata["coordinate_unit"]}] residual[{metadata["intensity_unit"]}]')


def run_request(payload, request_path, output, *, save_mode='diagnostic', name=None, ages_directory=None,
                plot_mode='none', plot_directory=None, graphical_entries=None, output_name=None):
    """One region. Exceptions are recorded before a batch proceeds to the next."""
    output.mkdir(parents=True, exist_ok=False)
    (output/'request.json').write_text(json.dumps(payload, indent=2)+'\n', encoding='utf-8')
    plot_path = None
    try:
        payload = dict(payload)
        name = name or payload.pop('name', None) or 'Region'
        payload.pop('name', None)
        options = options_from_payload(payload.pop('plot', None), payload.get('mbspect'))
        if plot_mode not in ('none', 'graphical', 'png', 'postscript', 'graphical_png', 'graphical_postscript'):
            raise ValueError('Unknown plot mode.')
        # Relative source paths are relative to the saved request, never the shell.
        source = Path(payload['source'])
        if not source.is_absolute():
            source = (request_path.resolve().parent/source).resolve()
        payload['source'] = str(source)
        request = (request_from_mbspect(source, payload['mbspect']) if 'mbspect' in payload
                   else SpectrumRequest(**payload))
        result = extract_spectrum(request)
        entry = PlotEntry(name, result, options)
        file_mode = plot_mode.removeprefix('graphical_')
        if file_mode in ('png', 'postscript'):
            plot_path = automatic_plot(entry, file_mode, plot_directory or FRELLED_DIRECTORY, output_name)
        products = None
        if save_mode == 'diagnostic':
            save_result(result, output)
        else:
            products = save_ages(request, result, ages_directory or output/'Mbspect', output_name or name,
                                 mode=save_mode, legacy=payload.get('mbspect'),
                                 plotting=dict(mode=plot_mode, path=plot_path), region_label=name if output_name else None)
    except Exception as exc:
        if plot_path is not None:
            Path(plot_path).unlink(missing_ok=True)
        status = dict(status='failed', error=str(exc))
        if isinstance(exc, PositionFitError):
            status['position_fit'] = exc.diagnostics
            lines = position_lines(exc.diagnostics)
            lines.append('### Warning: '+str(exc))
            if legacy_warning_fallback(exc.diagnostics):
                lines.append('   *** Position error seems large - reverting to input coordinates for diagnostic measurements only ***')
                try:
                    diagnostic = extract_spectrum(replace(request, position_fit=False))
                    lines.extend(measurement_lines(diagnostic))
                    status['diagnostic_fallback'] = dict(
                        diagnostic_only=True, basis='original input coordinates',
                        position_zero_based=diagnostic.metadata['position_zero_based'],
                        measurements=diagnostic.measurements)
                except Exception as fallback_error:
                    lines.append('Diagnostic measurements unavailable: '+str(fallback_error))
                    status['diagnostic_fallback'] = dict(diagnostic_only=True, error=str(fallback_error))
            lines.append('Analysis status: failed. The rejected fit has not been accepted.')
            report = '\n'.join(lines)+'\n'
            status['terminal_report'] = report
            (output/'failure-diagnostics.txt').write_text(report, encoding='utf-8')
            print(report, end='', flush=True)
        (output/'status.json').write_text(json.dumps(status, indent=2, allow_nan=False)+'\n')
        if not isinstance(exc, PositionFitError):
            print(f'Spectrum extraction failed: {exc}', file=sys.stderr)
        return status
    status = dict(status='complete', channels=len(result.channels), position_fit=result.position_fit,
                  position_zero_based=result.metadata['position_zero_based'])
    status['measurements'] = result.measurements
    status['plotting'] = dict(mode=plot_mode, path=plot_path)
    if plot_mode.startswith('graphical') and graphical_entries is not None:
        graphical_entries.append(entry)
    if products is not None:
        status.update(save_mode=save_mode, products=products)
    status['terminal_report'] = '\n'.join(position_lines(result.position_fit)+measurement_lines(result))
    (output/'status.json').write_text(json.dumps(status, indent=2)+'\n')
    print(status['terminal_report'], flush=True)
    print(f'Extracted {len(result.channels)} channels. Results: {output.resolve()}')
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--save-mode', choices=('diagnostic', 'quick', 'full'), default='diagnostic')
    parser.add_argument('--name', help='Single-region AGES filename stem. Defaults to the request name or Region.')
    parser.add_argument('--plot-mode', choices=('graphical', 'png', 'postscript', 'none', 'graphical_png', 'graphical_postscript'), default='none')
    parser.add_argument('--plot-directory', type=Path, default=FRELLED_DIRECTORY,
                        help='Automatic plot destination and initial Save As directory. Defaults to FRELLED 6.')
    args = parser.parse_args()
    payload = json.loads(args.request.read_text(encoding='utf-8-sig'))
    entries = []
    plot_kwargs = dict(plot_mode=args.plot_mode, plot_directory=args.plot_directory,
                       graphical_entries=entries)
    if 'regions' not in payload:
        status = run_request(payload, args.request, args.output, save_mode=args.save_mode,
                             name=args.name, **plot_kwargs)
        if args.plot_mode.startswith('graphical'):
            if not graphical_preview(entries, args.plot_directory, args.output):
                return 2
        return int(status['status'] != 'complete')
    regions = payload['regions']
    if not isinstance(regions, list) or not regions:
        raise ValueError('Batch regions must be a nonempty list of request objects.')
    if args.name:
        raise ValueError('Use individual region names in a batch request.')
    if args.save_mode != 'diagnostic' or args.plot_mode.removeprefix('graphical_') in ('png', 'postscript'):
        names = [product_name(item.get('name', f'Region {i}')) for i, item in enumerate(regions, 1)]
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError('Batch output filenames collide. Use distinct region names.')
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output/'request.json').write_text(json.dumps(payload, indent=2)+'\n', encoding='utf-8')
    statuses = []
    for i, item in enumerate(regions, 1):
        item = dict(item)
        name = item.pop('name', f'Region {i}')
        status = run_request(item, args.request, args.output/f'region-{i:04d}',
                             save_mode=args.save_mode, name=name, ages_directory=args.output/'Mbspect',
                             **plot_kwargs)
        statuses.append(dict(name=name, directory=f'region-{i:04d}', **status))
    failed = any(s['status'] != 'complete' for s in statuses)
    (args.output/'status.json').write_text(json.dumps(dict(status='partial_failure' if failed else 'complete',
        regions=statuses), indent=2, allow_nan=False)+'\n', encoding='utf-8')
    if args.plot_mode.startswith('graphical'):
        if not graphical_preview(entries, args.plot_directory, args.output):
            return 2
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
