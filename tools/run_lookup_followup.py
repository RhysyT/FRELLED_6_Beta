"""Isolated follow-up checks with combined check/package output accounting."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing/LF1'
BLENDER = REPO.parent/'blender-5.2.1-windows-x64/blender.exe'


def size():
    total, longest = 0, 0
    for directory, _, files in os.walk(ROOT):
        for name in files:
            path = Path(directory)/name
            try: total += path.stat().st_size
            except FileNotFoundError: continue
            longest = max(longest, len(str(path)))
    return total, longest


def run(kind, label):
    script = REPO/'tools'/dict(inspect='inspect_lookup_followup.py',
        science='check_lookup_followup.py', native='check_lookup_followup_native.py', gui='review_lookup_followup.py')[kind]
    job = ROOT/label
    if job.exists(): raise FileExistsError(job)
    sample = job/'w/Jobs/export'/('a'*32)/('b'*64)/'ZY_000299.png'
    assert len(str(sample)) < 240
    spec = importlib.util.spec_from_file_location('followup_profile', REPO/'FRELLED 6/launch_profile.py')
    profile = importlib.util.module_from_spec(spec); spec.loader.exec_module(profile)
    env = profile.environment(job/'p'); profile.choose_workspace(job/'p', job/'s')
    env.update(FRELLED_WORK_DIR=str(job/'w'), FRELLED_IMAGE_REPOSITORY=str(job/'r'),
               FRELLED_BLENDER=str(BLENDER))
    if kind=='native':env['FRELLED_NATIVE_CHECK']='1'
    command = [str(BLENDER), '--factory-startup', '--enable-autoexec' if kind in ('gui','native') else '--disable-autoexec',
        *(['--enable-event-simulate','--window-geometry','40','40','1500','1000'] if kind in ('gui','native') else ['--background']),
        '--python-exit-code','1','--python',str(script)]
    log = job/'run.log'
    with log.open('w', encoding='utf-8') as stream:
        if kind=='native':
            startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
            command.insert(1,'--start-console')
            child=subprocess.Popen(command,env=env,creationflags=subprocess.CREATE_NEW_CONSOLE,
                                   startupinfo=startup,close_fds=True)
        else:
            child = subprocess.Popen(command, env=env, stdout=stream, stderr=subprocess.STDOUT)
        last = 0
        while child.poll() is None:
            time.sleep(2)
            total, longest = size()
            if total > 5_000_000_000:
                print('OUTPUT_ALERT: follow-up output exceeds 5 GB. Pause further work.', flush=True)
            if time.monotonic()-last > 30:
                print(f'OUTPUT_BYTES {total}; longest path {longest}', flush=True); last=time.monotonic()
    total, longest = size()
    report=job/('w/gui/checks.json' if kind=='gui' else 'w/checks/checks.json')
    code=child.returncode
    if kind!='inspect' and (not report.is_file() or not json.loads(report.read_text())['passed']):code=code or 1
    result = dict(kind=kind, label=label, exit_code=code, output_bytes=total,
                  longest_path=longest, path_sample=len(str(sample)), log=str(log))
    (job/'run.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    print(log.read_text(encoding='utf-8', errors='replace')[-6000:] if code else 'Child completed.', flush=True)
    return code


if __name__=='__main__': raise SystemExit(run(*sys.argv[1:]))
