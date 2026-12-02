"""Independent solid-box intersections at the production perspective clip range."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Vector, Euler

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import geometry, opaque_gpu, projection_gpu, slice_gpu, work_paths

OUT = work_paths.directory('opaque-perspective')
records = []
WIDTH, HEIGHT = 127, 95
SHAPE = (80, 256, 256)
MODEL = Matrix.Diagonal((1, 3.75, 1, 1))


def reference(matrix, box):
    inverse = np.linalg.inv(np.asarray(matrix, np.float64))
    y, x = np.mgrid[:HEIGHT, :WIDTH]
    ndc = np.stack(((x+.5)/WIDTH*2-1, (y+.5)/HEIGHT*2-1, x*0-1, x*0+1), axis=-1)
    a = ndc@inverse.T
    ndc[..., 2] = 1
    b = ndc@inverse.T
    origin = a[..., :3]/a[..., 3:]
    ray = b[..., :3]/b[..., 3:]-origin
    transform = np.linalg.inv(np.asarray(box.matrix_world, np.float64))@np.asarray(MODEL, np.float64)
    local = origin@transform[:3, :3].T+transform[:3, 3]
    direction = ray@transform[:3, :3].T
    with np.errstate(divide='ignore'):
        lo, hi = (-1-local)/direction, (1-local)/direction
    enter = np.minimum(lo, hi).max(axis=-1)
    leave = np.maximum(lo, hi).min(axis=-1)
    stop = np.where((enter < leave) & (enter >= 0) & (enter < 1), enter, 1.)
    counts = np.zeros((HEIGHT, WIDTH), int)
    stable = np.ones((HEIGHT, WIDTH), bool)
    for i in range(SHAPE[0]):
        t = (i+.5-origin[..., 1])/ray[..., 1]
        p = origin+ray*t[..., None]
        near = (p[...,0]>-.001)&(p[...,0]<SHAPE[2]+.001)&(p[...,2]>-.001)&(p[...,2]<SHAPE[1]+.001)
        edges = np.minimum.reduce([np.abs(p[...,0]),np.abs(p[...,0]-SHAPE[2]),np.abs(p[...,2]),np.abs(p[...,2]-SHAPE[1])])
        stable &= ~(near & ((edges<.001) | ((stop<1)&(np.abs(t-stop)*np.abs(ray[...,1])<.001))))
        counts += (t >= 0) & (t < stop) & (p[..., 0] >= 0) & (p[..., 0] < SHAPE[2]) & (p[..., 2] >= 0) & (p[..., 2] < SHAPE[1])
    return counts, stable


def run():
    yield .5
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    view = area.spaces.active
    view.clip_end = 10000
    view.region_3d.view_location = (128, 150, 128)
    view.region_3d.view_rotation = Vector((.6, -1, .4)).to_track_quat('Z', 'Y')
    bpy.ops.mesh.primitive_cube_add(location=(128, 150, 128))
    box = bpy.context.object
    box.scale = (43, 75, 43)
    mat = bpy.data.materials.new('Opaque box')
    box.data.materials.append(mat)
    samples = [np.ones((256, 256), np.float32) for i in range(80)]
    points = [geometry.vertices('XY', i+.5, SHAPE) for i in range(80)]
    reduction = projection_gpu.Renderer(samples, points, dict(low=0., high=1., log=False))
    standard = slice_gpu.Renderer(samples, points, [geometry.UVS]*len(samples))
    lookup = np.tile(np.array([1., 1., 1., .02], np.float32), (65536, 1))
    standard.transfer(lookup)
    for perspective in ('ORTHO', 'PERSP'):
        view.region_3d.view_perspective = perspective
        for near in (.001, .1):
            view.clip_start = near
            for distance in (600, 1800):
                view.region_3d.view_distance = distance
                for rotated in (False, True):
                    box.rotation_euler = Euler((.19, .23, .13)) if rotated else Euler((0, 0, 0))
                    bpy.context.view_layer.update()
                    area.tag_redraw()
                    yield .1
                    with bpy.context.temp_override(area=area, region=region):
                        matrix = view.region_3d.perspective_matrix@MODEL
                        expected, stable = reference(matrix, box)
                        callback = opaque_gpu.prepare(bpy.context)
                        for mode, renderer in [('STANDARD', standard), ('MAXIMUM', reduction)]:
                            args = dict(mode=mode, diagnostic=1) if mode != 'STANDARD' else {}
                            image = np.array(renderer.offscreen(WIDTH, HEIGHT, matrix, format='RGBA32F',
                                             depth_pass=callback, world=MODEL, **args).read()).reshape(HEIGHT, WIDTH, 4)
                            if mode == 'STANDARD':
                                with np.errstate(divide='ignore'):
                                    actual = np.rint(np.log1p(-image[..., 3])/np.log(.98))
                            else:
                                actual = image[..., 1]
                            record = dict(perspective=perspective, near=near, distance=distance,
                                          rotated=rotated, mode=mode,
                                          mismatches=int(np.count_nonzero(actual != expected)),
                                          boundary_rays=int(np.count_nonzero(~stable)),
                                          stable_mismatches=int(np.count_nonzero(actual[stable] != expected[stable])),
                                          maximum_count_error=float(np.max(np.abs(actual-expected))))
                            records.append(record)
                            print(json.dumps(record), flush=True)
                            if os.environ.get('FRELLED_REQUIRE_DEPTH')=='1':
                                assert record['maximum_count_error']<=1 and record['mismatches']<WIDTH*HEIGHT*.002, record
                        fast = np.array(reduction.offscreen(WIDTH,HEIGHT,matrix,format='RGBA32F',diagnostic=2,
                            depth_pass=callback,world=MODEL).read()).reshape(HEIGHT,WIDTH,4)
                        assert np.count_nonzero((fast[...,3]>0)!=(expected>0))<WIDTH*HEIGHT*.002
                        assert np.all(fast[...,0][fast[...,3]>0]==1)
    reduction.close()
    standard.close()
    (OUT/'results.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print('OPAQUE_PERSPECTIVE_DONE', flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(flow)
    except StopIteration:
        return None
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    flow = run()
    bpy.app.timers.register(tick, first_interval=.5)
