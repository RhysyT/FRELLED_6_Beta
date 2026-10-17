"""Compare native wire selection settings in an isolated disposable viewer."""
from pathlib import Path
import sys, json, traceback
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'FRELLED 6/work/wire-selection'
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==(OUT/'config').resolve()
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0,str(ROOT/'FRELLED 6'))
import viewer
from viewer import regions, runtime
viewer.register()
step=0
def run():
    global step
    try:
        s=bpy.context.scene
        area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
        space=area.spaces.active
        theme=bpy.context.preferences.themes[0].view_3d
        if step==0:
            s['frelled_viewer']=True
            for ob in list(s.objects): bpy.data.objects.remove(ob,do_unlink=True)
            runtime.setup()
            region=next(r for r in area.regions if r.type=='WINDOW')
            with bpy.context.temp_override(area=area,region=region):
                for i in range(3):
                    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=(i*3-3,0,0))
                    ob=bpy.context.object; ob.name=['Unselected','Selected','Active'][i]
                    ob['frelled_region']='SPHERE'
                    regions.set_colour(ob,(.1,.65,.25));regions.display(ob,'WIRE')
                for ob in s.objects:ob.select_set(ob.name!='Unselected')
            space.region_3d.view_rotation=Euler((1.3,0,.15),'XYZ').to_quaternion()
            space.region_3d.view_location=(0,0,0);space.region_3d.view_distance=16
            space.region_3d.view_perspective='ORTHO'
            s.cursor.location=(0,0,-4)
            (OUT/'native-settings.json').write_text(json.dumps({k:str(getattr(theme,k)) for k in ('outline_width','object_active','object_selected','wire')},indent=2))
        elif step==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'01-original.png'))
            theme.outline_width=3
        elif step==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'02-outline3.png'))
            theme.outline_width=1
            for ob in s.objects:ob.show_wire=True
        elif step==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'03-show-wire.png'))
            space.shading.wireframe_color_type='THEME'
        elif step==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'04-theme.png'))
            space.shading.wireframe_color_type='OBJECT'
            for ob in s.objects:
                ob.show_wire=False
                if ob.select_get():ob.color=(*getattr(theme,'object_active' if ob==bpy.context.view_layer.objects.active else 'object_selected'),1)
        elif step==5:
            bpy.ops.screen.screenshot(filepath=str(OUT/'05-selection-colour.png'))
            bpy.ops.wm.quit_blender();return None
        step+=1
        area.tag_redraw()
        return 2
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(run,first_interval=3)
