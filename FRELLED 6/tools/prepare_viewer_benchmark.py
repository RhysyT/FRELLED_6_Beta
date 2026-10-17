"""Build a measurement copy from already exported NGC2903 images."""
from pathlib import Path
import json
import sys
import bpy
DEV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(DEV))
import viewer
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(DEV/'FRELLED_v6.0.0_dev.blend'),use_scripts=False)
manifest=json.loads((DEV/'work/viewer-checks/ngc-smoke.json').read_text())['manifest']
scene=bpy.context.scene
scene.frelled.data_min=1;scene.frelled.data_max=5;scene.frelled.log_scale=False
scene.frelled.filepath=manifest['source']
scene.frelled.opacity=.1;scene.frelled.clip_alpha=0;scene.frelled.base_colour=(1,1,1)
for _ in viewer.geometry.build_cube(scene,manifest,'benchmark-ngc'):pass
scene['frelled_dataset']='benchmark-ngc'
scene['frelled_manifest']=json.dumps(manifest)
viewer.geometry.apply_projection(scene,'XY',False)
OUT=DEV/'work/performance-comparison'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'viewer-ngc.blend'))
print('BENCHMARK_COPY_READY',flush=True)
