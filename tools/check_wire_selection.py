"""Native wire highlight checks with disposable geometry and isolated preferences."""
from pathlib import Path
import sys, json, traceback
import bpy
import numpy as np
from mathutils import Euler
from bpy_extras.view3d_utils import location_3d_to_region_2d
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/wire-selection'
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0,str(ROOT/'FRELLED 6'))
import viewer
from viewer import regions, runtime, region_selection as highlight
viewer.register()
step=0
report={'checks':[]}
original={}

def check(condition,message):
    assert condition,message
    report['checks'].append(message)

def snapshot(ob):
    return (regions.topology(ob.data), tuple(ob.color),tuple(ob.active_material.diffuse_color),
            tuple(tuple(v.co) for v in ob.data.vertices))

def run():
    global step, original
    try:
        s=bpy.context.scene
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        space=area.spaces.active
        region=next(r for r in area.regions if r.type=='WINDOW')
        def names():
            with bpy.context.temp_override(area=area,region=region):
                return {ob.name for ob in highlight.highlighted(bpy.context)}
        def shot(name):
            bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
        if step==0:
            s['frelled_viewer']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup()
            with bpy.context.temp_override(area=area,region=region):
                for i in range(3):
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(i*3-3,0,0))
                    ob=bpy.context.object;ob.name=['Unselected','Selected','Active'][i]
                    ob['frelled_region']='SPHERE'
                    regions.set_colour(ob,(.1,.65,.25));regions.display(ob,'WIRE')
                for ob in s.objects:ob.select_set(ob.name!='Unselected')
            original={ob.name:snapshot(ob) for ob in s.objects}
            space.region_3d.view_rotation=Euler((1.3,0,.15),'XYZ').to_quaternion()
            space.region_3d.view_location=(0,0,0);space.region_3d.view_distance=16
            space.region_3d.view_perspective='ORTHO'
            s.cursor.location=(0,0,-4)
            edges=np.array([[[-2,0,0],[2,0,0]],[[-2,1,0],[-1,1,0]],[[.2,1,0],[.8,1,0]]])
            clipped=highlight.clipped_segments(edges,[(1,0,0,0),(-1,0,0,1)])
            check(np.allclose(clipped,[[[0,0,0],[1,0,0]],[[.2,1,0],[.8,1,0]]]),'Alt+B segment clipping retains crossings and excludes outside edges')
            check(highlight.clipped_segments(np.empty((0,2,3)),[(1,0,0,0)]).shape==(0,2,3),'Empty mesh clipping is safe')
        elif step==1:
            check(names()=={'Selected','Active'},'Only selected wire regions highlighted')
            check(bool(highlight._cache),'Native draw created cached wire batches')
            check(all(snapshot(ob)==original[ob.name] for ob in s.objects),'Highlight leaves mesh, object colours and materials unchanged')
            shot('10-highlight-selected-active')
            # Exercise Blender's normal selection operator rather than a FRELLED-only selection path.
            point=location_3d_to_region_2d(region,space.region_3d,s.objects['Unselected'].location)
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.view3d.select(location=(round(point.x),round(point.y)))
        elif step==2:
            check(names()=={'Unselected'},'Native viewport selection moves highlight to newly selected region')
            check(bpy.context.view_layer.objects.active.name=='Unselected','Native viewport click changes active region')
            shot('11-native-selection')
            s.objects['Unselected'].hide_set(True)
        elif step==3:
            check(not names(),'Hidden selected regions have no highlight')
            s.objects['Unselected'].hide_set(False)
            for ob in s.objects:ob.select_set(True)
            bpy.context.view_layer.objects.active=s.objects['Active']
            regions.display(s.objects['Selected'],'SOLID')
        elif step==4:
            check(names()=={'Unselected','Active'},'Solid selected region keeps native highlighting')
            shot('12-solid-and-wire')
            space.overlay.show_overlays=False
            check(not names(),'Overlays toggle hides wire highlighting')
            space.overlay.show_overlays=True
            space.overlay.show_outline_selected=False
            check(not names(),'Selection outline toggle hides wire highlighting')
            space.overlay.show_outline_selected=True
            s['frelled_viewer']=False
            check(not names(),'Ordinary Blender scenes excluded')
            s['frelled_viewer']=True
            with bpy.context.temp_override(area=area,region=region):bpy.ops.object.mode_set(mode='EDIT')
            check(not names(),'Edit mode keeps native vertex and edge selection display')
            with bpy.context.temp_override(area=area,region=region):bpy.ops.object.mode_set(mode='OBJECT')
            regions.display(s.objects['Selected'],'WIRE')
            for ob in s.objects:ob.select_set(ob.name=='Active')
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.ed.undo_push(message='Before wire move')
                s.objects['Active'].location.z+=1
                bpy.ops.ed.undo_push(message='After wire move')
        elif step==5:
            shot('13-transformed')
            with bpy.context.temp_override(area=area,region=region):bpy.ops.ed.undo()
            check(abs(bpy.context.scene.objects['Active'].location.z)<1e-5,'Native undo restores wire position')
        elif step==6:
            check(names()=={'Active'},'Highlight survives undo')
            with bpy.context.temp_override(area=area,region=region):bpy.ops.ed.redo()
            check(abs(bpy.context.scene.objects['Active'].location.z-1)<1e-5,'Native redo restores moved position')
        elif step==7:
            check(names()=={'Active'},'Highlight survives redo')
            space.shading.type='SOLID'
        elif step==8:
            shot('14-plain-surfaces')
            space.shading.type='MATERIAL'
            point=location_3d_to_region_2d(region,space.region_3d,s.objects['Active'].location)
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.clip_border(xmin=round(point.x),xmax=round(point.x+100),ymin=round(point.y-100),ymax=round(point.y+100))
        elif step==9:
            check(space.region_3d.use_clip_planes,'Native Alt+B clip enabled')
            shot('15-clipped')
            with bpy.context.temp_override(area=area,region=region):bpy.ops.frelled.clip_border()
            for ob in s.objects:ob.select_set(False)
        elif step==10:
            check(not names(),'Deselection removes highlight')
            check(all(snapshot(ob)==original[ob.name] for ob in s.objects),'Colours and topology preserved after selection, mode switches and undo/redo')
            shot('16-deselected')
            bpy.context.view_layer.objects.active=s.objects['Active']
            s.objects['Active'].select_set(True)
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'saved-selection.blend'))
            bpy.ops.wm.open_mainfile(filepath=str(OUT/'saved-selection.blend'))
        elif step==11:
            check(names()=={'Active'},'Selected wire highlighting restored after save/reopen')
            shot('17-reopened')
            check(not bpy.context.preferences.use_preferences_save,'Preference autosave remains disabled')
            check(bpy.context.preferences.themes[0].view_3d.outline_width==1,'Global outline thickness unchanged')
            viewer.unregister()
            check(highlight._handle is None and not highlight._cache,'Unregister releases draw handler and cached batches')
            check(highlight.changed not in bpy.app.handlers.depsgraph_update_post,'Unregister removes geometry handler')
            (OUT/'checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender();return None
        step+=1
        area.tag_redraw()
        return 2
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'checks.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(run,first_interval=3,persistent=True)
