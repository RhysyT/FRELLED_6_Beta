"""Native rendering of the mapping controls from the focused colour fixture."""
import json
import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import flux_contours, isosurfaces, mapping, maps, regions, surveys, work_paths
OUT=work_paths.directory(os.environ.get('FRELLED_REVIEW_OUTPUT','Stage29 colour GUI'))
config=Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==config
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.context.preferences.view.smooth_view=0
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Stage29 colours')/'Project/Animations/Display/colours.blend'),use_scripts=False)
bpy.context.preferences.use_preferences_save=False

class REVIEW_PT_colours(bpy.types.Panel):
    bl_label='Region mapping'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Colour review'
    bl_ui_units_x=int(os.environ.get('FRELLED_REVIEW_WIDTH_UNITS','26'))
    def draw(self,context):
        if context.region is None:
            original=context
            class PopupContext:
                region=SimpleNamespace(width=self.bl_ui_units_x*20*original.preferences.system.ui_scale)
                def __getattr__(self,name):return getattr(original,name)
            context=PopupContext()
        mapping.FRELLED_PT_mapping.draw(self,context)

checks=[]
def scenario():
    yield 3.
    window=bpy.context.window_manager.windows[0];scene=window.scene
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    space=area.spaces.active;space.show_region_ui=True;space.show_region_toolbar=False
    space.shading.type='MATERIAL'
    view=space.region_3d;view.view_perspective='ORTHO'
    view.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y');view.view_location=(12,3.5,10);view.view_distance=33
    bpy.utils.register_class(REVIEW_PT_colours)
    yield 1.
    ui=next(r for r in area.regions if r.type=='UI');ui.active_panel_category='Colour review'
    owner=next(o for o in regions.regions(scene) if o.name=='Colour_001')
    for ob in scene.objects:ob.select_set(False)
    owner.select_set(True);window.view_layer.objects.active=owner
    cases=[('PEAK','map-reverse',False),('FLUX_CONTOURS','contour-reverse',False),
           ('ISOSURFACES','surface-reverse',False),('ISOSURFACES','surface-single',True),
           ('SURVEY','survey-band',False),('SURVEY','survey-negative',True)]
    if os.environ.get('FRELLED_REVIEW_WIDE_ONLY')=='1':
        cases=[]
        if (OUT/'checks.json').is_file():checks.extend(json.loads((OUT/'checks.json').read_text())[:6])
    for key,name,single in cases:
        scene.frelled_mapping.product=key;p=getattr(scene.frelled_mapping,key.lower())
        p.reverse=True
        if key=='SURVEY':
            p.survey_format='RGB' if single else 'BAND';p.invert=True
            targets=[o for o in surveys.objects(scene) if o.get('frelled_mapping_region')==owner and
                     json.loads(o['frelled_survey_provenance'])['product']['rgb']==single]
        elif key=='ISOSURFACES':
            p.palette='SINGLE' if single else 'viridis';p.display='OPAQUE'
            targets=isosurfaces.objects(scene)
        elif key=='FLUX_CONTOURS':
            p.palette='viridis';targets=flux_contours.objects(scene,key)
        else:
            p.display='OPAQUE';targets=maps.objects(scene,key)
        for ob in scene.objects:ob.hide_viewport=ob not in targets and ob!=owner
        yield 2.
        with bpy.context.temp_override(window=window):bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        checks.append(dict(case=name,sidebar_width=ui.width))
    # The exact draw method also runs in a wider native popup.
    key=os.environ.get('FRELLED_REVIEW_PRODUCT','PEAK');scene.frelled_mapping.product=key
    p=getattr(scene.frelled_mapping,key.lower());p.reverse=True
    if key in flux_contours.KEYS:
        p.palette='viridis';targets=flux_contours.objects(scene,key)
    else:targets=maps.objects(scene,key)
    for ob in scene.objects:ob.hide_viewport=ob not in targets and ob!=owner
    with bpy.context.temp_override(window=window,area=area):
        bpy.ops.wm.call_panel(name='REVIEW_PT_colours',keep_open=True)
    yield 2.
    with bpy.context.temp_override(window=window):bpy.ops.screen.screenshot(filepath=str(OUT/'wide-map.png'))
    checks.append(dict(case='wide-map-popup',product=key,width_units=REVIEW_PT_colours.bl_ui_units_x))
    if key in flux_contours.KEYS:
        scene.frelled_mapping.product='PEAK'
        targets=maps.objects(scene,'PEAK')
        for ob in scene.objects:ob.hide_viewport=ob not in targets and ob!=owner
        area.tag_redraw()
        with bpy.context.temp_override(window=window,area=area):
            bpy.ops.wm.call_panel(name='REVIEW_PT_colours',keep_open=True)
        yield 2.
        with bpy.context.temp_override(window=window):bpy.ops.screen.screenshot(filepath=str(OUT/'wide-image-map.png'))
        checks.append(dict(case='wide-map-popup',product='PEAK',width_units=REVIEW_PT_colours.bl_ui_units_x))
    (OUT/'checks.json').write_text(json.dumps(checks,indent=2))
    bpy.ops.wm.quit_blender()
steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=1.)
