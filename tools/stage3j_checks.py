"""Fresh-process disable/enable and managed-removal verification."""
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import sys
import traceback
import addon_utils
import bpy

job=Path(os.environ['FRELLED_J_JOB'])
bundle=Path(os.environ['FRELLED_J_BUNDLE'])
mode=sys.argv[sys.argv.index('--')+1]
manifest=json.loads((bundle/'manifest.json').read_text())
checks={}
def check(name,value):
    assert value,name
    checks[name]=True
try:
    bpy.context.preferences.use_preferences_save=False
    if mode=='cycle':
        extension=addon_utils.enable('bl_ext.frelled_h.frelled_stage3h',default_set=False)
        assert extension is not None
        extension.before_load(None)
        check('fresh process managed enable',extension.viewer._registered)
        for name,row in manifest['packages'].items():check('pinned '+name,metadata.version(name)==row['version'])
        addon_utils.disable('bl_ext.frelled_h.frelled_stage3h',default_set=False)
        check('disable removes registration',not hasattr(bpy.types.Scene,'frelled'))
        extension=addon_utils.enable('bl_ext.frelled_h.frelled_stage3h',default_set=False)
        extension.before_load(None)
        check('enable restores once',extension.viewer._registered and bpy.app.handlers.load_post.count(extension.viewer.runtime.after_load)==1)
    else:
        check('removed registration absent',not hasattr(bpy.types.Scene,'frelled'))
        check('extension directory absent',not (job/'p/resources/extensions/frelled_h/frelled_stage3h').exists())
        for name in manifest['packages']:
            if name=='packaging':
                check('stock packaging retained',metadata.version(name)==manifest['packages'][name]['version'])
                continue
            try:metadata.distribution(name)
            except metadata.PackageNotFoundError:check('removed metadata '+name,True)
            else:raise AssertionError('Managed package remains discoverable: '+name)
    result=dict(passed=True,checks=checks)
except Exception:result=dict(passed=False,checks=checks,error=traceback.format_exc())
(job/(mode+'.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
assert result['passed'],result
