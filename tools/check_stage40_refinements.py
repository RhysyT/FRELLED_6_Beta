"""Bounded native checks for recording preview, blackground, camera drag and project choice."""
import json
import hashlib
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import (animation_recording, camera_animation, direct_gpu, figure_blackground,
    figure_export, maps, project_folder, projection_gpu, region_annotations, regions, runtime, work_paths)

OUT=work_paths.directory('refinements')
checks=[]
bounds={}


def check(label,result):
    if not result: raise AssertionError(label)
    checks.append(label)
    print('PASS',label,flush=True)


def watch_popup(cls,key):
    original=cls.draw
    def draw(self,context):
        bounds[key]=context.region_popup
        original(self,context)
    cls.draw=draw


def click(window,x,y):
    window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=round(x),y=round(y))
    yield .1
    window.event_simulate(type='LEFTMOUSE',value='PRESS',x=round(x),y=round(y))
    yield .1
    window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=round(x),y=round(y))
    yield .2


def map_checks(context,target):
    scene=context.scene
    p=cam.data.frelled_image
    project_folder.set_directory(scene,str(OUT/'MapProject'))
    scene.frelled_analysis.filepath=direct_gpu.visible_item(scene)['manifest']['source']
    maps.generate(context,'FLUX')
    maps.generate(context,'PEAK')
    peak=next(ob for ob in maps.objects(scene,'PEAK') if ob.get('frelled_mapping_region')==target)
    peak.location.y+=10
    scene.frelled_figures.preset='PRINT'
    scene.frelled.show_fits=False
    for kind in ('ORTHO','PERSP'):
        cam.data.type=kind
        context.view_layer.update()
        figure_blackground.sync(scene)
        context.view_layer.update()
        backing=next(ob for ob in figure_blackground.objects(scene) if ob.get('frelled_blackground_camera')==cam)
        inverse=cam.matrix_world.normalized().inverted()
        depth=max(-(inverse @ backing.matrix_world @ Vector(v)).z for v in backing.bound_box)
        map_depth=max(-(inverse @ ob.matrix_world @ Vector(v)).z for ob in maps.objects(scene) for v in ob.bound_box)
        check(kind+' blackground behind generated maps',depth>map_depth)
        # Depth changes must preserve the region silhouette.
        def silhouette(ob):
            corners=[v.co for v in ob.data.vertices] if ob==backing else ob.bound_box
            points=[inverse @ ob.matrix_world @ Vector(v) for v in corners]
            return np.array([(v.x/-v.z,v.y/-v.z) if kind=='PERSP' else (v.x,v.y) for v in points])
        a,b=silhouette(target),silhouette(backing)
        check(kind+' blackground retains region framing',np.allclose(a.min(axis=0),b.min(axis=0),atol=1e-5)
            and np.allclose(a.max(axis=0),b.max(axis=0),atol=1e-5))
    cam.data.type='ORTHO'
    camera_animation.adopt(cam)
    old_vertices=[tuple(v.co) for v in backing.data.vertices]
    peak.location.y+=20
    context.view_layer.update()
    figure_blackground.sync(scene)
    backing=next(ob for ob in figure_blackground.objects(scene) if ob.get('frelled_blackground_camera')==cam)
    inverse=cam.matrix_world.normalized().inverted()
    new_depth=-(inverse @ backing.matrix_world @ backing.data.vertices[0].co).z
    map_depth=max(-(inverse @ peak.matrix_world @ Vector(v)).z for v in peak.bound_box)
    check('Blackground follows later map movement',new_depth>map_depth and old_vertices!=[tuple(v.co) for v in backing.data.vertices])
    before=[tuple(v.co) for v in backing.data.vertices]
    scene.frelled_annotations.text='Outside annotation'
    scene.cursor.location=target.location+Vector((0,10000,0))
    note=region_annotations.add(context)
    context.view_layer.update()
    figure_blackground.sync(scene)
    check('Annotations do not move blackground',before==[tuple(v.co) for v in backing.data.vertices])
    region_annotations.remove(note)
    figure_export.capture(context,cam,str(OUT/'peak-blackground'),'PNG')
    scene.frelled.show_fits=True
    scene.frelled_figures.preset='SCREEN'


def preview_checks(context):
    global diagnostic_recording
    scene=context.scene
    scene.frelled.velocity_ui=False
    scene.frelled.intensity_shading='MAXIMUM'
    p=cam.data.frelled_animation
    p.start,p.end,p.turn_frames=1,3,12
    p.format='PNG'
    p.filepath=str(OUT/'preview.png')
    job=animation_recording.Recording(context,cam)
    diagnostic_recording=job
    job.capture_frame()
    check('Recording leaves interactive GPU unpaused',not direct_gpu._paused)
    return job


