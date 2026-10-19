"""Isolated viewport exports, native controls, browser and Undo/Redo review."""
import json
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Figure export checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import figure_export as export, runtime, regions, figures
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/figure-export.blend'),use_scripts=True)
checks = []
state = {'step':0}

def check(label,condition):
    assert condition,label
    checks.append(label)
    print('PASS: '+label,flush=True)

def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))

def select(ob):
    for item in bpy.context.selected_objects:item.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

def step():
    try:
        scene = bpy.context.scene
        window = next(w for w in bpy.context.window_manager.windows if any(a.type=='VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region = next(r for r in area.regions if r.type=='WINDOW')
        space = area.spaces.active
        target = scene.objects['Figure_001']
        cam = export.camera_for(scene,target)
        i = state['step']
        with bpy.context.temp_override(window=window,area=area,region=region):
            if i == 0:
                runtime.setup()
                space.show_region_toolbar = False
                space.show_region_ui = True
                next(r for r in area.regions if r.type=='UI').active_panel_category = 'FITS Figures'
                select(target)
                bpy.ops.view3d.view_axis(type='FRONT')
                scene.frelled_figures.preset = 'SCREEN'
                cam.data.frelled_image.format = 'PNG'
                check('Image edit enters camera view',bpy.ops.frelled.figure_camera(action='EDIT') == {'FINISHED'} and space.region_3d.view_perspective=='CAMERA')
                check('Camera preview uses the saved image dimensions',scene.render.resolution_x==1000 and scene.render.resolution_y==800)
                bpy.ops.ed.undo_push(message='Camera view')
            elif i == 1:
                from bpy_extras.view3d_utils import location_3d_to_region_2d
                frame = [location_3d_to_region_2d(region,space.region_3d,cam.matrix_world@v) for v in cam.data.view_frame(scene=scene)]
                sidebar = next(r for r in area.regions if r.type=='UI')
                screenshot('panel')
                check('Camera preview fits beside the sidebar',min(v.x for v in frame)>sidebar.width and max(v.x for v in frame)<region.width and min(v.y for v in frame)>0 and max(v.y for v in frame)<region.height)
                saved = (space.overlay.show_overlays,space.show_gizmo,space.shading.type,tuple(ob.name for ob in bpy.context.selected_objects),scene.render.resolution_x,scene.render.resolution_y,scene.eevee.taa_samples,scene.eevee.taa_render_samples)
                check('PNG export operator finishes',bpy.ops.frelled.figure_image(filepath=str(OUT/'figure.png'),image_format='PNG',camera_name=cam.name)=={'FINISHED'})
                with Image.open(OUT/'figure.png') as image:
                    pixels = np.asarray(image.convert('RGB'))
                    check('PNG has exact 1000x800 dimensions and visible map/labels',image.size==(1000,800) and np.count_nonzero(pixels.max(axis=2)>50)>500)
                    check('Automatic antialiasing smooths annotation edges',len(np.unique(pixels[330:395,490:630,1]))>20)
                current = (space.overlay.show_overlays,space.show_gizmo,space.shading.type,tuple(ob.name for ob in bpy.context.selected_objects),scene.render.resolution_x,scene.render.resolution_y,scene.eevee.taa_samples,scene.eevee.taa_render_samples)
                check('Capture restores overlays, gizmos, shading, selection, dimensions and sampling',saved==current)
                failed = False
                blocker = OUT/'write-blocker'
                blocker.write_text('Deliberate write-failure fixture.\n')
                try:
                    export.capture(bpy.context,cam,str(blocker/'figure.png'),'PNG')
                except (OSError,RuntimeError):
                    failed = True
                current = (space.overlay.show_overlays,space.show_gizmo,space.shading.type,tuple(ob.name for ob in bpy.context.selected_objects),scene.render.resolution_x,scene.render.resolution_y,scene.eevee.taa_samples,scene.eevee.taa_render_samples)
                check('A failed write also restores the display and sampling state',failed and saved==current)
            elif i == 2:
                cam.data.frelled_image.width,cam.data.frelled_image.height = 600,900
                export.auto(bpy.context,cam)
                check('Portrait JPEG export finishes',bpy.ops.frelled.figure_image(filepath=str(OUT/'portrait.jpg'),image_format='JPEG',camera_name=cam.name)=={'FINISHED'})
                with Image.open(OUT/'portrait.jpg') as image:
                    check('JPEG has exact portrait dimensions',image.size==(600,900) and image.format=='JPEG')
            elif i == 3:
                cam.data.frelled_image.width,cam.data.frelled_image.height = 1100,550
                export.auto(bpy.context,cam)
                check('Raster EPS export finishes',bpy.ops.frelled.figure_image(filepath=str(OUT/'landscape.eps'),image_format='EPS',camera_name=cam.name)=={'FINISHED'})
                content = (OUT/'landscape.eps').read_bytes()
                check('EPS contains PostScript raster with exact dimensions',content.startswith(b'%!PS-Adobe') and b'%%BoundingBox: 0 0 1100 550' in content and b'colorimage' in content)
                cam.data.frelled_image.width,cam.data.frelled_image.height = 1000,800
                export.auto(bpy.context,cam)
                scene.frelled_figures.preset = 'PRINT'
            elif i == 4:
                screenshot('print-panel')
                export.capture(bpy.context,cam,str(OUT/'print.png'),'PNG')
                with Image.open(OUT/'print.png') as image:
                    check('Print capture uses the white figure background',min(image.convert('RGB').getpixel((5,5)))>240)
                scene.frelled_figures.preset = 'SCREEN'
                scene.frelled_image.title_size = 1.5
                scene.frelled_image.title_gap = 3
                scene.frelled_image.bottom_left = True
                export.auto(bpy.context,cam)
                export.capture(bpy.context,cam,str(OUT/'custom-axes.png'),'PNG')
                scene.frelled_image.title_size = scene.frelled_image.title_gap = 1
                scene.frelled_image.bottom_left = False
                export.auto(bpy.context,cam)
                check('Reveal camera operator works',bpy.ops.frelled.figure_camera(action='VISIBILITY')=={'FINISHED'} and not cam.hide_get())
                bpy.ops.view3d.view_axis(type='RIGHT')
                space.region_3d.view_location = target.location
                space.region_3d.view_distance = 140
            elif i == 5:
                screenshot('yellow-camera')
                select(cam)
                check('Selecting a revealed camera retains access to its image controls',export.selected_camera(bpy.context)==cam and export.owner(bpy.context)==target)
                bpy.ops.frelled.figure_camera(action='VISIBILITY')
                select(target)
                bpy.ops.frelled.figure_camera(action='EDIT')
                bpy.ops.ed.undo_push(message='Before camera clear')
                bpy.ops.frelled.figure_camera(action='CLEAR')
                bpy.ops.ed.undo_push(message='Clear camera')
                check('Clear camera removes the associated camera',export.camera_for(scene,target) is None)
                bpy.ops.ed.undo()
            elif i == 6:
                check('Camera deletion supports Undo',cam is not None)
                bpy.ops.ed.redo()
            elif i == 7:
                check('Camera deletion supports Redo',cam is None)
                bpy.ops.ed.undo()
            elif i == 8:
                select(target)
                cam.data.frelled_image.format = 'PNG'
                bpy.ops.frelled.figure_camera(action='EDIT')
                (OUT/'Project/Figures/Figure_001.png').unlink(missing_ok=True)
                check('Native Save image browser opens',bpy.ops.frelled.figure_image('INVOKE_DEFAULT')=={'RUNNING_MODAL'})
            elif i == 9:
                file_window = next(w for w in bpy.context.window_manager.windows if any(a.type=='FILE_BROWSER' for a in w.screen.areas))
                file_area = next(a for a in file_window.screen.areas if a.type=='FILE_BROWSER')
                with bpy.context.temp_override(window=file_window,area=file_area):
                    screenshot('file-browser')
                    check('Browser offers the format selector',file_area.spaces.active.active_operator.image_format=='PNG')
                    bpy.ops.file.execute()
            elif i == 10:
                check('Native browser confirmation exports the image',(OUT/'Project/Figures/Figure_001.png').is_file())
                screenshot('final-panel')
                (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
                return None
        state['step'] += 1
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=4)
