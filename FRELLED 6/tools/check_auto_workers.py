"""CPU-count boundaries and a real default-worker M33 export/cancellation."""
from pathlib import Path
import hashlib
import json
import re
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from PIL import Image
from regression_paths import work, input_fits

ROOT = Path(__file__).resolve().parents[1]
OUT = work('viewer-checks/auto-workers')
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import jobs, worker_config as config, project_folder
from viewer.fits_data import select_cube, scale_cube
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
checks = []


def check(name, value):
    assert value, name
    checks.append(name)


boundaries = {}
for available, expected in [(1, 1), (2, 1), (3, 1), (4, 2), (8, 6), (12, 10)]:
    with patch.object(config.os, 'process_cpu_count', return_value=available):
        check(f'{available} available CPUs choose {expected} workers',
              config.default_workers() == config.worker_count({}) == expected)
        check(f'{available} CPU process caps', config.process_limit(dict(operation='export')) ==
              (1 if expected == 1 else expected+1) and config.process_limit(dict(operation='levels')) == 1)
        boundaries[str(available)] = expected
for fallback, expected in [(None, 1), (1, 1), (8, 6)]:
    with patch.object(config.os, 'process_cpu_count', return_value=None), patch.object(config.os, 'cpu_count', return_value=fallback):
        check(f'CPU detection fallback {fallback}', config.default_workers() == expected)
for invalid in (0, -1, True, 1.5, '2'):
    try:
        config.worker_count(dict(workers=invalid))
    except ValueError:
        checks.append('Reject invalid worker count '+repr(invalid))
    else:
        raise AssertionError(invalid)
check('Explicit one-worker override is retained', config.worker_count(dict(workers=1)) == 1)

# No worker override here: exercise the real policy on this machine.
scene.frelled.filepath = str(input_fits('M33.fits'))
scene.frelled.data_min, scene.frelled.data_max = .001, 1.
scene.frelled_encoding.encoding = 'LOG'
scene.frelled_encoding.storage = 'PNG16'
for axis in ('xy', 'xz', 'zy'):
    setattr(scene.frelled, 'export_'+axis, True)
    setattr(scene.frelled, 'import_'+axis, False)
jobs.start_job(scene, 'export')
job = jobs.active
requested = job['request']['workers']
check('Real export requests the automatic worker count', requested == config.default_workers() and job['process'] is not None)
deadline = time.monotonic()+120
while jobs.active:
    assert time.monotonic() < deadline, 'M33 export timed out'
    jobs.poll_job()
    time.sleep(.01)
check('Real automatic export completes', scene.frelled.status != 'Operation failed')
text = (job['scratch']/'worker.log').read_text()
match = re.search(r'Worker PIDs: (.*)', text)
observed = [int(pid.strip()) for pid in match[1].split(',')] if match else []
check('Actual pool matches the requested worker count', len(observed) == (requested if requested > 1 else 0))
manifest = job['coverage']
data, _ = select_cube(manifest['source'])
settings = manifest['settings']
expected = scale_cube(data, settings['low'], settings['high'], settings['log'], 'PNG16')
count = 0
hashes = {}
for projection, paths in manifest['projections'].items():
    axis = {'XY': 0, 'XZ': 1, 'ZY': 2}[projection]
    for i, path in enumerate(paths):
        with Image.open(path) as image:
            assert np.array_equal(np.asarray(image), np.flipud(np.take(expected, i, axis=axis))), path
        hashes[path] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        count += 1
check('All 650 M33 slice images match expected oriented pixels', count == 650)
scene.frelled.data_min = .00112345
jobs.start_job(scene, 'export')
job = jobs.active
check('Cancellation uses a fresh export worker', job is not None and job['process'] is not None)
tree = job['tree']
deadline = time.monotonic()+30
while requested > 1 and 'Worker PIDs:' not in (job['scratch']/'worker.log').read_text(errors='replace'):
    assert time.monotonic() < deadline
    time.sleep(.005)
recorded = []
close = tree.close


def checked_close():
    recorded.append(tree.counts()[0])
    close()


tree.close = checked_close
jobs.cancel_job()
check('Production cancellation leaves zero owned processes', recorded == [0] and job['process'].poll() is not None and jobs.active is None)
check('Cancellation removes scalar scratch data', not (job['directory']/'scalar-working.npy').exists())
check('Cancellation preserves all completed project PNGs', all(Path(path).is_file() and
      hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest for path, digest in hashes.items()))
(OUT/'checks.json').write_text(json.dumps(dict(success=True, checks=checks, boundaries=boundaries,
    available_cpus=config.os.process_cpu_count(), workers=requested, pool_pids=observed,
    exact_m33_slices=count), indent=2)+'\n')
viewer.unregister()
print('AUTO_WORKER_CHECKS_PASSED', requested, len(checks), flush=True)
