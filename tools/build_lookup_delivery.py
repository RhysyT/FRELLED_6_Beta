"""Build the Linux follow-up candidate and watch this task's output budget."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
REPO=Path(__file__).resolve().parents[1]
TESTING=REPO.parent/'Beta Release Testing'
BUILD=TESTING/'B4/lk1'
CHECKS=TESTING/'LF1'
assert not BUILD.exists(),BUILD
revision=subprocess.check_output(['git','rev-parse','59548d6^{commit}'],cwd=REPO,text=True).strip()
source_paths=subprocess.check_output(['git','ls-tree','-r','--name-only',revision],cwd=REPO,text=True).splitlines()
path_samples={kind:max(len(str(BUILD/kind/p)) for p in source_paths)
              for kind in ('source','FRELLED-6.0.0-beta.2-developer')}
print('Longest source/developer path samples: '+json.dumps(path_samples),flush=True)
# This is the already validated B4 builder layout. It extracts no wheels here.
# Scientific-output checks use the shorter LF1 jobs (sample 194 characters).
command=[sys.executable,'-B',str(REPO/'tools/build_release.py'),'--revision',revision,
         '--version','6.0.0-beta.2','--target','linux-x64','--job','lk1',
         '--blender',str(REPO.parent/'blender-5.2.1-windows-x64/blender.exe'),
         '--writing-guide',r'C:\Users\rhysy\Documents\Codex\.codex\TechGuide.md']


def measured():
    total,longest=0,0
    for root in (BUILD,CHECKS):
        for directory,_,names in os.walk(root):
            for name in names:
                path=Path(directory)/name
                try:total+=path.stat().st_size
                except FileNotFoundError:continue
                longest=max(longest,len(str(path)))
    return total,longest


log=CHECKS/'build.log'
with log.open('w',encoding='utf-8') as stream:
    child=subprocess.Popen(command,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT)
    last,alerted=0,False
    while child.poll() is None:
        time.sleep(2)
        total,longest=measured()
        if total>5_000_000_000 and not alerted:
            print('OUTPUT_ALERT: new follow-up output has exceeded 5 GB. Pause further work.',flush=True);alerted=True
        if time.monotonic()-last>20:
            print(f'OUTPUT_BYTES {total}; longest actual path {longest}',flush=True);last=time.monotonic()
total,longest=measured()
report=dict(exit_code=child.returncode,source_revision=revision,output_bytes=total,
            longest_actual_path=longest,path_samples=path_samples,threshold_bytes=5_000_000_000,
            threshold_exceeded=total>5_000_000_000,build=str(BUILD),checks=str(CHECKS))
(CHECKS/'build-budget.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
if child.returncode:print(log.read_text(encoding='utf-8',errors='replace')[-7000:])
raise SystemExit(child.returncode)
