"""Native empty/loaded inspection, scrolling and disabled deletion progress."""
import json
import os
from pathlib import Path
import sys
import threading
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import project_management as pm, image_repository as repository, jobs, operations, work_paths
from check_stage29_repository import create_bundles
OUT = work_paths.directory('Stage29 Repository GUI')
config = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==config
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
errors, opened, draws, checks = [], [], [], []
for cls in pm.CLASSES:
    if 'draw' in cls.__dict__:
        original = cls.draw
        def audited(self, context, original=original, browser=cls==pm.FRELLED_OT_inspect_images):
            try:
                result=original(self,context)
                if browser:
                    draws.append(dict(busy=pm.busy(),status=context.scene.frelled_management.status,
                                      rows=len(context.scene.frelled_management.rows),
                                      active=context.scene.frelled_management.index))
                return result
            except Exception:
                errors.append(traceback.format_exc());raise
        cls.draw=audited
original_invoke=pm.FRELLED_OT_inspect_images.invoke
def inspect_invoke(self,context,event):
    if self.ready:
        opened.append(dict(scene=context.scene.as_pointer(),window=context.window.as_pointer(),
                           area=context.area.as_pointer()))
    return original_invoke(self,context,event)
pm.FRELLED_OT_inspect_images.invoke=inspect_invoke
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)
viewer.register()
jobs.default_workers=lambda:2
scan_started, scan_release = threading.Event(), threading.Event()
delete_started, delete_release = threading.Event(), threading.Event()
original_inspect=repository.inspect
original_delete=repository.delete


def key(window,name):
    window.event_simulate(type=name,value='PRESS')
    window.event_simulate(type=name,value='RELEASE')


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def scenario():
    yield 2.
    scene=bpy.context.scene;window=bpy.context.window
    viewer.runtime.setup()
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    ui=next(r for r in area.regions if r.type=='UI')
    area.spaces.active.show_region_ui=True
    ui.active_panel_category='FITS Management'
    rows=create_bundles()
    expected={row['id'] for row in rows}
    p=scene.frelled_management
    assert not scene.get('frelled_dataset') and not scene.frelled.filepath
    def slow_inspect(parent):
        scan_started.set()
        assert scan_release.wait(15),'Inspection gate timed out'
        yield from original_inspect(parent)
    repository.inspect=slow_inspect
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.frelled.inspect_images('INVOKE_DEFAULT',location='CENTRAL')
    while not scan_started.is_set():yield .1
    assert operations.busy() and p.status==pm.RETRIEVING
    yield .7
    screenshot('retrieving-empty-viewer')
    checks.append('Empty-viewer central inspection disables FRELLED and displays Retrieving files')
    scan_release.set()
    while pm._scan:yield .1
    yield .7
    repository.inspect=original_inspect
    assert not p.status and not operations.busy()
    assert opened[-1]==dict(scene=scene.as_pointer(),window=window.as_pointer(),area=area.as_pointer())
    assert {r.identifier for r in p.rows}==expected
    screenshot('central-empty-viewer')
    checks.append('Central browser opens in its requesting empty viewer with all 23 mixed-format sets')
    p.index=len(p.rows)-1;pm.redraw()
    yield .7
    assert draws[-1]['active']==len(p.rows)-1
    screenshot('central-last-set')
    checks.append('The last set is accessible beyond the eight visible list rows')
    key(window,'ESC');yield .4
    assert pm._browser_popup is None,'Dismissed popup still has a redraw binding'

    scene.frelled.filepath=rows[0]['source']
    jobs.start_job(scene,'auto')
    while jobs.active:yield .1
    assert scene.get('frelled_dataset'),scene.frelled.status
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.frelled.inspect_images('INVOKE_DEFAULT',location='CENTRAL')
    while pm._scan:yield .1
    yield .7
    expected={json.loads(path.read_text())['id'] for path in repository.root().glob('*/bundle.json')}
    assert {r.identifier for r in p.rows}==expected
    screenshot('central-after-load')
    checks.append('Inspect after automatic loading shows every physical bundle, including the new export')

    selected=rows[-1]
    for index,row in enumerate(p.rows):
        row.selected=row.identifier==selected['id']
        if row.selected:p.index=index
    bpy.ops.frelled.delete_images('INVOKE_DEFAULT')
    yield .7
    screenshot('delete-confirmation')
    checks.append('Deletion confirmation identifies PNG, TIFF and EXR sets created from FITS data')
    def slow_delete(*args):
        delete_started.set()
        assert delete_release.wait(15),'Deletion gate timed out'
        return original_delete(*args)
    repository.delete=slow_delete
    key(window,'RET')
    for _ in range(50):
        if delete_started.is_set():break
        yield .1
    assert delete_started.is_set(),'Native confirmation did not start deletion'
    assert operations.busy() and p.status==pm.DELETING
    yield .7
    screenshot('deleting-disabled-browser')
    assert any(row['busy'] and row['status']==pm.DELETING for row in draws)
    checks.append('Confirmed deletion paints a disabled browser with an active Deleting files message')
    delete_release.set()
    while pm._deletion or pm._scan:yield .1
    yield .7
    repository.delete=original_delete
    expected.remove(selected['id'])
    assert {r.identifier for r in p.rows}==expected and not operations.busy() and not p.status
    assert not draws[-1]['busy'] and not draws[-1]['status'] and draws[-1]['rows']==len(expected)
    assert Path(selected['source']).is_file() and not Path(selected['directory']).exists()
    screenshot('deletion-finished-browser')
    checks.append('Deletion refresh lists exactly the remaining sets and restores the controls')
    key(window,'ESC');yield .4
    assert pm._browser_popup is None
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.frelled.inspect_images('INVOKE_DEFAULT',location='CENTRAL')
    while pm._scan:yield .1
    yield .5
    assert {r.identifier for r in p.rows}==expected
    checks.append('Inspection remains available after deletion and a preceding popup close')
    for _ in range(3):
        key(window,'ESC');yield .2
        assert pm._browser_popup is None
        pm.redraw()
        with bpy.context.temp_override(window=window,area=area):
            bpy.ops.frelled.inspect_images('INVOKE_DEFAULT',location='CENTRAL')
        while pm._scan:yield .1
        yield .2
    key(window,'RET');yield .3
    assert pm._browser_popup is None
    checks.append('Repeated Escape/Close dismissal releases popup redraw bindings')
    assert not errors,errors
    (OUT/'checks.json').write_text(json.dumps(dict(passed=True,checks=checks,opened=opened,draws=draws),indent=2)+'\n')
    print('STAGE29_REPOSITORY_GUI',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        scan_release.set();delete_release.set()
        (OUT/'failure.txt').write_text(traceback.format_exc())
        screenshot('failure')
        bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=1.)
