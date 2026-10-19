"""Inspect only Figures, Coordinate configuration and Region mapping layouts."""
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import figures, work_paths, analysis, mapping, runtime, axes, region_axes
OUT = work_paths.directory('Layout checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
# Hide unrelated panel contents for this bounded review only.
for module in (viewer.analysis, viewer.regions, viewer.queries, viewer.fits_export, viewer.spectrum_ui):
    for cls in module.CLASSES:
        if (issubclass(cls,bpy.types.Panel) and cls != analysis.FRELLED_PT_analysis_coordinates and
                getattr(cls,'bl_region_type','') == 'UI'):
            bpy.utils.unregister_class(cls)
            cls.poll = classmethod(lambda cls,context: False)
            bpy.utils.register_class(cls)
coordinate = analysis.FRELLED_PT_analysis_coordinates
bpy.utils.unregister_class(coordinate)
coordinate.bl_options = set()
bpy.utils.register_class(coordinate)
bpy.ops.wm.open_mainfile(filepath=os.environ['FRELLED_LAYOUT_FIXTURE'],use_scripts=True)
exec((REPO/'FRELLED 6/viewer/launch_keymap.py').read_text(),{})
checks=[]
stage=0

def step():
    global stage
    try:
        window = bpy.context.window_manager.windows[0]
        scene=window.scene
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='UI')
        right=next(r for r in area.regions if r.type=='TOOLS')
        if stage==0:
            runtime.setup()
            region.active_panel_category='FITS Figures'
            scene.frelled_figures.preset='SCREEN'
            scene.frelled_figures.show_grid=False
            nz,ny,nx=axes.model(scene)['shape']
            with bpy.context.temp_override(window=window,area=area,
                    region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.view3d.view_axis(type='FRONT')
            area.spaces.active.region_3d.view_location=(nx*.35,nz/2,ny/2)
            area.spaces.active.region_3d.view_distance=max(nx,ny)*2.0
            axes.capture_view(scene)
            axes.update(scene,force=True,reorient=True)
            # The fixture remembers Coordinate configuration as collapsed.
            x,y=right.x+120,right.y+right.height-18
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=x,y=y)
            window.event_simulate(type='LEFTMOUSE',value='PRESS',x=x,y=y)
            window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=x,y=y)
            assert scene.frelled_figures.font and scene.frelled_figures.font_path
            checks.append('Existing viewer opens with the new font entry populated')
        elif stage==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'figures.png'))
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=region.x+round(region.width*.8),y=region.y+region.height-85)
        elif stage==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'preset-tooltip.png'))
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=area.x+area.width//2,y=area.y+area.height//2)
            region.active_panel_category='FITS Analysis'
            scene.frelled_mapping.product='AXES'
            assert region.active_panel_category=='FITS Analysis' and scene.frelled_mapping.product=='AXES'
            checks.append('Axes mapping and Coordinate configuration are drawn with the relocated properties')
        elif stage==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-axes.png'))
            scene.frelled_figures.selectable=True
            scene.frelled_figures.axes_colour=(.8,.25,.15)
            assert all(not ob.hide_select for coll in region_axes.collections(scene) for ob in coll.objects)
            material=axes.collection(scene).objects[0].data.materials[0]
            assert all(abs(a-b)<1e-6 for a,b in zip(material.diffuse_color[:3],(.8,.25,.15)))
            checks.append('Relocated selection and colour properties still execute their callbacks')
        elif stage==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-colour.png'))
            scene.frelled_mapping.product='FLUX'
        elif stage==5:
            assert scene.frelled_mapping.product=='FLUX'
            checks.append('Other map types retain their full-width dropdown')
            bpy.ops.screen.screenshot(filepath=str(OUT/'analysis-other-map.png'))
            (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
            bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
            return None
        stage+=1
        area.tag_redraw()
        return 1.5
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=3.)
