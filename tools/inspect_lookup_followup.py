"""Read the maintained embedded startup without executing or changing it."""
import json
import os
from pathlib import Path
import sys
import time
import bpy
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT=work_paths.directory('inspect')
bpy.context.preferences.use_preferences_save=False
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=False)
text=bpy.data.texts['FRELLED_startup.py'].as_string()
report=dict(startup=text, external=(REPO/'FRELLED 6/viewer/startup.py').read_text(),
            template_scene=dict(bpy.context.scene.items()),
            handlers=[n for n in dir(bpy.app.handlers) if 'quit' in n or 'save' in n])
import numpy as np
image=bpy.data.images.new('Pack probe',width=256,height=256,alpha=True,float_buffer=True)
image.colorspace_settings.name='Non-Color';image.alpha_mode='CHANNEL_PACKED'
image.pixels.foreach_set(np.linspace(0,1,256*256*4,dtype=np.float32));image.update()
dirty_before=image.is_dirty;started=time.perf_counter();image.pack()
report['packing']=dict(dirty_before=dirty_before,dirty_after=image.is_dirty,
                      milliseconds=(time.perf_counter()-started)*1000)
(OUT/'inspect.json').write_text(json.dumps(report,indent=2,default=str)+'\n')
print(text,flush=True)
