"""Production-sized perspective rays, renderer switching and session navigation."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from viewer import direct_gpu, geometry, modes, opaque_gpu, projection_data, runtime, slice_gpu, work_paths

OUT = work_paths.directory('perspective')
records = []


def reference(renderer, samples, points, matrix, width, height, mode):
    # Double precision inversion is independent of the shader's ray construction.
    inverse = np.linalg.inv(np.asarray(matrix, dtype=np.float64))
    y, x = np.mgrid[:height, :width]
    ndc = np.stack(((x+.5)/width*2-1, (y+.5)/height*2-1, x*0-1, x*0+1), axis=-1)
    a = ndc @ inverse.T
    ndc[..., 2] = 1
    b = ndc @ inverse.T
    origin = a[..., :3]/a[..., 3:]
    ray = b[..., :3]/b[..., 3:]-origin
    values = []
    stable = np.ones((height, width), dtype=bool)
    for sample, quad in zip(samples, points):
        t = (quad[0][renderer.axis]-origin[..., renderer.axis])/ray[..., renderer.axis]
        p = origin+ray*t[..., None]
        u = p @ np.array(renderer.uMap[:3])+renderer.uMap[3]
        v = p @ np.array(renderer.vMap[:3])+renderer.vMap[3]
        good = (t >= 0) & (t < 1) & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        # Nearest-pixel sampling is discontinuous at exact voxel boundaries.
        # Bound the independent comparison away from float32 roundoff there.
        up, vp = u*sample.shape[1], v*sample.shape[0]
        stable &= ~((u > -.001) & (u < 1.001) & (v > -.001) & (v < 1.001) &
                    ((np.abs(up-np.round(up)) < .001) | (np.abs(vp-np.round(vp)) < .001)))
        s = sample[np.clip((v*sample.shape[0]).astype(int), 0, sample.shape[0]-1),
                   np.clip((u*sample.shape[1]).astype(int), 0, sample.shape[1]-1)]
        good &= s >= 0
        from viewer import transfer
        settings = renderer.settings
        decoded = settings['low']+(settings['high']-settings['low'])*transfer.convert(s, settings, False)
        values.append(np.where(good, decoded, np.nan))
    values = np.array(values)
    counts = np.isfinite(values).sum(axis=0)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        reduced = {'MAXIMUM': np.nanmax, 'SUM': np.nansum, 'MEAN': np.nanmean,
                   'MEDIAN': np.nanmedian, 'MINIMUM': np.nanmin}[mode](values, axis=0)
    return np.where(counts, reduced, 0), counts, stable


def check(label, result):
    records.append(dict(case=label, passed=bool(result)))
    if not result:
        raise AssertionError(label)
    print('PASS', label, flush=True)


def settle(scene):
    for _ in range(80):
        area.tag_redraw()
        yield .1
        if direct_gpu.status(scene).startswith('Direct GPU') and direct_gpu._entries:
            yield .3
            return
        if direct_gpu.status(scene).startswith('Eevee:'):
            records.append(dict(case='fallback', status=direct_gpu.status(scene)))
            return
    raise AssertionError(direct_gpu.status(scene))


def run():
    global area
    yield 1.
    scene = bpy.context.scene
    sys.path.insert(0, str(REPO/'tools'))
    import check_intensity_shading as regression
    regression.numerical()
    regression.mask_checks()
    (OUT/'regression.json').write_text(json.dumps(dict(passed=len(regression.checks), values=regression.results), indent=2), encoding='utf-8')
    runtime.setup()
    check('Auto perspective disabled without preference autosaving',
          not bpy.context.preferences.inputs.use_auto_perspective and not bpy.context.preferences.use_preferences_save)
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    view = area.spaces.active
    scene.frelled_encoding.renderer = 'GPU'
    scene.frelled.intensity_shading = 'ACCUMULATION'
    yield from settle(scene)
    records.append(dict(case='standard', status=direct_gpu.status(scene),
                        slice_renderer=bool(direct_gpu._entries) and all(isinstance(e['renderer'], slice_gpu.Renderer) for e in direct_gpu._entries.values())))
    print('STANDARD', records[-1], flush=True)
    check('Standard draws with Direct GPU', records[-1]['slice_renderer'] and records[-1]['status'].startswith('Direct GPU'))
    # Compare f74b59f's material-slot recognition with the new reduction policy.
    with bpy.context.temp_override(area=area, region=region):
        for ob in scene.objects:
            if ob.type == 'MESH' and direct_gpu.MARKER not in ob:
                ob.hide_set(True)
        bpy.ops.mesh.primitive_cube_add()
        blocker = bpy.context.object
        check('Standard skips unmaterialled blockers as f74b59f did', opaque_gpu.prepare(bpy.context, legacy=True) is None)
        check('Reductions recognise unmaterialled blockers', opaque_gpu.prepare(bpy.context) is not None)
        mat = bpy.data.materials.new('Legacy opaque blocker')
        blocker.data.materials.append(mat)
        check('Standard retains materialled opaque blockers', opaque_gpu.prepare(bpy.context, legacy=True) is not None)
        bpy.data.objects.remove(blocker, do_unlink=True)
    for ob in scene.objects:
        if ob.type == 'MESH' and direct_gpu.MARKER not in ob:
            ob.hide_set(False)
    scene.frelled.intensity_shading = 'MAXIMUM'
    runtime.frame_cube(scene, modes.manifest(scene)['shape'])
    distance = view.region_3d.view_distance
    for projection, direction in [('XY', (.35, -1, .27)), ('XZ', (.35, -.27, 1)), ('ZY', (1, -.35, .27))]:
        view.region_3d.view_rotation = Vector(direction).to_track_quat('Z', 'Y')
        view.region_3d.view_perspective = 'PERSP'
        geometry.apply_projection(scene, projection, False)
        for zoom in (.4, 1., 4.):
            view.region_3d.view_distance = distance*zoom
            yield from settle(scene)
            with bpy.context.temp_override(area=area, region=region):
                ob, group, reason = direct_gpu.eligible(scene)
                if reason: raise AssertionError(reason)
                entry = direct_gpu.prepare(bpy.context, ob, projection, group)
                renderer = entry['renderer']
                samples, points = projection_data.slices(ob, direct_gpu.visible_item(scene), projection)
                matrix = view.region_3d.perspective_matrix @ ob.matrix_world
                for mode in ('MAXIMUM', 'SUM', 'MEAN', 'MEDIAN', 'MINIMUM'):
                    expected, counts, stable = reference(renderer, samples, points, matrix, 37, 31, mode)
                    actual = np.array(renderer.offscreen(37, 31, matrix, mode=mode, format='RGBA32F', diagnostic=1).read()).reshape(31, 37, 4)
                    record = dict(case=f'{projection} perspective zoom {zoom} {mode}',
                                  count_mismatches=int(np.count_nonzero(counts != actual[..., 1])),
                                  stable_pixels=int(stable.sum()), boundary_pixels=int((~stable).sum()),
                                  value_error=float(np.max(np.abs(expected-actual[..., 0]))),
                                  stable_value_error=float(np.max(np.abs(expected[stable]-actual[..., 0][stable]))),
                                  values_match=bool(np.allclose(expected[stable], actual[..., 0][stable], atol=1e-4, rtol=3e-5)))
                    records.append(record)
                    print(record, flush=True)
                    assert record['count_mismatches'] == 0 and record['values_match'] and stable.sum() > 500, record
            # A diagnostic render replaces the cached target. Restore live colour.
            area.tag_redraw()
            yield .5
            if projection == 'XY':
                bpy.ops.screen.screenshot(filepath=str(OUT/f'perspective-{zoom}.png'))
    view.region_3d.view_distance = distance
    for mode in ('SUM', 'MEAN', 'MEDIAN', 'MINIMUM', 'ACCUMULATION', 'MAXIMUM', 'ACCUMULATION'):
        scene.frelled.intensity_shading = mode
        yield from settle(scene)
        check(mode+' production mode switch remains on Direct GPU',
              scene.frelled_encoding.renderer == 'GPU' and direct_gpu.status(scene).startswith('Direct GPU'))
    if os.environ.get('FRELLED_REVIEW_BOX')=='1':
        from viewer import regions, spectral
        nz,ny,nx=modes.manifest(scene)['shape']
        with bpy.context.temp_override(area=area,region=region):
            bpy.ops.mesh.primitive_cube_add(location=spectral.centre((nz,ny,nx),scene.frelled.spectral_stretch))
            box=bpy.context.object
            box.scale=(nx*.18,nz*scene.frelled.spectral_stretch*.18,ny*.18)
            regions.set_colour(box,(.5,.5,.5))
        view.region_3d.view_rotation=Vector((.6,-1,.4)).to_track_quat('Z','Y')
        view.region_3d.view_perspective='PERSP'
        runtime.frame_cube(scene,(nz,ny,nx))
        scene.render.preview_pixel_size='1'
        for mode in ('ACCUMULATION','MAXIMUM','MEAN'):
            scene.frelled.intensity_shading=mode
            yield from settle(scene)
            bpy.ops.screen.screenshot(filepath=str(OUT/('opaque-'+mode.lower()+'.png')))
        bpy.data.objects.remove(box,do_unlink=True)
    with bpy.context.temp_override(area=area, region=region):
        for perspective in ('ORTHO', 'PERSP'):
            view.region_3d.view_perspective = perspective
            view.region_3d.view_rotation = Vector((0, -1, 0)).to_track_quat('Z', 'Y')
            bpy.ops.view3d.view_orbit(type='ORBITLEFT')
            check(perspective+' orbit preserves projection mode', view.region_3d.view_perspective == perspective)
            bpy.ops.view3d.view_persportho()
            check(perspective+' explicit projection toggle still works', view.region_3d.view_perspective != perspective)
    import viewer
    original = runtime._auto_perspective_original
    with bpy.context.temp_override(window=bpy.context.window,area=area,region=region):
        viewer.unregister()
    check('Unregister restores original auto perspective', bpy.context.preferences.inputs.use_auto_perspective == original)
    viewer.register()
    runtime.setup()
    check('Re-registration disables auto perspective again', not bpy.context.preferences.inputs.use_auto_perspective)
    (OUT/'results.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print('PERSPECTIVE_DONE', flush=True)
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
