"""Compare a diagnostic Python spectrum against a MIRIAD three-column log."""
import argparse
import json
from pathlib import Path

import numpy as np


def compare(python_file, miriad_file):
    native, reference = [np.loadtxt(p, comments='#', ndmin=2) for p in (python_file, miriad_file)]
    if native.shape != reference.shape or native.shape[1] != 3:
        raise ValueError(f'Spectrum shapes differ or are not three-column: {native.shape}, {reference.shape}.')
    if not np.isfinite(native).all() or not np.isfinite(reference).all():
        raise ValueError('One spectrum contains non-finite values.')
    if not np.array_equal(native[:, 0], reference[:, 0]):
        raise ValueError('Channel numbers differ. Resolve selection before comparing intensity.')
    delta = native[:, 2]-reference[:, 2]
    peak = float(np.max(np.abs(reference[:, 2])))
    worst = int(np.argmax(np.abs(delta)))
    return dict(rows=len(delta), coordinate_max_abs=float(np.max(np.abs(native[:, 1]-reference[:, 1]))),
        intensity_max_abs=float(np.max(np.abs(delta))),
        intensity_rms_difference=float(np.sqrt(np.mean(delta**2))),
        worst_channel=float(reference[worst, 0]), reference_peak_abs=peak,
        max_difference_percent_of_peak=100*float(np.max(np.abs(delta)))/peak if peak else None,
        note='Diagnostic metrics only. Coordinate units, input headers and numerical rounding must be checked before acceptance.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, required=True)
    parser.add_argument('--miriad', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.python, args.miriad), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
