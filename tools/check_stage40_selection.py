"""Native map controls, parent-slice gates, FITS picking and GPU edit-mode checks."""
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from bpy_extras.view3d_utils import location_3d_to_region_2d

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import (component_controls, component_visibility, direct_gpu, geometry, jobs,
    mapping, maps, map_legend, modes, native_fits, project_folder, region_axes, regions,
    renderer_transition, runtime, saving, slice_mesh, work_paths)

OUT=work_paths.directory('selection')
checks=[]
bounds={}


def check(label,result):
    if not result: raise AssertionError(label)
    checks.append(label)
    print('PASS',label,flush=True)


def settle(scene):
    for _ in range(240):
        area.tag_redraw()
        yield .05
        if jobs.active or modes.active_build or renderer_transition.busy(): continue
        if scene.frelled_encoding.renderer=='GPU' and direct_gpu.status(scene)!='Direct GPU (limited occlusion)': continue
        return
    raise AssertionError((direct_gpu.status(scene),scene.frelled.status))


def select_fits(scene,expected,label):
    with bpy.context.temp_override(area=area,region=region):
        source=direct_gpu.objects(scene)[0]
        for ob in bpy.context.selected_objects: ob.select_set(False)
        point=Vector((nx*.2,nz*scene.frelled.spectral_stretch/2,ny*.8))
        pos=location_3d_to_region_2d(region,area.spaces.active.region_3d,point)
        bpy.ops.view3d.select(location=(round(pos.x),round(pos.y)))
        check(label,(source in bpy.context.selected_objects)==expected)
        return source


class FRELLED_OT_map_drag(bpy.types.Operator):
    bl_idname='frelled.map_drag_check'
    bl_label='Normalised map drag check'
    def invoke(self,context,event):
        return context.window_manager.invoke_props_dialog(self,width=400)
    def draw(self,context):
        bounds['drag']=context.region_popup
        p=context.scene.frelled_mapping.peak
        mapping.level_field(self.layout,p,'minimum','map',text='Min')
        mapping.level_field(self.layout,p,'maximum','map',text='Max')
    def execute(self,context): return {'FINISHED'}


def map_controls(scene):
    p=scene.frelled_mapping.peak
    p.map_scaling='NORMALISED'
    p.minimum,p.maximum=.2,.8
    for name in ('map_minimum','map_maximum','minimum_contour','maximum_contour','minimum_surface','maximum_surface'):
        prop=p.bl_rna.properties[name+'_normalised']
        check(name+' normalised soft range and step',prop.soft_min==0 and prop.soft_max==1 and prop.step==.5
              and prop.hard_min<0 and prop.hard_max>1)
    p.map_minimum_normalised=-.2
    p.map_maximum_normalised=1.2
    check('Normalised ranges remain soft limits',np.allclose((p.minimum,p.maximum),(-.2,1.2)))
    p.minimum,p.maximum=.2,.8
    bpy.utils.register_class(FRELLED_OT_map_drag)
    with bpy.context.temp_override(area=area,region=region): bpy.ops.frelled.map_drag_check('INVOKE_DEFAULT')
    yield .4
    popup=bounds['drag']
    for field,offset in (('minimum',80),('maximum',110)):
        x,y=popup.x+popup.width*.75,popup.y+popup.height-offset
        before=getattr(p,field)
        window=bpy.context.window_manager.windows[0]
        window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=round(x),y=round(y))
        yield .1
        window.event_simulate(type='LEFTMOUSE',value='PRESS',x=round(x),y=round(y))
        yield .1
        for delta in (8,16,24):
            window.event_simulate(type='MOUSEMOVE',value='NOTHING',x=round(x+delta),y=round(y))
            yield .1
        window.event_simulate(type='LEFTMOUSE',value='RELEASE',x=round(x+24),y=round(y))
        yield .2
        change=getattr(p,field)-before
        print('MAP_DRAG',field,before,getattr(p,field),flush=True)
        check(field+' native drag uses halved increments',abs(abs(change)-.08)<.003)
    bpy.ops.screen.screenshot(filepath=str(OUT/'map-controls.png'))
    window.event_simulate(type='ESC',value='PRESS');window.event_simulate(type='ESC',value='RELEASE')
    yield .2


def mode(scene,target):
    with bpy.context.temp_override(area=area,region=region): modes.request_mode(scene,target)
    yield from settle(scene)
    check('Mode '+target+' completes',modes.current(scene)==target)


