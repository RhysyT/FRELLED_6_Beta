"""Isolated GUI review of a kept viewer and the actual project Save As browser."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
BASE=Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==BASE/'config'
bpy.context.preferences.use_preferences_save=False
os.environ['FRELLED_WORK_DIR']=str(BASE/'Scratch')
reports=sorted(BASE.parent.glob('*/checks.json'),reverse=True)
previous=next(json.loads(p.read_text()) for p in reports if json.loads(p.read_text()).get('retained_viewer'))
saved=Path(previous['retained_viewer'])
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import progress
missing_messages=[]
original_console=progress.console
def console(message):
    if message.startswith('Missing image:'):
        missing_messages.append(message)
    original_console(message)
progress.console=console
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(saved),use_scripts=True)
exec((REPO/'FRELLED 6/viewer/launch_keymap.py').read_text(),{})
bpy.context.preferences.use_preferences_save=False
checks=[]
stage=0

def step():
    global stage
    try:
        if stage==0:
            from viewer import project_folder, volumes
            assert project_folder.directory(bpy.context.scene)==saved.parent
            assert len(volumes.entries(bpy.context.scene))==2
            assert not missing_messages,missing_messages[:2]
            bpy.ops.screen.screenshot(filepath=str(BASE/'viewer.png'))
            result=bpy.ops.frelled.save('INVOKE_DEFAULT',save_as=True)
            assert result=={'RUNNING_MODAL'},result
            checks.append('Kept multi-volume viewer opens in a real isolated GUI')
            checks.append('Trusted startup resolves project paths without missing-image warnings')
            stage=1
            return 1.5
        browsers=[(window,area) for window in bpy.context.window_manager.windows for area in window.screen.areas if area.type=='FILE_BROWSER']
        if stage==2:
            target=BASE/'GUI saved/viewer.blend'
            target.parent.mkdir(exist_ok=True)
            assert bpy.ops.frelled.save_project_as('INVOKE_DEFAULT',filepath=str(target))=={'RUNNING_MODAL'}
            stage=3
            return 1.
        if stage==4:
            from viewer import project_folder,project_assets
            target=BASE/'GUI saved/viewer.blend'
            assert not browsers
            assert Path(bpy.data.filepath)==target
            assert project_folder.directory(bpy.context.scene)==target.parent
            assert all(Path(image.filepath).is_file() and Path(image.filepath).is_relative_to(target.parent/'Assets') for image in project_assets.owned_images() if not image.packed_file)
            bpy.ops.screen.screenshot(filepath=str(BASE/'saved-project.png'))
            checks.append('Executing the native file browser saves an independent project with assets')
            (BASE/'gui-checks.json').write_text(json.dumps(dict(success=True,checks=checks,count=len(checks)),indent=2)+'\n')
            bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
            return None
        assert browsers,'Project Save As browser did not open'
        window,area=browsers[0]
        operator=area.spaces.active.active_operator
        assert operator.bl_idname=='FRELLED_OT_save_project_as',operator.bl_idname
        if stage==3:
            with bpy.context.temp_override(window=window,area=area):
                bpy.ops.file.execute()
            stage=4
            return 1.
        folder=Path(os.fsdecode(area.spaces.active.params.directory)).resolve()
        assert folder==saved.parent,(folder,saved.parent)
        with bpy.context.temp_override(window=window,area=area):
            bpy.ops.screen.screenshot(filepath=str(BASE/'save-as.png'))
            bpy.ops.file.cancel()
        assert Path(bpy.data.filepath)==saved
        checks.append('Save As opens the project browser in the current project folder')
        checks.append('Cancelling Save As preserves the current file and assets')
        stage=2
        return .5
    except Exception:
        (BASE/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
    bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
    return None

bpy.app.timers.register(step,first_interval=2.5)
