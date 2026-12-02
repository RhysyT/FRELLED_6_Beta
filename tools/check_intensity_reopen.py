"""Fresh-project mask persistence, standard GPU fallback and opaque mesh checks."""
import copy
import json
import os
from pathlib import Path
import sys
import time
import traceback

sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Vector

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import direct_gpu,geometry,modes,volumes,projection_data,auto_data_levels,work_paths,slice_gpu

OUT=work_paths.directory('intensity')
checks=[]


def check(label,result):
    if not result:raise AssertionError(label)
    checks.append(label);print('PASS',label,flush=True)


def settle(scene):
    for _ in range(60):
        area.tag_redraw();yield .1
        if direct_gpu.status(scene).startswith('Direct GPU') and direct_gpu._entries:
            yield .3;return
    raise AssertionError(direct_gpu.status(scene))


def run():
    global area
    scene=bpy.context.scene
    yield 1.
    p=scene.frelled
    area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region=next(r for r in area.regions if r.type=='WINDOW')
    check('Saved production intensity method restored',p.intensity_shading=='MEDIAN')
    check('Saved GPU renderer restored',scene.frelled_encoding.renderer=='GPU')
    yield from settle(scene)
    item=copy.deepcopy(volumes.active(scene));item['manifest']['source']=str(OUT/'offline.fits')
    for projection,ob in direct_gpu.projection_objects(scene):
        samples,points=projection_data.slices(ob,item,projection)
        check(projection+' finite metadata survives saved reopen',len(samples)>0 and all(np.isfinite(s).all() for s in samples))
    p.intensity_shading='ACCUMULATION';yield from settle(scene)
    check('Standard accumulation retains existing slice renderer',all(isinstance(e['renderer'],slice_gpu.Renderer) for e in direct_gpu._entries.values()))
    scene.frelled_encoding.renderer='EEVEE';yield .4
    check('Eevee restores native meshes',all(direct_gpu.MARKER not in ob for ob in scene.objects))
    scene.frelled_encoding.renderer='GPU';p.intensity_shading='MAXIMUM'
    view=area.spaces.active
    view.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    geometry.apply_projection(scene,'XY',False)
    yield from settle(scene)
    with bpy.context.temp_override(area=area,region=region):
        before=auto_data_levels.projected(bpy.context)
    check('Reopened maximum contains finite projected data',len(before)>0)
    nz,ny,nx=modes.manifest(scene)['shape']
    mesh=bpy.data.meshes.new('Unmaterialled opaque check')
    mesh.from_pydata([(-10,-30,-10),(nx+10,-30,-10),(nx+10,-30,ny+10),(-10,-30,ny+10)],[],[(0,1,2,3)])
    plane=bpy.data.objects.new('Unmaterialled opaque check',mesh);scene.collection.objects.link(plane)
    yield .4
    with bpy.context.temp_override(area=area,region=region):
        after=auto_data_levels.projected(bpy.context)
    check('New ordinary mesh without materials occludes projection',len(after)==0)
    old=[p[k] for k in ('live_low','live_high','colour_low','colour_high')]
    with bpy.context.temp_override(area=area,region=region):
        result=bpy.ops.frelled.auto_data_levels()
    check('Empty projected view preserves existing levels',result=={'CANCELLED'} and old==[p[k] for k in ('live_low','live_high','colour_low','colour_high')])
    bpy.data.batch_remove(ids=[plane,mesh]);yield .4
    with bpy.context.temp_override(area=area,region=region):
        check('Auto levels recover after blocker removal',bpy.ops.frelled.auto_data_levels()=={'FINISHED'})
    # Changing a live range updates uniforms without recopying encoded pages.
    original=[entry['renderer'] for entry in direct_gpu._entries.values()]
    p.brightness=.1;p.contrast=1.2;yield .4
    check('Live transfer changes reuse projection pages',all(r in [e['renderer'] for e in direct_gpu._entries.values()] for r in original))
    p.brightness=0.;p.contrast=1.
    p.intensity_shading='MEAN';yield from settle(scene)
    check('Changing reduction method reuses existing image pages',all(r in [e['renderer'] for e in direct_gpu._entries.values()] for r in original))
    # Check the disabled flat-slice fitting case without building a heightfield.
    old_mode=scene.get('frelled_mode','3D');scene['frelled_mode']='2D';p['height_enabled']=True
    with bpy.context.temp_override(area=area,region=region):
        check('Heightfield fitting is disabled before reading image pages',not auto_data_levels.FRELLED_OT_auto_data_levels.poll(bpy.context))
    p['height_enabled']=False;scene['frelled_mode']=old_mode
    viewer.unregister()
    check('Unregister removes GPU resources and native suppression',direct_gpu._handle is None and not direct_gpu._entries and all(direct_gpu.MARKER not in ob for ob in scene.objects))
    viewer.register();yield .5
    check('Re-registration restores intensity property',hasattr(scene.frelled,'intensity_shading'))
    (OUT/'reopen.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2),encoding='utf-8')
    print('INTENSITY_REOPEN_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:return next(flow)
    except StopIteration:return None
    except Exception:
        error=traceback.format_exc();print(error,flush=True)
        (OUT/'reopen-failure.txt').write_text(error,encoding='utf-8')
        bpy.ops.wm.quit_blender();return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    flow=run();bpy.app.timers.register(tick,first_interval=.5)
