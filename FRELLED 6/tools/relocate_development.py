"""One-time path rebase of the moved development files, never prototypes."""
from pathlib import Path
import json
import sys
import bpy
DEV=Path(__file__).resolve().parents[1]
PROJECT=DEV.parent
sys.path.insert(0,str(DEV))
import viewer
viewer.register()

def rebase(value):
    if isinstance(value,str):
        for branch in ('work/viewer-cache','work/viewer-checks'):
            for old,new in [(str(PROJECT/branch),str(DEV/branch)),((PROJECT/branch).as_posix(),(DEV/branch).as_posix())]:
                if value.startswith(old):
                    value=new+value[len(old):]
        return value
    if isinstance(value,list): return [rebase(v) for v in value]
    if isinstance(value,dict): return {k:rebase(v) for k,v in value.items()}
    return value

for folder in (DEV/'work/viewer-cache',DEV/'work/viewer-checks'):
    for path in folder.rglob('*.json'):
        obj=json.loads(path.read_text(encoding='utf-8-sig'))
        updated=rebase(obj)
        if updated!=obj:
            path.write_text(json.dumps(updated,indent=2),encoding='utf-8')

paths=[DEV/'FRELLED_v6.0.0_dev.blend',DEV/'FRELLED_v6.0.0_dev.blend1']
paths+=list((DEV/'work/viewer-checks').glob('*.blend*'))
report=[]
# Do not create backup rotations while fixing already moved backup files.
bpy.context.preferences.filepaths.save_version=0
for path in paths:
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
    for image in bpy.data.images:
        image.filepath=rebase(image.filepath)
    for scene in bpy.data.scenes:
        if scene.get('frelled_manifest'):
            scene['frelled_manifest']=json.dumps(rebase(json.loads(scene['frelled_manifest'])))
    for text in bpy.data.texts:
        if text.name=='FRELLED_startup.py':
            text.clear()
            text.write('import sys\nfrom pathlib import Path\n'+f'root = Path({str(DEV)!r})\n'
                       +'if str(root) not in sys.path:\n    sys.path.insert(0, str(root))\n'
                       +'import viewer\nviewer.register()\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(path),check_existing=False)
    report.append(dict(path=str(path),objects=len(bpy.context.scene.objects)))
(DEV/'work/viewer-checks/relocation.json').write_text(json.dumps(report,indent=2))
print('RELOCATION_REBASED',len(report),flush=True)
