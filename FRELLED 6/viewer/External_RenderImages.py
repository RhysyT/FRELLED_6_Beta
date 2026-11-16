# Convert a cube to PNG images, using PIL instead of matplotlib.
# Must be run externally ! Uses the "parmap" module, which automatically handles
# using multiple arguments with multiprocessing, but cannot be used inside Blender.
#
# Adapted from FRELLED 5.0.2 FRELLEDScripts/External_RenderImages.py. The relevant
# layout is retained: read operations, choose projections, load FITS, calibrate,
# export individual slices, then run the guarded parmap projection loop.
#
# FRELLED 6: PNGs store 16-bit scalars, not baked colours/transparency. The legacy
# custom colourbar section and scheme order live in palettes.py; Blender applies
# them live. A future opaque 2D material reads these SAME scalar images.
# Sparse indices preserve original coordinates; colours and opacity are live shaders.

import argparse
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import traceback

if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start

import numpy
from PIL import Image
import parmap
from fits_data import select_cube, compute_levels, scale_cube, auto_levels, automatic_policy, celestial_wcs
import scalar_encoding
from worker_config import worker_count, process_limit
import sampling

# Only definitions at module scope: Windows spawn imports this module again.
image = None
PROJECTIONS = {'XY': 0, 'XZ': 1, 'ZY': 2}
BATCH_TIMEOUT = 120


class HiddenSpawnAPI:
    """Local adapter for CPython's Windows multiprocessing spawn module.

    CPython 3.13 passes creationflags=0; Blender bundles no pythonw.exe. Adapt
    only that module's API reference, not the global _winapi or Blender process.
    Keep this adapter covered by the process-count/startup checks when upgrading.
    """
    def __init__(self, api):
        self.api = api

    def __getattr__(self, name):
        return getattr(self.api, name)

    def CreateProcess(self, app, command, pa, ta, inherit, flags, env, cwd, startup):
        return self.api.CreateProcess(app, command, pa, ta, inherit,
                                      flags | 0x08000000, env, cwd, startup)


def open_scalar_array(filename):
    global image
    image = numpy.load(filename, mmap_mode='r')


def export(i, slicedir, usefile, storage='PNG16'):
    proj = slicedir
    # First, extract the current slice. The single shared array is already
    # calibrated to the chosen range; workers never read another FITS copy.
    if proj == 'XY':
        aimslice = image[i, :, :]
    elif proj == 'XZ':
        aimslice = image[:, i, :]
    elif proj == 'ZY':
        aimslice = image[:, :, i]
    else:
        raise ValueError('Unknown projection')

    # HERE FLIP IMAGE VERTICALLY. FRELLED 6's accepted UV convention requires
    # this in the PNG (the old script instead handled it in Blender textures).
    filename = Path(usefile) / f'{proj}_{i:05d}{scalar_encoding.FORMATS[storage][1]}'
    pixels = numpy.flipud(aimslice).copy()
    if storage in ('TIFF32', 'EXR32'):
        import OpenImageIO as oiio
        spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], 1, oiio.FLOAT)
        spec.channelnames = ['Y']
        spec.attribute('compression', 'zip')
        output = oiio.ImageOutput.create(str(filename))
        if not output or not output.open(str(filename), spec):
            raise RuntimeError('Cannot create scalar image: ' + str(filename))
        try:
            if not output.write_image(pixels[..., None]):
                raise RuntimeError(output.geterror())
        finally:
            output.close()
    else:
        Image.fromarray(pixels).save(filename)
    return str(filename.resolve())