def edits(scene):
    for method in ('ACCUMULATION','MAXIMUM','MEAN','SUM','MEDIAN','MINIMUM','VELOCITY'):
        scene.frelled.velocity_ui=method=='VELOCITY'
        if method!='VELOCITY': scene.frelled.intensity_shading=method
        yield from settle(scene)
        source=select_fits(scene,True,method+' FITS mouse picking')
        with bpy.context.temp_override(area=area,region=region):
            bpy.context.view_layer.objects.active=source
            bpy.ops.object.mode_set(mode='EDIT')
        yield from settle(scene)
        check(method+' edit mode draws without fallback',not direct_gpu._pending_fallbacks and not direct_gpu._failures)
        before=direct_gpu.geometry_stamp(source)
        mesh_count=len(bpy.data.meshes)
        bm=bmesh.from_edit_mesh(source.data);bm.verts.ensure_lookup_table()
        old=bm.verts[0].co.copy();bm.verts[0].co.x+=.1
        bmesh.update_edit_mesh(source.data)
        source.update_tag(refresh={'DATA'})
        yield from settle(scene)
        stamp=direct_gpu.geometry_stamp(source)
        check(method+' edit vertices refresh GPU geometry',stamp!=before)
        with slice_mesh.source(source) as readable:
            check(method+' live edit coordinates are current',np.allclose(readable.vertices[0].co,bm.verts[0].co))
        renderers=[e['renderer'] for e in direct_gpu._entries.values() if e['scene']==scene and e['projection']==scene['frelled_projection']]
        check(method+' edited FITS pixels remain visible',bool(renderers) and any(np.max(np.asarray(r.target[0].read()))>0 for r in renderers if r.target))
        check(method+' edit reads allocate no Blender meshes',len(bpy.data.meshes)==mesh_count)
        if method=='MAXIMUM':
            view=area.spaces.active.region_3d
            previous=view.view_rotation.copy()
            view.view_rotation=Vector((1,-.2,.3)).to_track_quat('Z','Y')
            yield .4
            check('Orbiting retains the editable FITS stack',source.visible_get() and source==direct_gpu.objects(scene)[0])
            view.view_rotation=previous
            yield .3
            bpy.ops.screen.screenshot(filepath=str(OUT/'edit-maximum.png'))
        bm.verts[0].co=old
        bmesh.update_edit_mesh(source.data)
        with bpy.context.temp_override(area=area,region=region): bpy.ops.object.mode_set(mode='OBJECT')
        yield from settle(scene)
        check(method+' object mode restores visible GPU',not direct_gpu._pending_fallbacks and source.display_type!='BOUNDS'
              and native_fits.hidden(direct_gpu.eligible(scene)[1]))
    scene.frelled.velocity_ui=False


def children(scene,target):
    return [ob for ob in scene.objects if component_visibility.category(ob)=='maps' and
        (ob.get('frelled_mapping_region')==target or any(c.get('frelled_mapping_region')==target for c in ob.users_collection))]


