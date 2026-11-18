"""Assess returned Stage 3M evidence as data, without executing ZIP contents."""
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
EVIDENCE = REPO/'docs/phase6-installation/stage3m/evidence'
OUT = EVIDENCE/'linux'
ARCHIVE = REPO.parent/'Beta Release Testing/STAGE3MResults.zip'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def assess():
    names = {'LINUX_STAGE3M_CLOSEOUT_REPORT.txt','first-viewer.png','reopen-viewer.png',
             'tiny_0001.png','tiny_0002.png'}
    with zipfile.ZipFile(ARCHIVE) as z:
        assert len(z.infolist())==len(names) and set(z.namelist())==names
        assert z.testzip() is None
        payload = {name:z.read(name) for name in names}
    text = payload['LINUX_STAGE3M_CLOSEOUT_REPORT.txt'].decode('ascii')
    start = text.index('{')
    result, end = json.JSONDecoder().raw_decode(text[start:])
    logs = text[start+end:]
    reference = json.loads((EVIDENCE/'receipt.json').read_text(encoding='utf-8'))
    issued = json.loads((EVIDENCE/'linux-x64-r1.json').read_text(encoding='utf-8'))
    manifest_bytes = (EVIDENCE/'linux-manifest.json').read_bytes()
    assert sha(manifest_bytes)==issued['manifest_sha256']==result['manifest_sha256']
    manifest = json.loads(manifest_bytes)
    checked = 0
    for name, row in manifest['files'].items():
        if name.startswith(('extension_source/viewer/','extension_source/frelled_animation/')):
            path = REPO/'FRELLED 6'/name.removeprefix('extension_source/')
        elif name in ('extension_source/launch_profile.py','extension_source/installed_dependencies.py'):
            path = REPO/'FRELLED 6'/Path(name).name
        elif name=='extension_source/__init__.py':
            path = REPO/'tools/stage3h_extension/__init__.py'
        else:
            continue
        assert sha(path.read_bytes())==row['sha256'], name
        checked += 1
    assert result['passed'] and not result.get('error')
    assert set(result['phases'])==set(reference['phases'])
    for phase, row in result['phases'].items():
        assert row['passed'] and row['checks']==reference['phases'][phase]['checks'], phase
        assert all(value is True for value in row['checks'].values())
        if phase in ('first','refusal','reopen'):
            assert row['tree_empty'] is True
            launch = row['launch_receipt']
            assert launch['dependency_check']=={'passed':True,'packages':22}
            if phase=='refusal':
                assert row['exit_code']==launch['exit_code']==1
                assert launch['status']=='failed' and launch['startup']['opened'] is False
                assert launch['error']=='Stage3M launcher activation failure'
            else:
                assert row['exit_code']==launch['exit_code']==0
                assert launch['status']=='exited' and launch['startup']['opened'] is True
    first = result['phases']['first']
    assert len(first['animation_commands'])==len(first['animation_jobs'])==2
    expected_binary = '/home/rhys/Programs/blender-5.2.1-linux-x64/blender'
    for command in first['animation_commands']:
        assert command[0]==expected_binary
        assert '--factory-startup' not in command
        assert command[command.index('--python')+1].endswith(
            '/p/resources/extensions/frelled_h/frelled_stage3h/viewer/display_animation_worker.py')
    assert all(result[key] is True for key in ('normal_preferences_unchanged',
        'checked_metadata_unchanged','bundles_unchanged'))
    assert result['checked_metadata_files']>0
    assert 'Traceback (most recent call last)' not in logs
    assert 'Stage3M launcher activation failure' in logs
    assert 'Rendering frame 1' in logs and 'Rendering frame 2' in logs
    OUT.mkdir(exist_ok=True)
    for name, data in payload.items():
        (OUT/name).write_bytes(data)
    images = [np.array(Image.open(OUT/name).convert('RGB'))
              for name in ('tiny_0001.png','tiny_0002.png')]
    assert all(im.shape==(120,160,3) for im in images)
    difference = float(np.abs(images[0].astype(float)-images[1]).mean())
    assert difference>.1
    assessment = dict(passed=True, assertions=sum(len(row['checks']) for row in result['phases'].values()),
        phases={phase:len(row['checks']) for phase,row in result['phases'].items()},
        current_runtime_files_verified=checked,manifest_sha256=result['manifest_sha256'],
        checked_metadata_files=result['checked_metadata_files'],
        frame_dimensions=[160,120],frame_mean_absolute_difference=difference,
        archive_sha256=sha(ARCHIVE.read_bytes()),
        files={name:sha(data) for name,data in sorted(payload.items())})
    (OUT/'assessment.json').write_text(json.dumps(assessment,indent=2)+'\n',encoding='utf-8',newline='\n')
    (OUT/'receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({key:assessment[key] for key in ('passed','assertions','phases',
        'current_runtime_files_verified','checked_metadata_files','frame_dimensions')},indent=2))


if __name__=='__main__':
    assess()