def export_projections(array_path, dest, shape, workers, coverage=None, storage='PNG16'):
    global image
    projections = {}
    pool = None
    done = 0
    coverage = sampling.indices(shape) if coverage is None else coverage
    total = sum(map(len, coverage.values()))
    spawn_module = None
    try:
        if workers > 1:
            # Windows spawn otherwise starts console python.exe with flags=0,
            # which can create a console window/conhost despite our hidden parent.
            if os.name == 'nt':
                from multiprocessing import popen_spawn_win32 as spawn_module
                original_api = spawn_module._winapi
                spawn_module._winapi = HiddenSpawnAPI(original_api)
            pool = multiprocessing.get_context('spawn').Pool(
                processes=workers, initializer=open_scalar_array, initargs=(str(array_path),))
            original_workers = tuple(pool._pool)
            print('Worker PIDs: ' + ', '.join(str(p.pid) for p in original_workers), flush=True)
        else:
            open_scalar_array(array_path)

        # We can now generate a list of projections to export.
        projlist = list(coverage)
        for proj in projlist:
            slicens = coverage[proj]
            paths = []
            for start in range(0, len(slicens), 25):
                batch = slicens[start:start+25]
                if pool is None:
                    paths.extend(parmap.map(export, batch, proj, str(dest), storage, pm_parallel=False))
                else:
                    # Async parmap lets the coordinator detect a dead worker or
                    # stalled batch instead of waiting forever inside map().
                    pending = parmap.map_async(export, batch, proj, str(dest), storage,
                                               pm_pool=pool, pm_chunksize=1)
                    deadline = time.monotonic() + BATCH_TIMEOUT
                    while True:
                        if any(p.exitcode is not None for p in original_workers):
                            raise RuntimeError('An image worker exited unexpectedly; export aborted')
                        if time.monotonic() > deadline:
                            raise TimeoutError('Image export batch exceeded 120 seconds')
                        try:
                            paths.extend(pending.get(timeout=.1))
                            break
                        except multiprocessing.TimeoutError:
                            pass
                done += len(batch)
                print(f'Exporting slices: {done}/{total}', flush=True)
            projections[proj] = paths
        if pool:
            pool.close(); pool.join(); pool = None
        return projections
    finally:
        if pool:
            pool.terminate(); pool.join()
        if spawn_module:
            spawn_module._winapi = original_api
        if image is not None:
            image._mmap.close()
            image = None


def run(request):
    if 'bpy' in sys.modules:
        raise RuntimeError('Run this helper with standalone Python, outside Blender')
    if request['version'] not in (1, 2):
        raise ValueError('Unsupported request version')
    workers = worker_count(request)
    # Load the primary FITS file. The modern selector also handles supported
    # image extensions and FITS scaling, and always closes the source file.
    data, metadata = select_cube(request['source'])
    result = dict(version=request['version'], success=True, source=request['source'], **metadata)
    if request['operation'] == 'levels':
        result['levels'] = auto_levels(data) if request.get('auto_import') else compute_levels(data, request['lower'], request['upper'])
        if request.get('auto_import'):
            result['automatic'] = automatic_policy(data, celestial_wcs(request['source'], metadata))
        return result
    if request['operation'] != 'export':
        raise ValueError('Unknown operation')

    # BASIC PROCEDURE
    # First calibrate the image to our chosen dmin,dmax range (values equal to
    # dmin are set to zero and values equal to dmax are set to 1).
    # Log boost factors and clipping use the accepted fits_data.scale_cube.
    settings = request['settings']
    storage = request.get('storage', 'PNG16')
    encoded = scale_cube(data, settings['low'], settings['high'], settings['log'], storage)
    del data
    # Create the image directory. JSON uses explicit paths, so neither the
    # coordinator nor its imported workers change the working directory.
    dest = Path(request['directory'])
    dest.mkdir(parents=True, exist_ok=True)
    array_path = dest / 'scalar-working.npy'
    try:
        numpy.save(array_path, encoded, allow_pickle=False)
        del encoded
        coverage = sampling.requested_indices(metadata['shape'], request)
        projections = export_projections(array_path, dest, metadata['shape'], workers, coverage, storage)
        result.update(settings=settings, projections=projections)
        if request['version'] == 2:
            result.update(indices=coverage, encoding=scalar_encoding.FORMATS[storage][0], storage=storage,
                          sparse_factor=request.get('sparse_factor', 0))
        return result
    finally:
        # Forced termination is cleaned by the launcher after the tree exits.
        array_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--request', required=True)
    parser.add_argument('--result', required=True)
    parser.add_argument('--contained', action='store_true')
    args = parser.parse_args()
    # Standalone use receives the same containment as a Blender launch. This
    # wrapper owns the job; the contained child does the actual scientific work.
    if not args.contained:
        from process_tree import ProcessTree
        from runtime_locations import worker_command
        request = json.loads(Path(args.request).read_text(encoding='utf-8'))
        tree = ProcessTree(process_limit(request))
        try:
            process = tree.start(worker_command('External_RenderImages.py',
                                  '--request', args.request, '--result', args.result), None)
            return process.wait()
        finally:
            tree.close()
            (Path(request['directory'])/'scalar-working.npy').unlink(missing_ok=True)
    try:
        if not wait_for_start():
            raise RuntimeError('Exporter containment handshake was not received')
        # Read in all the operations from the file. Replaces OperationsFile.txt
        # with the current versioned JSON protocol; no import-time file access.
        request = json.loads(Path(args.request).read_text(encoding='utf-8'))
        print(f'Coordinator PID: {os.getpid()}; Python: {sys.executable}', flush=True)
        result = run(request)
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
