"""Task-owned GUI checks for an actual cube, modal clipping and axes-only Save As."""
from pathlib import Path
import json, math, sys, traceback
import bpy
import numpy as np
from PIL import Image
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10b/refinements-2026-10-13'
sys.path.insert(0,str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import modes, navigation as nav, regions, saving, view_clipping
viewer.register()
state={'step':0}; report={}
def check(name,value):
    assert value,name
    report[name]=True
def tick():
    try:
        step=state['step']; state['step']+=1
        main=next(w for w in bpy.context.window_manager.windows if w.screen.areas and any(a.type=='VIEW_3D' for a in w.screen.areas))
        area=next(a for a in main.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        space=area.spaces.active; view=space.region_3d
        if step==0:
            s=next(s for s in bpy.data.scenes if s.get('frelled_dataset')); main.scene=s; state['scene']=s.name
            s.frelled.show_fits=True; s.frelled.opacity=1; s.frelled.clip_alpha=0
            for ob in s.objects: ob.select_set(False)
            modes.commit_mode(s,'2D')
            with bpy.context.temp_override(window=main,area=area,region=region): bpy.ops.frelled.navigate(action='XY')
            s.frame_set(4)
            space.shading.type='MATERIAL'; view.view_location=(5,s.cursor.location.y,4); view.view_distance=15
            area.tag_redraw()
            return 2.
        s=bpy.data.scenes[state['scene']]
        if step==1:
            # Projection matrices update on draw, not on view-property assignment.
            points={name:location_3d_to_region_2d(region,view,Vector((x,s.cursor.location.y,4)))
                    for name,x in (('inside',2.5),('outside',8.5))}
            state['samples']={name:(region.x+p.x,region.y+p.y) for name,p in points.items()}
            bpy.ops.screen.screenshot(filepath=str(OUT/'cube-unclipped.png'))
            state['rectangle']=(int(region.width*.3),int(region.width*.5),int(region.height*.3),int(region.height*.7))
            with bpy.context.temp_override(window=main,area=area,region=region):
                bpy.ops.frelled.clip_border('INVOKE_DEFAULT')
            # Native box selection remains modal after the wrapper restores Material.
            check('invoke_keeps_material_shading',space.shading.type=='MATERIAL')
            x1,x2,y1,y2=state['rectangle']
            main.event_simulate(type='MOUSEMOVE',value='NOTHING',x=region.x+x1,y=region.y+y1)
            main.event_simulate(type='LEFTMOUSE',value='PRESS',x=region.x+x1,y=region.y+y1)
            main.event_simulate(type='MOUSEMOVE',value='NOTHING',x=region.x+x2,y=region.y+y2)
            main.event_simulate(type='LEFTMOUSE',value='RELEASE',x=region.x+x2,y=region.y+y2)
            return 1.5
        if step==2:
            check('native_modal_gesture_sets_planes',view.use_clip_planes)
            check('cube_materials_have_clipping',any(n.name.startswith(view_clipping.NODE)
                  for ob in s.objects if ob.get('frelled_owner') for mat in ob.data.materials if mat
                  for n in mat.node_tree.nodes))
            bpy.ops.screen.screenshot(filepath=str(OUT/'cube-clipped.png'))
            planes=[list(p) for p in view.clip_planes]
            report['clip_planes']=planes; report['samples']=state['samples']
            # Normal camera renders must ignore viewport-only clipping.
            camera=bpy.data.objects.new('Clip render check',bpy.data.cameras.new('Clip render check'))
            s.collection.objects.link(camera); s.camera=camera
            camera.location=(5,-150,4); camera.rotation_euler=(math.pi/2,0,0)
            camera.data.type='ORTHO'; camera.data.ortho_scale=12
            s.render.engine='BLENDER_EEVEE'; s.render.resolution_x=600; s.render.resolution_y=500
            s.render.resolution_percentage=100; s.render.filepath=str(OUT/'camera-unclipped.png')
            with bpy.context.temp_override(window=main,area=area,region=region): bpy.ops.render.render(write_still=True)
            _,image=view_clipping.resources(s)
            check('render_restores_viewport_clip',image.pixels[0]==1 and view.use_clip_planes)
            return 1.
        if step==3:
            with bpy.context.temp_override(window=main,area=area,region=region): bpy.ops.frelled.clip_border()
            check('second_alt_b_clears_planes',not view.use_clip_planes)
            return .5
        if step==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'cube-clipping-cleared.png'))
            images=[np.asarray(Image.open(OUT/name).convert('RGB')).astype(float)
                    for name in ('cube-unclipped.png','cube-clipped.png','cube-clipping-cleared.png')]
            def sample(image,name):
                x,y=state['samples'][name]
                return image[image.shape[0]-int(y),int(x)]
            check('clipping_retains_inside_pixel',np.max(np.abs(sample(images[0],'inside')-sample(images[1],'inside')))<3)
            check('clipping_removes_outside_pixel',np.max(np.abs(sample(images[0],'outside')-sample(images[1],'outside')))>2)
            check('toggle_restores_outside_pixel',np.max(np.abs(sample(images[0],'outside')-sample(images[2],'outside')))<3)
            axis_scene=next(s for s in bpy.data.scenes if s.get('frelled_axes_token') and not s.get('frelled_dataset'))
            main.scene=axis_scene
            # Force an internal packed shader texture to be modified before Save As.
            image=bpy.data.images['Save control fixture']; image.pixels[0]=.4321
            check('internal_texture_dirty_before_save',image.is_dirty)
            with bpy.context.temp_override(window=main,area=area,region=region):
                check('axes_save_as_invoked',bpy.ops.frelled.save(save_as=True)=={'RUNNING_MODAL'})
            return 1.
        if step==5:
            browser=next(( (w,a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type=='FILE_BROWSER'),None)
            check('save_as_opens_browser_without_image_popup',browser is not None)
            w,a=browser
            check('axes_browser_uses_fits_name',a.spaces.active.params.filename=='FRELLED_v6.0.0_display-sn.blend')
            check('internal_texture_packed_before_dialog',not bpy.data.images['Save control fixture'].is_dirty)
            r=next(r for r in a.regions if r.type=='WINDOW')
            with bpy.context.temp_override(window=w,area=a,region=r):
                bpy.ops.screen.screenshot(filepath=str(OUT/'axes-save-as.png'))
                bpy.ops.file.cancel()
            return .5
        if step==6:
            main.scene=s; modes.commit_mode(s,'3D')
            s.frelled['live_low']=0.; s.frelled['live_high']=1000.
            view.view_location=(5,-1,4); view.view_distance=25; view.view_perspective='ORTHO'
            area.tag_redraw(); return 1.
        if step in (7,9):
            name='3d-ortho' if step==7 else '3d-perspective'
            state['variant']=name
            state['variant_samples']={key:location_3d_to_region_2d(region,view,Vector((x,0,4)))
                                      for key,x in (('inside',2.5),('outside',8.5))}
            bpy.ops.screen.screenshot(filepath=str(OUT/(name+'-before.png')))
            with bpy.context.temp_override(window=main,area=area,region=region):
                bpy.ops.frelled.clip_border(xmin=int(region.width*.3),xmax=int(region.width*.5),
                                           ymin=int(region.height*.3),ymax=int(region.height*.7))
            return 1.
        if step in (8,10):
            name=state['variant']
            bpy.ops.screen.screenshot(filepath=str(OUT/(name+'-clipped.png')))
            before=np.asarray(Image.open(OUT/(name+'-before.png')).convert('RGB')).astype(float)
            after=np.asarray(Image.open(OUT/(name+'-clipped.png')).convert('RGB')).astype(float)
            def value(image,key):
                p=state['variant_samples'][key]
                return image[image.shape[0]-int(region.y+p.y),int(region.x+p.x)]
            check(name+'_keeps_inside',np.max(np.abs(value(before,'inside')-value(after,'inside')))<3)
            check(name+'_clips_outside',np.max(np.abs(value(before,'outside')-value(after,'outside')))>2)
            with bpy.context.temp_override(window=main,area=area,region=region): bpy.ops.frelled.clip_border()
            check(name+'_toggle_off',not view.use_clip_planes)
            if step==8:
                view.view_perspective='PERSP'; area.tag_redraw(); return 1.
        if step==11:
            (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
            viewer.unregister()
            check('clipping_groups_removed',not any(g.get('frelled_view_clip') for g in bpy.data.node_groups))
            (OUT/'gui-checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender(); return None
        return .5
    except Exception:
        (OUT/'gui-failure.txt').write_text(traceback.format_exc())
        viewer.unregister(); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(tick,first_interval=1.5)
