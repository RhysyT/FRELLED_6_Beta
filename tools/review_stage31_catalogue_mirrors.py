"""Isolated native source controls and optional affected-panel screenshots."""
import json
import os
from pathlib import Path
import sys
import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, survey_sources as sources, catalogue_queries as q
OUT=work_paths.job('stage31-catalogue-native')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(OUT/'settings.json')
os.environ['FRELLED_IMAGE_REPOSITORY']=str(OUT/'Repository')
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup): bpy.app.timers.unregister(viewer.runtime.setup)
scene=bpy.context.scene;scene['frelled_viewer']=True
checks=[]
def check(name,value):
    assert value,name
    checks.append(name)
p=bpy.context.window_manager.frelled_survey_mirrors
check('All catalogue native properties start enabled',p.catalogue_cds and p.catalogue_harvard and p.catalogue_idia)
p.catalogue_cds=False
check('Catalogue native setter is persistent and independent',not sources.choices(True)['catalogue_cds'] and p.cds_main)
p.fix_sources=True;sources.failed(['catalogue_idia'],True);sources.opening(10)
check('Native Fix sources protects both columns',not p.catalogue_cds and p.catalogue_idia)
p.fix_sources=False;sources.failed(['catalogue_idia'],True)
check('Native outage reflected immediately',not p.catalogue_idia)
sources.opening(20)
check('Native tenth-opening reset restores catalogue choices',p.catalogue_cds and p.catalogue_idia)
for key in ('NED','SIMBAD','RC3','HIPASS'):
    preset=q.services.PRESETS[key]
    q.set_mapping(scene.frelled_catalogues,preset['mapping'])
    check(key+' preset spectral convention assigned',q.mapping(scene.frelled_catalogues)['spectral_kind']==preset['mapping']['spectral_kind'])
check('Collapsed panel position retained',viewer.survey_mirrors.FRELLED_PT_survey_mirrors.bl_order==13 and 'DEFAULT_CLOSED' in viewer.survey_mirrors.FRELLED_PT_survey_mirrors.bl_options)
viewer.unregister()
check('Unregistration removes source properties',not hasattr(bpy.types.WindowManager,'frelled_survey_mirrors'))
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup): bpy.app.timers.unregister(viewer.runtime.setup)
check('Re-registration retains source choices',bpy.context.window_manager.frelled_survey_mirrors.catalogue_idia)
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
print('CATALOGUE NATIVE PASSED',len(checks),OUT,flush=True)
if '--gui' in sys.argv:
    for name in ('project_management','recreation','safety_limits','image_repository_ui','developer_tools'):
        module=getattr(viewer,name,None)
        if module:
            for cls in getattr(module,'CLASSES',()):
                if issubclass(cls,bpy.types.Panel): cls.poll=classmethod(lambda cls,context:False)
    cls=viewer.survey_mirrors.FRELLED_PT_survey_mirrors
    bpy.utils.unregister_class(cls);cls.bl_options=set();bpy.utils.register_class(cls)
    step=0
    def capture():
        global step
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        if step==0:
            area.spaces.active.show_region_ui=True
        elif step==1:
            next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Management'
        else:
            bpy.ops.screen.screenshot(filepath=str(OUT/'catalogue-mirrors-panel.png'))
            bpy.ops.wm.quit_blender();return None
        step+=1
        return 1.
    bpy.app.timers.register(capture,first_interval=1)
