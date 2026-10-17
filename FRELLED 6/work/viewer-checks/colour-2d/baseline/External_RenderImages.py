"""Standalone serial FITS worker. Never execute this module inside Blender."""
import argparse
import json
from pathlib import Path
import sys
import traceback


def run(request):
    if 'bpy' in sys.modules:
        raise RuntimeError('Run this helper with standalone Python, outside Blender.')
    import numpy as np
    from PIL import Image
    from fits_data import select_cube, compute_levels, scale_cube
    if request['version'] != 1:
        raise ValueError('Unsupported request version.')
    data, metadata = select_cube(request['source'])
    result = dict(version=1, success=True, source=request['source'], **metadata)
    if request['operation'] == 'levels':
        result['levels'] = compute_levels(data, request['lower'], request['upper'])
    elif request['operation'] == 'export':
        settings = request['settings']
        encoded = scale_cube(data, settings['low'], settings['high'], settings['log'])
        del data
        dest = Path(request['directory'])
        dest.mkdir(parents=True, exist_ok=True)
        projections = {}
        total = sum(encoded.shape)
        done = 0
        for projection, axis in [('XY', 0), ('XZ', 1), ('ZY', 2)]:
            paths = []
            for i in range(encoded.shape[axis]):
                filename = dest / f'{projection}_{i:05d}.png'
                Image.fromarray(np.flipud(np.take(encoded, i, axis=axis)).copy()).save(filename)
                paths.append(str(filename.resolve()))
                done += 1
                if done % 25 == 0:
                    print(f'Exporting slices: {done}/{total}', flush=True)
            projections[projection] = paths
        result.update(settings=settings, projections=projections)
    else:
        raise ValueError('Unknown operation.')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', required=True)
    parser.add_argument('--result', required=True)
    args = parser.parse_args()
    try:
        result = run(json.loads(Path(args.request).read_text(encoding='utf-8')))
    except Exception as exc:
        traceback.print_exc()
        result = dict(version=1, success=False, error=str(exc))
    path = Path(args.result)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, indent=2), encoding='utf-8')
    temporary.replace(path)
    return 0 if result['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
