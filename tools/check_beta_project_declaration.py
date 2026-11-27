"""Real GUI central-image declaration and retained foreign-image prompts."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from astropy.io import fits

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import jobs,project_folder,project_management as pm,shared_images,image_repository,work_paths

OUT=work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/declaration')
assert len(str(OUT/'A/Assets/Cubes'/('a'*32)/'XY/plane_000001.png'))<240
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==OUT.parent/'resources/config'
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
draws=[]
for cls in (pm.FRELLED_OT_declare_project,pm.FRELLED_OT_reuse_location):
    original=cls.draw
    def observe(self,context,draw=original,name=cls.bl_idname):
        draws.append(name)
        draw(self,context)
    cls.draw=observe
viewer.register()
template=REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'
bpy.ops.wm.open_mainfile(filepath=str(template),use_scripts=True)
source=OUT/'tiny.fits'
fits.writeto(source,np.linspace(0,1,24,dtype=np.float32).reshape(2,3,4))
report=dict(passed=False,checks={})
phase=0
started=time.monotonic()
saved=None
original_files=None
original_refs=None


def check(name,value):
    report['checks'][name]=bool(value)
    assert value,name


def pngs():
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(os.environ['FRELLED_IMAGE_REPOSITORY']).rglob('*.png')}


def escape(window):
    for value in ('PRESS','RELEASE'):window.event_simulate(type='ESC',value=value)


def load(scene):
    scene.frelled.filepath=str(source)
    scene.frelled.data_min,scene.frelled.data_max=0.,1.
    scene.frelled.log_scale=False
    jobs.start_job(scene,'export')


def run():
    global phase,saved,original_files,original_refs
    try:
        assert time.monotonic()-started<100,'GUI check timed out'
        window=bpy.context.window_manager.windows[0]
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        scene=window.scene
        with bpy.context.temp_override(window=window,area=area,region=region):
            if phase==0:
                check('trusted_template',not bpy.app.autoexec_fail)
                load(scene)
            elif phase==1:
                if jobs.active:jobs.poll_job();return .1
                check('casual_cube_loaded',bool(scene.get('frelled_dataset')) and not scene.frelled_project.directory)
                original_refs=shared_images.references(scene)
                check('casual_images_central',bool(original_refs) and all(Path(r['directory']).parent==image_repository.root() for r in original_refs.values()))
                original_files=pngs()
                next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Management'
                bpy.context.window_manager.frelled_management_paths.project=str(OUT/'A')
            elif phase==2:
                check('no_central_placement_popup','frelled.declare_project' not in draws)
                check('project_declared',project_folder.directory(scene)==OUT/'A')
                saved=Path(bpy.data.filepath)
                check('viewer_saved_automatically',saved.is_file() and saved.parent==OUT/'A')
                check('references_still_central',shared_images.references(scene)==original_refs)
                check('central_pngs_unchanged',pngs()==original_files)
                check('no_project_png_copy',not list((OUT/'A').rglob('*.png')))
                check('manual_move_available',pm.main_move_action(scene)=='ADOPT')
                bpy.ops.screen.screenshot(filepath=str(OUT/'saved-with-central-images.png'))
                check('manual_move_executes',bpy.ops.frelled.manage_images(action='ADOPT',selection=False)=={'FINISHED'})
            elif phase==3:
                refs=shared_images.references(scene)
                check('manual_move_preserves_ids',set(refs)==set(original_refs))
                check('manual_move_targets_project',all(Path(r['directory']).parent==OUT/'A/Assets/Cubes' for r in refs.values()))
                check('manual_move_preserves_pixels',sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in (OUT/'A').rglob('*.png'))==sorted(original_files.values()))
                scene.frelled_project.directory=''
                bpy.ops.frelled.declare_project('INVOKE_DEFAULT',directory=str(OUT/'B'))
            elif phase==4:
                check('foreign_declaration_popup_retained','frelled.declare_project' in draws)
                check('foreign_declaration_has_not_assigned_project',not scene.frelled_project.directory)
                bpy.ops.screen.screenshot(filepath=str(OUT/'foreign-declaration.png'))
                escape(window)
            elif phase==5:
                bpy.ops.wm.open_mainfile(filepath=str(template),use_scripts=True)
            elif phase==6:
                project_folder.set_directory(scene,str(OUT/'B'),adopt=False)
                load(scene)
            elif phase==7:
                if not jobs.active or not jobs.active.get('waiting_location'):
                    if jobs.active:jobs.poll_job();return .1
                    raise AssertionError('Foreign reuse did not request placement')
            elif phase==8:
                check('cross_project_reuse_popup_retained','frelled.reuse_location' in draws)
                check('reuse_preserves_foreign_location',all(Path(r['directory']).parent==OUT/'A/Assets/Cubes' for r in jobs.active['foreign_sets']))
                bpy.ops.screen.screenshot(filepath=str(OUT/'cross-project-reuse.png'))
                escape(window)
            else:
                if jobs.active:jobs.cancel_job()
                report['passed']=True
                (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
                print('PROJECT_DECLARATION',len(report['checks']),'checks passed',flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase+=1
        return .7
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
        print(report['failure'],flush=True)
        if jobs.active:jobs.cancel_job()
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(run,first_interval=2.,persistent=True)
