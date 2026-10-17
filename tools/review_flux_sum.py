"""Native viewport and flux-result dialog evidence, using isolated preferences."""
from pathlib import Path
import json
import sys
import traceback
import bpy
from mathutils import Euler, Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/flux-sum/gui'
sys.path.insert(0,str(ROOT/'FRELLED 6'))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import flux_sum as flux, mapping, regions, region_history
    dialog_calls=[]
    original_invoke=flux.FRELLED_OT_flux_results.invoke
    def recorded_invoke(self,context,event):
        dialog_calls.append(self.regions_only)
        return original_invoke(self,context,event)
    flux.FRELLED_OT_flux_results.invoke=recorded_invoke
    # Only the affected panel is needed in this isolated evidence window.
    for module in (viewer.ui,viewer.analysis,viewer.navigation,viewer.regions,
                   viewer.queries,viewer.catalogue_queries,viewer.spectrum_ui):
        for cls in module.CLASSES:
            if issubclass(cls,bpy.types.Panel): cls.poll=classmethod(lambda cls,context:False)
    viewer.register()
    region_history.ROOT=OUT/'histories'
    window=bpy.context.window
    state={'step':0}
    results={}
    def check(name,value):
        assert value,name
        results[name]=True
    def tick():
        try:
            area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            scene=window.scene
            with bpy.context.temp_override(window=window,area=area,region=region):
                step=state['step']
                if step==0:
                    for ob in scene.objects: ob.hide_set(not (ob.get('frelled_region') or ob.get('frelled_flux_cloud')))
                    owner=scene.objects['Flux_001'];owner.rotation_euler=(0,0,0)
                    for ob in bpy.context.selected_objects: ob.select_set(False)
                    owner.select_set(True);bpy.context.view_layer.objects.active=owner
                    scene.frelled_mapping.product='VOXELS'
                    check('GUI Arbitrary',bpy.ops.frelled.mapping_placeholder(action='ARBITRARY')=={'FINISHED'})
                    space=area.spaces.active
                    space.region_3d.view_location=Vector((3,8,2))
                    space.region_3d.view_distance=25
                    space.region_3d.view_rotation=Euler((1.0,0,.5)).to_quaternion()
                    space.region_3d.view_perspective='ORTHO'
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                    window.event_simulate(type='ESC',value='PRESS');window.event_simulate(type='ESC',value='RELEASE')
                    state['step']=1;return 2
                if step==1:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'points-visible.png'))
                    check('GUI visibility hide',bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='VOXELS')=={'FINISHED'})
                    state['step']=2;return 1
                if step==2:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'points-hidden.png'))
                    bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',product_key='VOXELS')
                    bpy.ops.frelled.mapping_placeholder(action='SELECT')
                    cloud=flux.objects(scene)[0]
                    check('GUI selection active cloud',bpy.context.object==cloud)
                    for ob in bpy.context.selected_objects:
                        if ob!=cloud:ob.select_set(False)
                    bpy.ops.object.mode_set(mode='EDIT')
                    state['step']=3;return 1
                if step==3:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'points-edit.png'))
                    import bmesh
                    cloud=bpy.context.edit_object
                    bm=bmesh.from_edit_mesh(cloud.data);bm.verts.ensure_lookup_table()
                    bmesh.ops.delete(bm,geom=[bm.verts[-1]],context='VERTS')
                    bmesh.update_edit_mesh(cloud.data)
                    bpy.ops.object.mode_set(mode='OBJECT')
                    check('GUI edited cloud recalculation',bpy.ops.frelled.mapping_placeholder(action='RECALCULATE')=={'FINISHED'})
                    check('GUI 119 vertices',json.loads(cloud['frelled_flux_result'])['voxel_count']==119)
                    window.cursor_warp(area.x+area.width//2,area.y+area.height//2)
                    check('GUI result dialog',dialog_calls==[True,False])
                    state['step']=4;return 2
                if step==4:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'flux-results.png'))
                    window.event_simulate(type='ESC',value='PRESS');window.event_simulate(type='ESC',value='RELEASE')
                    state['step']=5;return 1
                if step==5:
                    (OUT/'checks.json').write_text(json.dumps(results,indent=2))
                    bpy.ops.wm.quit_blender()
                    return None
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            with bpy.context.temp_override(window=window): bpy.ops.wm.quit_blender()
            return None
        return .5
    bpy.app.timers.register(tick,first_interval=4)
