"""Small inherited-path check through the maintained worker bootstrap."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
from worker_bootstrap import wait_for_start

parser = argparse.ArgumentParser()
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--result', type=Path, required=True)
parser.add_argument('--contained', action='store_true')
args = parser.parse_args()
if args.contained and not wait_for_start():
    raise RuntimeError('Missing ownership handshake')
spec = importlib.util.spec_from_file_location('work_paths', args.source / 'viewer/work_paths.py')
paths = importlib.util.module_from_spec(spec); spec.loader.exec_module(paths)
job = paths.job('profile-probe')
log = paths.directory('Logs') / (job.name+'.json')
result = dict(work=str(paths.root()), profile=os.environ['FRELLED_PROFILE_DIR'], job=str(job), log=str(log))
log.write_text(json.dumps(result)+'\n', encoding='ascii')
args.result.write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
