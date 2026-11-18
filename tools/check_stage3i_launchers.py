"""Run installed launcher quoting in real CMD/sh and check profile boundaries."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REPO=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
launchers=load('launchers',REPO/'FRELLED 6/viewer/project_launchers.py')
profile=load('profile',REPO/'FRELLED 6/launch_profile.py')
root=REPO.parent/'Beta Release Testing/Stage3I/Jobs';root.mkdir(parents=True,exist_ok=True)
job=Path(tempfile.mkdtemp(prefix='unit-',dir=root)).resolve()
installation=job/'p/resources/extensions/frelled_h/frelled_stage3h';installation.mkdir(parents=True)
target=job/"Project's 50% & sky \u03b1.blend";target.touch()
result=installation/'argv.json'
(installation/'launch_profile.py').write_text('import sys,json\nfrom pathlib import Path\nPath(__file__).with_name("argv.json").write_text(json.dumps(sys.argv[1:]))\n',encoding='utf-8')
checks={}
def check(name,value):
    assert value,name
    checks[name]=True
module='bl_ext.frelled_h.frelled_stage3h'
blender='Blender path with spaces & punctuation'
for windows in (True,False):
    if windows and os.name!='nt':continue
    launcher=launchers.write(target,installation,windows=windows,profile=job/'p',installed=(module,sys.executable,blender))
    command='cmd.exe /d /s /c ""'+str(launcher)+'""' if windows else ['C:/Program Files/Git/usr/bin/sh.exe' if os.name=='nt' else 'sh',str(launcher)]
    env=dict(os.environ)
    if os.name=='nt' and not windows:
        env['PATH']='C:/Program Files/Git/usr/bin;'+env.get('PATH','')
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL,timeout=15,env=env)
    actual=json.loads(result.read_text())
    if os.name=='nt' and not windows and actual[-1].startswith('/c/'):
        actual[-1]=str(Path('C:/'+actual[-1][3:]))
    check(('CMD' if windows else 'sh')+' installed argv preserved',actual==[
        '--blender',blender,'--profile',str(job/'p'),'--extension-module',module,str(target)])
    if windows:check('CMD uses CRLF',b'\r\n' in launcher.read_bytes() and b'\n' not in launcher.read_bytes().replace(b'\r\n',b''))
saved=profile.SOURCE;profile.SOURCE=installation
try:
    check('installed profile contains managed code',profile.profile_directory(job/'p',installed=True)==job/'p')
    for name,args in [('source overlap remains refused',{}),('unmanaged ancestor refused',{'installed':True})]:
        try:profile.profile_directory(job/'p' if not args else job,**args)
        except ValueError:check(name,True)
        else:raise AssertionError(name)
finally:profile.SOURCE=saved
out=REPO/'docs/phase6-installation/stage3i/evidence';out.mkdir(exist_ok=True)
(out/'launcher-checks.json').write_text(json.dumps(dict(passed=True,job=str(job),checks=checks),indent=2)+'\n',encoding='ascii')
print(str(len(checks))+' installed launcher/profile checks passed.')
