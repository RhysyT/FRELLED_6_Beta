"""Isolated bounded lookup checks, with disk accounting for this task only."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing/LI1'
BLENDER = REPO.parent/'blender-5.2.1-windows-x64/blender.exe'
PYTHON = BLENDER.parent/'5.2/python/bin/python.exe'


def size():
    total, longest = 0, 0
    for directory, _, names in os.walk(ROOT):
        for name in names:
            path = Path(directory)/name
            try:
                total += path.stat().st_size
            except FileNotFoundError:
                continue  # Workers publish completed directories by renaming them.
            longest = max(longest, len(str(path)))
    return total, longest


def run(kind, label):
    allowed = {'production': 'check_production_lookup.py', 'encoding': 'check_stage29_encoding.py',
               'gui': 'review_production_lookup.py', 'animation': 'check_production_lookup_animation.py',
               'panel': 'review_lookup_panel.py', 'save': 'check_lookup_resave.py'}
    gui = kind in ('gui', 'panel')
    script = REPO/'tools'/allowed[kind]
    job = ROOT/label
    if job.exists(): raise FileExistsError(job)
    expected = job/'w/Jobs/export'/('a'*32)/('b'*64)/'ZY_000299.png'
    assert len(str(expected)) < 240, str(expected)
    spec = importlib.util.spec_from_file_location('lookup_profile', REPO/'FRELLED 6/launch_profile.py')
    profile = importlib.util.module_from_spec(spec); spec.loader.exec_module(profile)
    env = profile.environment(job/'p')
    profile.choose_workspace(job/'p', job/'s')
    env.update(FRELLED_WORK_DIR=str(job/'w'), FRELLED_IMAGE_REPOSITORY=str(job/'r'),
               FRELLED_BLENDER=str(BLENDER), FRELLED_LOOKUP_AUDIT_ROOT=str(job),
               FRELLED_TEST_PYTHON=str(PYTHON))
    # Historical encoding check asserts this exact work/config relation.
    if kind == 'encoding':
        (job/'w/config').mkdir(parents=True)
        env['BLENDER_USER_CONFIG'] = str(job/'w/config')
    command = ([str(PYTHON), '-B', str(script)] if kind == 'animation' else
               [str(BLENDER), '--factory-startup', '--enable-autoexec' if gui else '--disable-autoexec',
                *(['--enable-event-simulate', '--window-geometry', '40', '40', '1500', '1000'] if gui else ['--background']),
                '--python-exit-code', '1', '--python', str(script)])
    log = job/'run.log'
    print('Lookup job: '+str(job), flush=True)
    print('Expected ordinary path upper sample: '+str(len(str(expected))), flush=True)
    with log.open('w', encoding='utf-8') as stream:
        process = subprocess.Popen(command, env=env, stdout=stream, stderr=subprocess.STDOUT)
        last_size, alerted = 0, False
        while process.poll() is None:
            time.sleep(2)
            total, longest = size()
            if total > 5_000_000_000 and not alerted:
                print('OUTPUT_ALERT: new task output exceeds 5 GB. Pause further checks.', flush=True)
                alerted = True
            if time.monotonic()-last_size > 30:
                print(f'OUTPUT_BYTES {total}; longest actual path {longest}', flush=True)
                last_size = time.monotonic()
    total, longest = size()
    if gui:
        report = job/('w/gui/checks.json' if kind == 'gui' else 'w/panel/checks.json')
        if not report.is_file() or not json.loads(report.read_text())['passed']:
            process.returncode = process.returncode or 1
    result = dict(kind=kind, label=label, exit_code=process.returncode, output_bytes=total,
                  longest_actual_path=longest, expected_path_sample=len(str(expected)), log=str(log))
    (job/'run.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    if process.returncode:
        print(log.read_text(encoding='utf-8', errors='replace')[-6500:])
    return process.returncode


if __name__ == '__main__':
    raise SystemExit(run(*sys.argv[1:]))
