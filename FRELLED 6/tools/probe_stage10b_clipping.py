"""Inspect native Alt+B drawing in a task-owned viewport, without source edits."""
from pathlib import Path
import json, sys
import bpy
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10b/refinements-2026-10-13'
OUT.mkdir(parents=True,exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
if '--preferences' in sys.argv:
    bpy.context.preferences.view.show_splash = False; bpy.ops.wm.save_userpref()
else:
    sys.path.insert(0,str(ROOT))
    import viewer
    bpy.context.scene['frelled_viewer']=True
    viewer.register()
    state = {'step':0}
    def tick():
        step = state['step']; state['step'] += 1
        s=bpy.context.scene
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        view=area.spaces.active.region_3d
        if step == 0:
            for ob in list(s.objects): bpy.data.objects.remove(ob,do_unlink=True)
            s['frelled_viewer']=True
            mesh=bpy.data.meshes.new('Clip probe'); mesh.from_pydata([(0,0,0),(10,0,0),(10,0,8),(0,0,8)],[],[(0,1,2,3)])
            ob=bpy.data.objects.new('Clip probe',mesh); s.collection.objects.link(ob)
            mat=bpy.data.materials.new('Clip probe'); mat.use_nodes=True; mat.surface_render_method='BLENDED'
            mat['frelled_owner']='clip-probe'
            mat.node_tree.nodes.clear()
            em=mat.node_tree.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(1,1,1,1)
            out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial'); mat.node_tree.links.new(em.outputs[0],out.inputs['Surface'])
            mesh.materials.append(mat)
            area.spaces.active.shading.type='MATERIAL'
            with bpy.context.temp_override(area=area,region=region): bpy.ops.view3d.view_axis(type='FRONT')
            view.view_location=(5,0,4); view.view_distance=15
            area.tag_redraw()
        elif step == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'native-unclipped.png'))
            with bpy.context.temp_override(area=area,region=region):
                bpy.ops.frelled.clip_border(xmin=int(region.width*.3),xmax=int(region.width*.5),
                                         ymin=int(region.height*.3),ymax=int(region.height*.7))
            (OUT/'native-clip.json').write_text(json.dumps(dict(enabled=view.use_clip_planes,
                planes=[list(p) for p in view.clip_planes]),indent=2))
        elif step == 2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'native-clipped.png'))
            with bpy.context.temp_override(area=area,region=region): bpy.ops.frelled.clip_border()
        elif step == 3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'clipping-cleared.png'))
            viewer.unregister(); bpy.ops.wm.quit_blender(); return None
        return 2.
    bpy.app.timers.register(tick,first_interval=1.5)
