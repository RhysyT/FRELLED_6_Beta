"""Verify and extract the exact Linux ZIP intended for Gallifrey."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tomllib
import zipfile
REPO=Path(__file__).resolve().parents[1]
TESTING=REPO.parent/'Beta Release Testing'
BUILD=TESTING/'B4/lk1';OUT=TESTING/'LF1/delivery'
OUT.mkdir()
package=BUILD/'packages/FRELLED-6.0.0-beta.2-linux-x64-setup.zip'
revision=json.loads((BUILD/'build.json').read_text())['source_revision']


def sha(data):return hashlib.sha256(data).hexdigest()


checks=[]
def check(name,value):
    assert value,name
    checks.append(name)


with zipfile.ZipFile(package) as outer:
    names=outer.namelist();root=package.stem
    check('Setup ZIP has the matching enclosing folder',all(n.startswith(root+'/') for n in names))
    check('Setup CRCs are valid',outer.testzip() is None)
    # Only this verified builder's simple relative paths may be extracted.
    check('Member names remain inside the extraction root',all(not Path(n).is_absolute() and '..' not in Path(n).parts for n in names))
    check('Extracted package paths fit ordinary Windows paths',max(len(str(OUT/n)) for n in names)<240)
    outer.extractall(OUT)
kit=OUT/root
metadata=json.loads((kit/'kit.json').read_text())
check('Setup revision matches recorded source',metadata['source_revision']==revision)
for name,digest in metadata['files'].items():check('Extracted file hash '+name,sha((kit/name).read_bytes())==digest)
extension=kit/metadata['extension']
with zipfile.ZipFile(extension) as inner:
    check('Extension CRCs are valid',inner.testzip() is None)
    manifest=tomllib.loads(inner.read('blender_manifest.toml').decode())
    check('Linux platform and new version are explicit',manifest['platforms']==['linux-x64'] and manifest['version']=='6.0.0-beta.2')
    check('All 24 pinned wheels are retained',len(manifest['wheels'])==24)
    for name in ('__init__.py','display_parameters.py','lookup_transfer.py','runtime.py','launch_keymap.py'):
        expected=subprocess.check_output(['git','show',revision+':FRELLED 6/viewer/'+name],cwd=REPO)
        check('Tested runtime source '+name,inner.read('viewer/'+name)==expected)
    expected=subprocess.check_output(['git','show',revision+':FRELLED 6/docs/help/management-encoding.md'],cwd=REPO)
    check('Rhys encoding help is included unchanged',inner.read('docs/help/management-encoding.md')==expected)
    check('Persistent working-folder launcher route remains',b'configured_workspace' in inner.read('viewer/profile_bootstrap.py'))
    check('Linux instructions contain known Blender path',b'/home/rhys/Programs/blender-5.2.1-linux-x64/blender' in (kit/'README.txt').read_bytes())
report=dict(passed=True,checks=checks,source_revision=revision,package=str(package),
            package_bytes=package.stat().st_size,package_sha256=sha(package.read_bytes()),
            extraction=str(kit),extension_sha256=sha(extension.read_bytes()))
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='checks'},indent=2))
