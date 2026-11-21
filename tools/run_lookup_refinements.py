"""Small isolated API/native UI checks for the November 21 refinements."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/LR1'
BLENDER=REPO.parent/'blender-5.2.1-windows-x64/blender.exe'
kind,label=sys.argv[1:];job=ROOT/label
assert not job.exists(),job
assert len(str(job/'w/Jobs/export'/('a'*32)/('b'*64)/'ZY_000299.png'))<240
spec=importlib.util.spec_from_file_location('refinement_profile',REPO/'FRELLED 6/launch_profile.py')
profile=importlib.util.module_from_spec(spec);spec.loader.exec_module(profile)
env=profile.environment(job/'p');profile.choose_workspace(job/'p',job/'s')
env.update(FRELLED_WORK_DIR=str(job/'w'),FRELLED_IMAGE_REPOSITORY=str(job/'r'))
script=REPO/'tools'/dict(api='check_lookup_refinements.py',gui='review_lookup_refinements.py',
                        notification='review_storage_notification.py')[kind]
command=[str(BLENDER),'--factory-startup','--disable-autoexec' if kind=='api' else '--enable-autoexec',
         *(['--background'] if kind=='api' else ['--enable-event-simulate','--window-geometry','40','40','1500','1000']),
         '--python-exit-code','1','--python',str(script)]
def size():
    total=0
    for directory,_,files in os.walk(ROOT):
        for name in files:
            try:total+=(Path(directory)/name).stat().st_size
            except FileNotFoundError:pass
    return total
with (job/'run.log').open('w',encoding='utf-8') as log:
    child=subprocess.Popen(command,env=env,stdout=log,stderr=subprocess.STDOUT)
    last=0
    while child.poll() is None:
        time.sleep(2)
        if time.monotonic()-last>25:
            print('NEW_REFINEMENT_BYTES',size(),flush=True);last=time.monotonic()
report=job/('w/api/checks.json' if kind=='api' else 'w/gui/checks.json')
passed=child.returncode==0 and report.is_file() and json.loads(report.read_text())['passed']
result=dict(passed=passed,exit_code=child.returncode,job=str(job),new_output_bytes=size())
(job/'run.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)
if not passed:print((job/'run.log').read_text(encoding='utf-8',errors='replace')[-7000:])
raise SystemExit(0 if passed else 1)
