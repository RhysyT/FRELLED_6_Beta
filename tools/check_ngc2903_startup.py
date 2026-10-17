"""Verify embedded auto-start and selection overlays in a separate GUI process."""
import bpy
import json
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parents[1]/'feasibility/ngc2903_imports'
phase=0
checks=[]
directions=[(0,0,6),(0,0,-6),(0,6,0),(0,-6,0),(6,0,0),(-6,0,0)]

def tick():
    global phase
    window=bpy.context.window_manager.windows[0]
    scene=window.scene
    area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    if phase>0:
        name=('NGC2903_XY','NGC2903_XZ','NGC2903_ZY')[(phase-1)//2]
        reverse=(phase-1)%2==1
        visible=[c.name for c in bpy.data.collections if not c.hide_viewport]
        order=[bool(ob.data.get('ngc2903_reversed',False)) for ob in bpy.data.collections[name].objects]
        checks.append(dict(projection=name,reverse=reverse,visible=visible,order_flags=order,
                           passed=visible==[name] and (not scene.get('ngc2903_reverse_material_order') or all(flag==reverse for flag in order))))
    if phase==6:
        state=bpy.app.driver_namespace.get('_ngc2903_switcher',{})
        report=dict(method=scene['import_method'],autoexec_failed=bpy.app.autoexec_fail,
                    auto_start_active=state.get('active',False),checks=checks,
                    overlays=area.spaces.active.overlay.show_overlays,
                    selected_outlines=area.spaces.active.overlay.show_outline_selected)
        report['passed']=not report['autoexec_failed'] and report['auto_start_active'] and report['overlays'] and report['selected_outlines'] and all(c['passed'] for c in checks)
        (out/'startup-check.json').write_text(json.dumps(report,indent=2))
        print('STARTUP_CHECK',json.dumps(report),flush=True)
        bpy.ops.wm.quit_blender()
        return None
    area.spaces.active.region_3d.view_rotation=(-Vector(directions[phase])).to_track_quat('-Z','Y')
    phase+=1
    return 2.0

bpy.app.timers.register(tick,first_interval=3.0)