class FRELLED_OT_drag_probe(bpy.types.Operator):
    bl_idname='frelled.drag_probe'
    bl_label='Camera drag check'
    def invoke(self,context,event):
        return context.window_manager.invoke_props_dialog(self,width=400)
    def draw(self,context):
        popup=context.region_popup
        bounds['drag']=popup
        p=cam.data.frelled_animation
        self.layout.prop(p,'altitude')
        self.layout.prop(p,'azimuth')
    def execute(self,context): return {'FINISHED'}


def run():
    global cam,area,region
    yield 1.
    runtime.setup()
    scene=bpy.context.scene
    fixture=Path(bpy.data.filepath)
    fixture_hash=hashlib.sha256(fixture.read_bytes()).hexdigest()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    for _ in range(160):
        if direct_gpu.status(scene)=='Direct GPU (limited occlusion)': break
        yield .1
    with bpy.context.temp_override(area=area,region=region):
        nz,ny,nx=direct_gpu.visible_item(scene)['manifest']['shape']
        extents=np.array((nx,nz*scene.frelled.spectral_stretch,ny))
        target=regions.create(bpy.context,'Refine_001','CUBOID',tuple(extents/2),np.diag(extents*.2))
        regions.display(target,'WIRE')
        for ob in bpy.context.selected_objects: ob.select_set(False)
        target.select_set(True)
        bpy.context.view_layer.objects.active=target
        cam=figure_export.create(bpy.context,target)
        cam.data.frelled_image.width,cam.data.frelled_image.height=480,360
        cam.data.frelled_image.fov=float(max(extents)*.45)
        figure_export.view(bpy.context,cam)
        p=cam.data.frelled_animation
        data={}
        for name in ('altitude','azimuth'):
            prop=p.bl_rna.properties[name]
            data[name]={key:getattr(prop,key) for key in ('hard_min','hard_max','soft_min','soft_max','step')}
        data['stored_altitude']=p.id_properties_ui('altitude').as_dict()
        (OUT/'drag-metadata.json').write_text(json.dumps(data,indent=2))
        print('DRAG_METADATA',data,flush=True)
        check('New altitude metadata uses bounded degree range',data['stored_altitude']['soft_min']==-90
              and data['stored_altitude']['soft_max']==90)
        p.id_properties_ui('altitude').update(soft_min=-1e30,soft_max=1e30)
        camera_animation.sync(scene)
        check('Existing altitude metadata repaired',p.id_properties_ui('altitude').as_dict()['soft_max']==90)
        bpy.utils.register_class(FRELLED_OT_drag_probe)
        bpy.ops.frelled.drag_probe('INVOKE_DEFAULT')
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'drag.png'))
    popup=bounds['drag']
    print('DRAG_BOUNDS',(popup.x,popup.y,popup.width,popup.height),flush=True)
    p=cam.data.frelled_animation
    p.altitude,p.azimuth=10.,100.
    window=bpy.context.window
    for name,offset in (('altitude',80),('azimuth',110)):
        x,y=popup.x+popup.width*.75,popup.y+popup.height-offset
        before=getattr(p,name)
        window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=round(x),y=round(y))
        yield .1
        window.event_simulate(type='LEFTMOUSE',value='PRESS',x=round(x),y=round(y))
        yield .1
        for delta in (8,16,24):
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=round(x+delta),y=round(y))
            yield .1
        window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=round(x+24),y=round(y))
        yield .2
        print('DRAG_VALUE',name,before,getattr(p,name),flush=True)
        check(name+' native drag changes gradually',.001<abs(getattr(p,name)-before)<10)
    bpy.context.window.event_simulate(type='ESC',value='PRESS')
    bpy.context.window.event_simulate(type='ESC',value='RELEASE')
    yield .2
    with bpy.context.temp_override(area=area,region=region):
        p.altitude,p.azimuth=0.,0.
        map_checks(bpy.context,target)
        job=preview_checks(bpy.context)
    for _ in range(80):
        area.tag_redraw()
        yield .1
        if direct_gpu._last_methods.get(scene.as_pointer())==(scene.get('frelled_dataset'),'MAXIMUM') and direct_gpu.status(scene)=='Direct GPU (limited occlusion)':
            break
    with bpy.context.temp_override(area=area,region=region):
        print('PREVIEW_STATE',direct_gpu.status(scene),direct_gpu.eligible(scene)[2],scene.frelled_encoding.renderer,
              scene.frelled.intensity_shading,dict(direct_gpu._paused),flush=True)
    check('Live recording preview draws Maximum',direct_gpu._last_methods.get(scene.as_pointer())==
          (scene.get('frelled_dataset'),'MAXIMUM') and direct_gpu.status(scene)=='Direct GPU (limited occlusion)')
    bpy.ops.screen.screenshot(filepath=str(OUT/'recording-preview.png'))
    job.capture_frame()
    check('Frame capture retains live GPU suppression',all(direct_gpu.MARKER in ob for _,ob in direct_gpu.projection_objects(scene)))
    yield .5
    check('Second camera frame retains live Maximum preview',not direct_gpu._paused and
          direct_gpu._last_methods.get(scene.as_pointer())[1]=='MAXIMUM')
    job.cancelled=True
    job.finish()
    check('Recording cancellation restores state',camera_animation._recording is None and not direct_gpu._paused)
    p.turn_frames=0
    from viewer import project_management
    watch_popup(project_folder.FRELLED_OT_project_setup,'project')
    watch_popup(project_management.FRELLED_OT_declare_project,'placement')
    with bpy.context.temp_override(area=area,region=region):
        scene.frelled_project.directory=''
        p.filepath=''
        result=bpy.ops.frelled.animation_path('INVOKE_DEFAULT')
        check('Movie browser offers project setup',result=={'FINISHED'} and len(project_folder._pending)==1)
        token=next(iter(project_folder._pending))
    yield .4
    bpy.ops.screen.screenshot(filepath=str(OUT/'project-offer.png'))
    # Native cancellation must discard the queued browser, without creating a project.
    bpy.context.window.event_simulate(type='ESC',value='PRESS')
    bpy.context.window.event_simulate(type='ESC',value='RELEASE')
    yield .3
    check('Cancelling project offer leaves no output',not project_folder._pending and not scene.frelled_project.directory)
    with bpy.context.temp_override(area=area,region=region):
        bpy.ops.frelled.animation_path('INVOKE_DEFAULT')
        token=next(iter(project_folder._pending))
    yield .3
    popup=bounds['project']
    yield from click(bpy.context.window_manager.windows[0],popup.x+popup.width*.2,popup.y+35)
    yield .5
    browser_window=next(w for w in bpy.context.window_manager.windows if any(a.type=='FILE_BROWSER' for a in w.screen.areas))
    browser_area=next(a for a in browser_window.screen.areas if a.type=='FILE_BROWSER')
    new_project=OUT/'ChosenProject'
    new_project.mkdir()
    browser_area.spaces.active.params.directory=(str(new_project)+os.sep).encode()
    print('PROJECT_BROWSER',browser_area.spaces.active.active_operator.bl_idname,
          browser_area.spaces.active.params.directory,flush=True)
    yield .3
    with bpy.context.temp_override(window=browser_window,area=browser_area):
        print('PROJECT_BROWSER_EXECUTE',bpy.ops.file.execute(),flush=True)
    for _ in range(150):
        yield .1
        if project_folder._pending.get(token,{}).get('owner')=='declaration':
            # The retained fixture borrows another project's PNGs. Keep them in
            # place through the existing placement decision, as a user would.
            if 'placement' not in bounds: continue
            popup=bounds['placement']
            yield from click(bpy.context.window_manager.windows[0],popup.x+popup.width*.83,popup.y+35)
        if scene.frelled_project.directory and not project_folder._pending:
            break
    print('PROJECT_STATE',scene.frelled_project.directory,scene.frelled_project.status,
          [(key,value['owner']) for key,value in project_folder._pending.items()],flush=True)
    bpy.ops.screen.screenshot(filepath=str(OUT/'project-after-choice.png'))
    check('Chosen project is declared and saved',(new_project/'Intensity.blend').is_file())
    movie=next(((w,a) for w in bpy.context.window_manager.windows for a in w.screen.areas
        if a.type=='FILE_BROWSER' and a.spaces.active.active_operator.bl_idname=='FRELLED_OT_animation_path'),None)
    check('Movie browser resumes after choosing project',movie is not None)
    window,browser=movie
    check('Movie browser starts in chosen project Movies folder',Path(os.fsdecode(browser.spaces.active.params.directory)).resolve()==new_project/'Movies')
    with bpy.context.temp_override(window=window,area=browser):
        bpy.ops.screen.screenshot(filepath=str(OUT/'movie-browser.png'))
    for w in list(bpy.context.window_manager.windows):
        for a in w.screen.areas:
            if a.type=='FILE_BROWSER':
                with bpy.context.temp_override(window=w,area=a): bpy.ops.file.cancel()
    check('Retained source blend preserved',hashlib.sha256(fixture.read_bytes()).hexdigest()==fixture_hash)
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
    bpy.ops.wm.quit_blender()


def tick():
    try: return next(flow)
    except StopIteration: return None
    except Exception:
        error=traceback.format_exc()
        print(error,flush=True)
        (OUT/'failure.txt').write_text(error)
        with bpy.context.temp_override(area=area,region=region):
            if camera_animation._recording:
                # Close any diagnostic recording before destroying the UI context.
                for value in list(globals().values()):
                    if isinstance(value,animation_recording.Recording): value.finish()
        bpy.ops.wm.quit_blender()
        return None


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
flow=run()
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
