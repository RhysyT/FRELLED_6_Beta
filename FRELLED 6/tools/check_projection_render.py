"""Rendered equivalence for both sides of each projection and hidden data."""
from pathlib import Path
import sys,json,importlib.util
import bpy,numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/projection-switch'
sys.path.insert(0,str(ROOT)); import viewer
from viewer import geometry,modes
viewer.register(); scene=bpy.context.scene; modes.reopen(scene)
if modes.current(scene)!='3D': modes.request_mode(scene,'3D')
assert modes.ready(scene,'3D')
spec=importlib.util.spec_from_file_location('viewer.switch_baseline',OUT/'baseline/geometry.py')
old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=1; scene.render.film_transparent=True
scene.render.resolution_x=160; scene.render.resolution_y=160; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='OPEN_EXR'; scene.render.image_settings.color_mode='RGBA'; scene.render.image_settings.color_depth='32'
cam=bpy.data.cameras.new('Switch validation'); ob=bpy.data.objects.new('Switch validation',cam); scene.collection.objects.link(ob)
cam.type='ORTHO'; cam.ortho_scale=4.; scene.camera=ob
colls=[c for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']]
report=[]
def render(name):
    scene.render.filepath=str(OUT/(name+'.exr')); bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(scene.render.filepath,check_existing=False); values=np.array(im.pixels[:]); bpy.data.images.remove(im); return values
for axis in geometry.AXES:
    for negative in (False,True):
        direction=Vector((.13,.09,.07)); direction[geometry.AXES[axis]]=-1 if negative else 1
        ob.location=direction.normalized()*10; ob.rotation_euler=(-ob.location).to_track_quat('-Z','Y').to_euler()
        for c in colls:
            for item in c.objects: item.hide_set(False)
        old.apply_projection(scene,axis,negative); before=render('old-'+axis+str(negative))
        geometry.apply_projection(scene,axis,negative); after=render('new-'+axis+str(negative))
        assert np.max(before[3::4])>0
        assert np.array_equal(before,after),(axis,negative,float(np.max(abs(before-after))))
        report.append(dict(projection=axis,negative=negative,pixel_identical=True))
scene.frelled.show_fits=False
hidden=render('hidden'); assert np.max(hidden[3::4])==0
# Independent viewport bases in multiple view layers remain synchronized.
layer=scene.view_layers.new('Additional view layer'); layer.update()
scene.frelled.show_fits=True; geometry.apply_projection(scene,'XZ',True)
for lay in scene.view_layers:
    assert [c['projection'] for c in colls if any(not o.hide_get(view_layer=lay) for o in c.objects)]==['XZ']
(OUT/'render-checks.json').write_text(json.dumps(dict(directions=report,hidden_render=True,multiple_view_layers=True),indent=2))
print('PROJECTION_RENDER_PASSED',flush=True)
