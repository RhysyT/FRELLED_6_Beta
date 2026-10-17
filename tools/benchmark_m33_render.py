"""Check six axis directions against CPU compositing; never save the blend."""
import bpy
import json
import time
from pathlib import Path
import numpy as np
from PIL import Image
from mathutils import Vector

dest = Path(bpy.data.filepath).parent
views = dest/'review'
views.mkdir(exist_ok=True)
scene = bpy.context.scene
method = scene['import_method']
assert len(bpy.data.objects) == (650 if method == 'independent' else 3)
assert all(i.packed_file for i in bpy.data.images)
camera_data = bpy.data.cameras.new('Temporary verification camera')
camera = bpy.data.objects.new(camera_data.name,camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.type = 'ORTHO'
scene.eevee.taa_render_samples = 1
scene.render.filter_size = 0.01
results = []
for projection, axis, count, shape in [('XY',2,80,(270,300)),('XZ',1,270,(80,300)),('ZY',0,300,(80,270))]:
    stack = np.stack([np.flipud(np.asarray(Image.open(dest/'textures16'/f'{projection}_{i:03d}.png'))).astype(np.float64)/65535 for i in range(count)])
    for sign in (1,-1):
        for coll in bpy.data.collections:
            if coll.name.startswith('M33_'):
                coll.hide_render = coll.hide_viewport = coll.name != 'M33_'+projection
        direction = Vector((0,0,0))
        direction[axis] = sign*6
        camera.location = direction
        camera.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
        height,width = shape
        camera_data.ortho_scale = width*.01
        scene.render.resolution_x,scene.render.resolution_y = width,height
        filename = views/f'{projection}_{"positive" if sign>0 else "negative"}.png'
        scene.render.filepath = str(filename)
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_seconds = time.perf_counter()-t
        actual = np.asarray(Image.open(filename)).astype(np.float64)[:,:,:3]/255
        expected = np.zeros(shape)
        for s in (stack if sign>0 else stack[::-1]):
            expected = s*s+expected*(1-s)
        right = camera.rotation_euler.to_quaternion() @ Vector((1,0,0))
        up = camera.rotation_euler.to_quaternion() @ Vector((0,1,0))
        u_axis,v_axis = {'XY':(0,1),'XZ':(0,2),'ZY':(1,2)}[projection]
        if right[u_axis]<0:
            expected = np.fliplr(expected)
        if up[v_axis]>0:
            expected = np.flipud(expected)
        expected = np.where(expected<=.0031308,12.92*expected,1.055*np.power(expected,1/2.4)-.055)
        error = np.abs(actual[:,:,0]-expected)
        record = dict(view=filename.name,render_seconds=render_seconds,
                      mean_srgb_error=float(error.mean()),max_srgb_error=float(error.max()),
                      p99_srgb_error=float(np.percentile(error,99)),
                      passes_baseline_tolerance=bool(error.mean()<.002 and error.max()<.01))
        results.append(record)
        print('VIEW_CHECK',json.dumps(record),flush=True)

scene.eevee.taa_render_samples = 64
scene.render.filter_size = 1.5
scene.render.resolution_x = scene.render.resolution_y = 720
camera_data.ortho_scale = 4.2
for coll in bpy.data.collections:
    if coll.name.startswith('M33_'):
        coll.hide_render = coll.hide_viewport = coll.name!='M33_XY'
for sign in (1,-1):
    camera.location = Vector((3.2,-4.5,6))*sign
    camera.rotation_euler = (-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(views/f'oblique_{sign}.png')
    bpy.ops.render.render(write_still=True)
(dest/'render-checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print('RENDER_CHECK_COMPLETE',method,flush=True)