def run():
    global area,region,nx,ny,nz
    yield 1.
    runtime.setup()
    scene=bpy.context.scene
    fixture=Path(bpy.data.filepath);fixture_hash=hashlib.sha256(fixture.read_bytes()).hexdigest()
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    area.spaces.active.show_region_ui=False
    view=area.spaces.active.region_3d
    nz,ny,nx=direct_gpu.visible_item(scene)['manifest']['shape']
    view.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    view.view_location=(nx/2,nz*scene.frelled.spectral_stretch/2,ny/2)
    view.view_distance=max(nx,ny,nz*scene.frelled.spectral_stretch)*1.6
    view.view_perspective='ORTHO'
    if '--map-controls-only' in sys.argv:
        yield from settle(scene)
        yield from map_controls(scene)
        (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,blender=bpy.app.version_string),indent=2))
        print('MAP_STEPS_DONE',len(checks),flush=True)
        bpy.ops.wm.quit_blender()
        return
    component_controls.set_group_selectable(scene,'fits',True)
    yield from settle(scene)
    select_fits(scene,True,'Fresh GPU volume mouse picking')
    component_controls.set_group_selectable(scene,'fits',False)
    select_fits(scene,False,'Disabled FITS selection blocks mouse picking')
    component_controls.set_group_selectable(scene,'fits',True)
    yield from map_controls(scene)
    yield from mode(scene,'2D')
    yield from mode(scene,'3D')
    select_fits(scene,True,'FITS picking survives 3D/2D/3D')
    yield from edits(scene)
    with bpy.context.temp_override(area=area,region=region):
        extents=np.array((nx,nz*scene.frelled.spectral_stretch,ny))
        target=regions.create(bpy.context,'Slice_001','CUBOID',tuple(extents/2),np.diag(extents*.2))
        regions.display(target,'WIRE')
        for ob in bpy.context.selected_objects: ob.select_set(False)
        target.select_set(True);bpy.context.view_layer.objects.active=target
        project_folder.set_directory(scene,str(OUT/'Project'))
        scene.frelled_analysis.filepath=direct_gpu.visible_item(scene)['manifest']['source']
        region_axes.generate(bpy.context)
        p=scene.frelled_mapping.peak
        p.minimum,p.maximum=0.,1.
        maps.generate(bpy.context,'PEAK')
    yield from settle(scene)
    select_fits(scene,True,'FITS picking survives region maps and axes')
    yield from mode(scene,'2D')
    manifest=modes.manifest(scene)
    for projection in ('XY','XZ','ZY'):
        modes.project(scene,projection)
        scene.frame_set(len(manifest['indices'][projection])//2+1)
        check(projection+' colour bar follows the slice immediately',any(ob.visible_get()
              for coll in map_legend.collections(scene) if coll.get('frelled_mapping_region')==target for ob in coll.objects))
        yield .3
        baseline={ob.name for ob in children(scene,target) if ob.visible_get()}
        check(projection+' parent and map shown on intersecting slice',target.visible_get() and bool(baseline)
              and any(ob.get('frelled_scientific_map') and ob.visible_get() for ob in children(scene,target)))
        if projection=='XY': bpy.ops.screen.screenshot(filepath=str(OUT/'maps-inside.png'))
        scene.frame_set(1)
        yield .3
        check(projection+' off-slice parent hides all maps and axes',not target.visible_get()
              and all(not ob.visible_get() and ob.hide_render for ob in children(scene,target)))
        check(projection+' off-slice colour bars do not replace main axes',not map_legend.any_visible(scene))
        if projection=='XY': bpy.ops.screen.screenshot(filepath=str(OUT/'maps-outside.png'))
        scene.frame_set(len(manifest['indices'][projection])//2+1)
        check(projection+' colour bar restores before another timer tick',any(ob.visible_get()
              for coll in map_legend.collections(scene) if coll.get('frelled_mapping_region')==target for ob in coll.objects))
        yield .3
        check(projection+' returning slice restores map visibility',baseline=={ob.name for ob in children(scene,target) if ob.visible_get()})
    component_controls.set_group_visible(scene,'maps',False)
    scene.frame_set(1)
    scene.frame_set(len(manifest['indices']['ZY'])//2+1)
    yield .3
    check('Master maps visibility remains respected',all(not ob.visible_get() for ob in children(scene,target)))
    component_controls.set_group_visible(scene,'maps',True)
    yield .3
    check('Re-enabling maps restores intersecting children',any(ob.visible_get() for ob in children(scene,target)))
    scene.frelled.show_fits=False;scene.frame_set(1)
    yield .3
    check('No displayed slice preserves existing region/map behaviour',target.visible_get() and any(ob.visible_get() for ob in children(scene,target)))
    scene.frelled.show_fits=True
    yield from mode(scene,'3D')
    view.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    yield from settle(scene)
    select_fits(scene,True,'FITS remains selectable after map slice changes')
    with bpy.context.temp_override(area=area,region=region):
        p=scene.frelled_mapping.peak;p.map_scaling='NORMALISED'
        p.minimum,p.maximum=.15,.85
        path=OUT/'Project/selection.blend'
        check('Save through supported project API',saving.save_project(str(path))=={'FINISHED'})
        bpy.ops.wm.open_mainfile(filepath=str(path))
    yield 1.
    scene=bpy.context.scene
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    yield from settle(scene)
    check('Normalised limits survive reopen',np.allclose((scene.frelled_mapping.peak.minimum,scene.frelled_mapping.peak.maximum),(.15,.85)))
    select_fits(scene,True,'FITS picking survives save/reopen')
    check('Input fixture blend preserved',hashlib.sha256(fixture.read_bytes()).hexdigest()==fixture_hash)
    (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,blender=bpy.app.version_string),indent=2))
    print('STAGE40_SELECTION_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try: return next(flow)
    except StopIteration: return None
    except Exception:
        error=traceback.format_exc();print(error,flush=True)
        (OUT/'failure.txt').write_text(error)
        with bpy.context.temp_override(area=area,region=region):
            if bpy.context.object and bpy.context.object.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.wm.quit_blender()
        return None


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
flow=run()
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
