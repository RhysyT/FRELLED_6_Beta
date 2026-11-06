"""Isolated native navigation status and browser callback review."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
import bpy

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
BASE=Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==BASE/'config'
os.environ['FRELLED_WORK_DIR']=str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY']=str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(BASE/'settings.json')
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import navigation as nav, queries, project_folder, simbad_service
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)

def scenario():
    yield 1.5
    scene=bpy.context.scene
    scene.frelled_analysis.filepath=str(REPO.parent/'User Stuff/FITS Files/M33.fits')
    scene.frelled_analysis.convention='FELO'
    scene.frelled_navigation.auto=False
    scene.frelled_navigation.source_name='M33'
    nav.lookup(scene)
    deadline=time.monotonic()+15
    while nav._lookup is not None and time.monotonic()<deadline:yield .1
    assert nav._lookup is None and 'Catalogue redshift' not in scene.frelled_navigation.status
    assert 'SIMBAD ' in scene.frelled_navigation.status and 'Spectral coordinate found' in scene.frelled_navigation.status
    yield .4
    bpy.ops.screen.screenshot(filepath=str(BASE/'navigation-mirror.png'))
    project_folder.set_directory(scene,str(BASE/'Project'),adopt=False)
    p=scene.frelled_queries
    p.ned=p.images=p.import_objects=False;p.simbad=True
    opened=[]
    queries.webbrowser.open=lambda url:opened.append(url) or True
    simbad_service._choice=None
    assert bpy.ops.frelled.query_placeholder(action='RUN')=={'FINISHED'}
    deadline=time.monotonic()+10
    while queries._web_job is not None and time.monotonic()<deadline:yield .05
    assert queries._web_job is None and len(opened)==1
    assert opened[0].startswith(simbad_service.current()),opened
    assert simbad_service.label(simbad_service.current()) in p.status
    (BASE/'gui-checks.json').write_text(json.dumps(dict(navigation_status=scene.frelled_navigation.status,
        browser_status=p.status,browser_urls=opened,success=True),indent=2))
    viewer.unregister()
    bpy.ops.wm.quit_blender()
steps=scenario()
def advance():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        (BASE/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(advance,first_interval=.5)
