"""Bounded Direct GPU camera/offscreen feasibility check on the retained P55 copy."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import (camera_animation, direct_gpu, figure_capture, figure_export,
                    geometry, gpu_clipping, opaque_gpu, projection_gpu, regions,
                    runtime, work_paths)

OUT = work_paths.directory('offscreen')
checks, measurements = [], []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def prototype(context, cam, source, group):
    """Explicit linear FITS pass after the native offscreen scene draw."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    scene = context.scene
    p = cam.data.frelled_image
    view = cam.matrix_world.normalized().inverted()
    projection = cam.calc_matrix_camera(context.evaluated_depsgraph_get(),
                                        x=p.width, y=p.height, scale_x=1., scale_y=1.)
    matrix = projection @ view
    direction = cam.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    reverse = direction[geometry.AXES[scene['frelled_projection']]] < 0
    target = gpu.types.GPUOffScreen(p.width, p.height, format='RGBA16F')
    hidden = [(ob, ob.hide_get()) for _, ob in direct_gpu.projection_objects(scene)]
    try:
        for ob, _ in hidden:
            ob.hide_set(True)
        context.view_layer.update()
        target.draw_view3d(scene, context.view_layer, context.space_data, context.region,
                           view, projection, do_color_management=False, draw_background=True)
        for ob, value in hidden:
            ob.hide_set(value)
        context.view_layer.update()
        entry = direct_gpu.prepare(context, source, scene['frelled_projection'], group)
        # Reuse the production depth pass, substituting only the camera matrices.
        proxy = SimpleNamespace(view_layer=context.view_layer, window=context.window,
            space_data=context.space_data, evaluated_depsgraph_get=context.evaluated_depsgraph_get,
            region_data=SimpleNamespace(perspective_matrix=matrix, is_perspective=cam.data.type=='PERSP'))
        types = [(ob, ob.display_type) for _, ob in direct_gpu.projection_objects(scene)]
        try:
            for ob, _ in types:
                ob.display_type = 'BOUNDS'
            depth = opaque_gpu.prepare(proxy, legacy=not entry['reduction'])
            planes = gpu_clipping.viewport(context.space_data)
            if p.clip_fits:
                for normal, low, high in figure_capture.box_parameters(cam['frelled_camera_region'], context.evaluated_depsgraph_get()):
                    planes.extend([(*normal, -low), (*(-v for v in normal), high)])
            texture = entry['renderer'].offscreen(p.width, p.height, matrix @ source.matrix_world,
                reverse, depth_pass=depth, clip_planes=planes, world=source.matrix_world,
                **({'mode': scene.frelled.intensity_shading} if entry['reduction'] else {}))
        finally:
            for ob, value in types:
                ob.display_type = value
        shader = gpu.shader.from_builtin('IMAGE')
        quad = batch_for_shader(shader, 'TRI_FAN',
            dict(pos=((-1,-1),(1,-1),(1,1),(-1,1)), texCoord=((0,0),(1,0),(1,1),(0,1))))
        with target.bind():
            gpu.state.viewport_set(0, 0, p.width, p.height)
            gpu.state.scissor_test_set(False)
            gpu.state.depth_test_set('NONE')
            gpu.state.depth_mask_set(False)
            gpu.state.blend_set('ALPHA_PREMULT')
            with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
                gpu.matrix.load_matrix(__import__('mathutils').Matrix.Identity(4))
                gpu.matrix.load_projection_matrix(__import__('mathutils').Matrix.Identity(4))
                shader.bind()
                shader.uniform_sampler('image', texture)
                quad.draw(shader)
            pixels = gpu.state.active_framebuffer_get().read_color(0,0,p.width,p.height,4,0,'FLOAT')
            pixels.dimensions = p.width*p.height*4
            data = np.array(pixels).reshape(p.height,p.width,4)
        return data
    finally:
        for ob, value in hidden:
            ob.hide_set(value)
        target.free()


def run():
    yield 1.
    runtime.setup()
    scene = bpy.context.scene
    area = next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    region = next(r for r in area.regions if r.type=='WINDOW')
    for _ in range(160):
        if direct_gpu.status(scene)=='Direct GPU (limited occlusion)':
            break
        yield .1
    else:
        raise AssertionError(direct_gpu.status(scene))
    with bpy.context.temp_override(area=area, region=region):
        context = bpy.context
        target = regions.create(context, 'Offscreen_001', 'CUBOID', (32,14,32), np.diag((64.,28.,64.)))
        regions.display(target, 'WIRE')
        cam = figure_export.create(context, target)
        cam.data.frelled_image.width, cam.data.frelled_image.height = 640,480
        cam.data.frelled_image.fov = 80
        cam.data.frelled_image.clip_fits = False
        original_method = scene.frelled.intensity_shading
        original_renderer = scene.frelled_encoding.renderer
        for method in ('ACCUMULATION','MAXIMUM','MEAN','SUM','MINIMUM','MEDIAN','VELOCITY'):
            scene.frelled.velocity_ui = method=='VELOCITY'
            if method!='VELOCITY':
                scene.frelled.intensity_shading = method
            camera_animation.prepare_view(scene, cam)
            source, group, reason = direct_gpu.eligible(scene)
            check(method+' source is eligible', not reason)
            before_images = len(bpy.data.images)
            start = time.perf_counter()
            with figure_export.capture_state(context, cam):
                pixels = prototype(context, cam, source, group)
                image = bpy.data.images.new('offscreen feasibility',width=640,height=480,float_buffer=True)
                try:
                    image.pixels.foreach_set(pixels.ravel())
                    scene.render.image_settings.file_format='PNG'
                    scene.render.image_settings.color_mode='RGB'
                    image.save_render(str(OUT/(method+'.png')),scene=scene)
                finally:
                    bpy.data.images.remove(image)
            check(method+' finite nonempty output', np.isfinite(pixels).all() and pixels[:,:,:3].max()>.1)
            check(method+' image cleanup and renderer retained', len(bpy.data.images)==before_images and scene.frelled_encoding.renderer==original_renderer)
            measurements.append(dict(method=method,seconds=time.perf_counter()-start,maximum=float(pixels.max())))
        scene.frelled.velocity_ui = False
        scene.frelled.intensity_shading = original_method
    (OUT/'results.json').write_text(json.dumps(dict(checks=checks,measurements=measurements,blender=bpy.app.version_string),indent=2),encoding='utf-8')
    print('OFFSCREEN_FEASIBILITY_DONE',len(checks),flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(flow)
    except StopIteration:
        return None
    except Exception:
        error = traceback.format_exc()
        print(error,flush=True)
        (OUT/'failure.txt').write_text(error,encoding='utf-8')
        bpy.ops.wm.quit_blender()
        return None


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
flow=run()
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
