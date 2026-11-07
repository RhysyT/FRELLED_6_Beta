"""Native coordinate panel and region axes review using the focused fixture."""
import json
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import analysis, axes, mapping, region_axes, regions, runtime, work_paths
OUT=work_paths.directory('Offset axes')
config=Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==config
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.context.preferences.view.smooth_view=0
for name,module in tuple(sys.modules.items()):
    if name.startswith('viewer.') and module:
        for value in tuple(vars(module).values()):
            if isinstance(value,type) and issubclass(value,bpy.types.Panel) and value.__name__.startswith('FRELLED'):
                if value in (mapping.FRELLED_PT_mapping,analysis.FRELLED_PT_analysis_coordinates):
                    value.bl_options=set()
                elif getattr(value,'bl_category','') != 'FITS Display':
                    value.poll=classmethod(lambda cls,context:False)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/offset-axes.blend'),use_scripts=False)
bpy.context.preferences.use_preferences_save=False
checks=[]


def scenario():
    yield 2.
    scene=bpy.context.scene; window=bpy.context.window
    runtime.setup()
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    space=area.spaces.active
    space.shading.type='MATERIAL'
    space.overlay.show_floor=False
    view=space.region_3d; view.view_perspective='ORTHO'
    view.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    view.view_location=(8,8,16); view.view_distance=82
    for ob in scene.objects: ob.select_set(False)
    owner=scene.objects['Offset_001']; owner.select_set(True);window.view_layer.objects.active=owner
    yield 1.
    sidebar=next(r for r in area.regions if r.type=='UI')
    sidebar.active_panel_category='FITS Analysis'
    # Keep the established mapping width. The main coordinate toolbar stays
    # at its maintained, narrower width on the opposite side.
    x,y=sidebar.x+sidebar.width-1,area.y+area.height-120
    for event in (dict(type='MOUSEMOVE',value='NOTHING',x=x,y=y),
                  dict(type='LEFTMOUSE',value='PRESS',x=x,y=y),
                  dict(type='MOUSEMOVE',value='NOTHING',x=510,y=y),
                  dict(type='LEFTMOUSE',value='RELEASE',x=510,y=y)):
        window.event_simulate(**event)
        yield .5
    toolbar=next(r for r in area.regions if r.type=='TOOLS')
    x=toolbar.x+1; target=area.x+area.width-300
    for event in (dict(type='MOUSEMOVE',value='NOTHING',x=x,y=y),
                  dict(type='LEFTMOUSE',value='PRESS',x=x,y=y),
                  dict(type='MOUSEMOVE',value='NOTHING',x=target,y=y),
                  dict(type='LEFTMOUSE',value='RELEASE',x=target,y=y)):
        window.event_simulate(**event)
        yield .5
    assert toolbar.width>=260 and sidebar.width>=480,(toolbar.width,sidebar.width)
    p=scene.frelled_analysis; q=scene.frelled_mapping.axes
    for coll in region_axes.collections(scene):coll['frelled_mapping_hidden']=True
    region_axes.update(scene)
    for mode,name in (('NATIVE','main-native'),('PHYSICAL','main-physical'),('ANGULAR','main-angular')):
        p.sky=mode; p.use_systemic=False
        with bpy.context.temp_override(window=window,area=area,region=next(r for r in area.regions if r.type=='WINDOW')):
            assert analysis.redraw(scene),p.status
        area.tag_redraw();yield 1.5
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        checks.append(dict(case=name,main_width=next(r for r in area.regions if r.type=='TOOLS').width,region_width=sidebar.width))
        if mode=='PHYSICAL':
            p.use_systemic=True
            assert analysis.redraw(scene),p.status
            area.tag_redraw();yield 1.5
            bpy.ops.screen.screenshot(filepath=str(OUT/'main-systemic.png'))
            checks.append(dict(case='main-systemic'))
    p.hide=True
    for mode,offset,name in (('WCS',False,'region-wcs'),('WCS',True,'region-angular'),('PHYSICAL',True,'region-physical')):
        q.coordinate_mode=mode; q.angular_offset=offset
        region_axes.generate(bpy.context)
        for coll in region_axes.collections(scene):
            coll['frelled_mapping_hidden']=coll['frelled_mapping_region']!=owner
        region_axes.update(scene)
        area.tag_redraw();yield 1.5
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        checks.append(dict(case=name))
    (OUT/'gui-checks.json').write_text(json.dumps(checks,indent=2))
    bpy.ops.wm.quit_blender()


steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=1.)
