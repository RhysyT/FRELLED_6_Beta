"""Verify automatic flux dialogs through native Blender calculation operators."""
from pathlib import Path
import json
import sys
import traceback
import bpy
from mathutils import Euler, Vector

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/flux-sum/gui-autopopup'
sys.path.insert(0,str(ROOT/'FRELLED 6'))
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
else:
    import viewer
    from viewer import flux_sum as flux, regions, region_history, operations
    for module in (viewer.ui,viewer.analysis,viewer.navigation,viewer.regions,
                   viewer.queries,viewer.catalogue_queries,viewer.spectrum_ui):
        for cls in module.CLASSES:
            if issubclass(cls,bpy.types.Panel): cls.poll=classmethod(lambda cls,context:False)
    calls=[]
    original_invoke=flux.FRELLED_OT_flux_results.invoke
    def recorded_invoke(self,context,event):
        calls.append(dict(regions_only=self.regions_only,busy=operations.busy()))
        return original_invoke(self,context,event)
    flux.FRELLED_OT_flux_results.invoke=recorded_invoke
    viewer.register()
    region_history.ROOT=OUT/'histories'
    window=bpy.context.window
    actions=['GENERATE','CUBES','ARBITRARY','RECALCULATE']
    state=dict(step=0,index=0)
    checks=[]
    def check(value,name):
        assert value,name
        checks.append(name)
    def escape():
        window.event_simulate(type='ESC',value='PRESS')
        window.event_simulate(type='ESC',value='RELEASE')
    def select(*objects):
        for ob in bpy.context.selected_objects: ob.select_set(False)
        for ob in objects: ob.hide_set(False);ob.select_set(True)
        if objects:bpy.context.view_layer.objects.active=objects[-1]
    def tick():
        try:
            area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            scene=window.scene
            with bpy.context.temp_override(window=window,area=area,region=region):
                step=state['step']
                if step==0:
                    for ob in scene.objects:ob.hide_set(not(ob.get('frelled_region') or ob.get('frelled_flux_cloud')))
                    owner=scene.objects['Flux_001'];owner.rotation_euler=(0,0,0)
                    select(owner)
                    scene.frelled_mapping.product='VOXELS'
                    space=area.spaces.active
                    space.region_3d.view_location=Vector((3,8,2))
                    space.region_3d.view_distance=25
                    space.region_3d.view_rotation=Euler((1.0,0,.5)).to_quaternion()
                    space.region_3d.view_perspective='ORTHO'
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                    state['step']=1;return 1
                if step==1:
                    action=actions[state['index']]
                    owner=scene.objects['Flux_001']
                    cloud=flux.objects(scene)[0]
                    select(cloud) if action=='RECALCULATE' else select(cloud,owner)
                    if action=='CUBES':
                        # The simultaneous cloud still holds an earlier measurement.
                        stale=json.loads(cloud['frelled_flux_result']);stale['raw_sum']=-999
                        cloud['frelled_flux_result']=json.dumps(stale)
                    window.cursor_warp(area.x+area.width//2,area.y+area.height//2)
                    before=len(calls)
                    check(bpy.ops.frelled.mapping_placeholder('INVOKE_DEFAULT',action=action)=={'FINISHED'},action+' calculation finishes')
                    check(len(calls)==before+1,action+' automatically invokes dialog')
                    check(not calls[-1]['busy'],action+' dialog opens after busy state ends')
                    check(calls[-1]['regions_only']==(action!='RECALCULATE'),action+' uses current calculation results')
                    state['step']=2;return 1.5
                if step==2:
                    bpy.ops.screen.screenshot(filepath=str(OUT/(actions[state['index']].lower()+'-popup.png')))
                    escape();state['step']=3;return 1
                if step==3:
                    state['index']+=1
                    if state['index']<len(actions):state['step']=1;return .5
                    before=len(calls)
                    check(bpy.ops.frelled.flux_results('INVOKE_DEFAULT')=={'FINISHED'},'manual reopen remains available')
                    check(len(calls)==before+1,'manual dialog invocation')
                    state['step']=4;return 1.5
                if step==4:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'manual-reopen.png'))
                    escape();state['step']=5;return 1
                if step==5:
                    select()
                    before=len(calls)
                    try:result=bpy.ops.frelled.mapping_placeholder(action='CUBES')
                    except RuntimeError:result={'CANCELLED'}
                    check(result=={'CANCELLED'} and len(calls)==before,'failed calculation does not open results')
                    state['step']=6;return 1
                if step==6:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'no-selected-results.png'))
                    (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks,calls=calls),indent=2))
                    bpy.ops.wm.quit_blender();return None
        except Exception:
            (OUT/'failure.txt').write_text(traceback.format_exc())
            with bpy.context.temp_override(window=window):bpy.ops.wm.quit_blender()
            return None
        return .5
    bpy.app.timers.register(tick,first_interval=4)
