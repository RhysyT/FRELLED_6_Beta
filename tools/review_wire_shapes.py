"""Inspect highlighted default region primitives and evaluated geometry."""
from pathlib import Path
import sys,json,traceback
import bpy
import numpy as np
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/wire-selection'
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0,str(ROOT/'FRELLED 6'))
import viewer
from viewer import regions,runtime,region_selection as highlight
viewer.register()
step=0
report={}
def run():
    global step
    try:
        s=bpy.context.scene
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        space=area.spaces.active
        if step==0:
            s['frelled_viewer']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup()
            s.frelled_regions.display='WIRE'
            with bpy.context.temp_override(area=area,region=region):
                for i,shape in enumerate(('CUBOID','SPHERE','CONE','CYLINDER','MONKEY','WHOLE_CUBE')):
                    ob=regions.create(bpy.context,('WholeCube' if shape=='WHOLE_CUBE' else shape)+'_001',shape,((i%3-1)*5,0,3 if i<3 else -3),np.eye(3)*3)
                    ob.select_set(True)
                for ob in s.objects:ob.select_set(True)
            bpy.context.view_layer.objects.active=s.objects['SPHERE_001']
            space.show_region_ui=space.show_region_toolbar=False
            space.region_3d.view_rotation=Euler((1.25,0,.12),'XYZ').to_quaternion()
            space.region_3d.view_location=(0,0,0);space.region_3d.view_distance=24
            space.region_3d.view_perspective='ORTHO'
            s.cursor.location=(0,0,-6)
        elif step==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'20-default-shapes.png'))
            report['default_meshes']={ob.name:[len(ob.data.vertices),len(ob.data.edges)] for ob in s.objects}
            with bpy.context.temp_override(area=area,region=region):
                assert len(highlight.highlighted(bpy.context))==6
            report['all_six_highlighted']=True
            for ob in s.objects:ob.select_set(ob.name=='MONKEY_001')
            bpy.context.view_layer.objects.active=s.objects['MONKEY_001']
            mod=s.objects['MONKEY_001'].modifiers.new('Evaluated geometry check','SUBSURF');mod.levels=1
            s.objects['MONKEY_001'].scale=(1.2,.8,1)
        elif step==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'21-evaluated-mesh.png'))
            ob=s.objects['MONKEY_001'];evaluated=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            assert len(evaluated.data.edges)>len(ob.data.edges)
            report['modifier_evaluated_edges']=len(evaluated.data.edges)
            assert any(key[0]==ob.as_pointer() for key in highlight._cache)
            report['evaluated_mesh_cached']=True
            for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
        elif step==3:
            with bpy.context.temp_override(area=area,region=region):assert not highlight.highlighted(bpy.context)
            assert not highlight._cache
            report['delete_clears_highlight_and_cache']=True
            (OUT/'shape-checks.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender();return None
        step+=1;area.tag_redraw();return 2
    except Exception:
        report['failure']=traceback.format_exc()
        (OUT/'shape-checks.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(run,first_interval=3)

