"""Bounded visual review of the final Figures spacing and selected tooltip."""
import os
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import axes, runtime, work_paths
OUT = work_paths.directory('Final figures')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=os.environ['FRELLED_LAYOUT_FIXTURE'],use_scripts=True)
stage = 0

def step():
    global stage
    try:
        window = bpy.context.window_manager.windows[0]
        scene = window.scene
        area = next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region = next(r for r in area.regions if r.type=='UI')
        if stage == 0:
            runtime.setup()
            region.active_panel_category = 'FITS Figures'
            area.spaces.active.show_region_toolbar = False
            scene.frelled_figures.preset = 'SCREEN'
            scene.frelled_figures.show_grid = False
            nz,ny,nx = axes.model(scene)['shape']
            with bpy.context.temp_override(window=window,area=area,
                    region=next(r for r in area.regions if r.type=='WINDOW')):
                bpy.ops.view3d.view_axis(type='FRONT')
            area.spaces.active.region_3d.view_location=(nx*.25,nz/2,ny/2)
            area.spaces.active.region_3d.view_distance=max(nx,ny)*1.8
            axes.capture_view(scene)
            axes.update(scene,force=True,reorient=True)
        elif stage == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'figures.png'))
        elif stage == 2:
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=region.x+round(region.width*.8),y=region.y+region.height-85)
        elif stage == 3:
            preset=scene.frelled_figures.preset.lower()
            bpy.ops.screen.screenshot(filepath=str(OUT/('tooltip-'+preset+'.png')))
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=area.x+area.width//2,y=area.y+area.height//2)
        elif stage == 4:
            (OUT/'review.txt').write_text('Captured final Figures panel and selected Screen tooltip.\n')
            bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
            return None
        stage += 1
        area.tag_redraw()
        return 1.2
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=3.)
