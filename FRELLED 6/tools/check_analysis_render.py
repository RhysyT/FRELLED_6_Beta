"""Refresh and verify six principal axes renders without repeating importer tests."""
from pathlib import Path
import sys,json,time
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/analysis-axes/blender'
import viewer
from viewer import axes,analysis,coordinates
viewer.register();s=bpy.context.scene
analysis.ensure(s)
# The caller opens the previous task-owned axes review, retaining its camera.
assert axes.model(s) and s.camera
p=s.frelled;a=s.frelled_analysis
a.label_size=1;p.spectral_stretch=3.75;a.sky='NATIVE';a.convention='DEFAULT'
assert analysis.redraw(s)
owned=axes.collection(s)
bpy.ops.object.select_all(action='DESELECT')
selected=next(o for o in owned.objects if o.get('axes_part')=='box')
selected.select_set(True);s.view_layers[0].objects.active=selected
assert analysis.redraw(s)
assert s.view_layers[0].objects.active.get('axes_part')=='box'
assert s.view_layers[0].objects.active.select_get()
bpy.ops.object.select_all(action='DESELECT')
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=16
s.render.resolution_x=1200;s.render.resolution_y=1000;s.render.resolution_percentage=100
s.world.use_nodes=True
background=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND')
background.inputs['Color'].default_value=(0,0,0,1)
s.view_settings.view_transform='Standard'
cam=s.camera;camera=cam.data;camera.type='ORTHO';camera.clip_start=.1;camera.clip_end=10000
centre=Vector((150,150,135))
def fit():
    bpy.context.view_layer.update()
    inverse=cam.matrix_world.inverted()
    points=[inverse @ (ob.matrix_world @ Vector(corner)) for ob in axes.collection(s).objects
            if not ob.hide_render for corner in ob.bound_box]
    aspect=s.render.resolution_x/s.render.resolution_y
    # Blender's ortho_scale is the horizontal span for a landscape render.
    camera.ortho_scale=max(max(abs(v.x)*2 for v in points),max(abs(v.y)*2*aspect for v in points))*1.1
report={'selected_axes_preserved_on_redraw':True,'renders':[]}
def verify_box(path):
    picture=bpy.data.images.load(str(path),check_existing=False)
    width,height=picture.size
    pixels=np.empty(width*height*4,dtype=np.float32);picture.pixels.foreach_get(pixels)
    pixels=pixels.reshape(height,width,4)
    fractions=[]
    for start,end in axes.line_segments(axes.model(s),s['frelled_projection'],p.spectral_stretch)['box']:
        hits=[]
        for t in np.linspace(.05,.95,31):
            screen=world_to_camera_view(s,cam,start.lerp(end,float(t)))
            x,y=round(screen.x*width),round(screen.y*height)
            hits.append(pixels[max(y-3,0):y+4,max(x-3,0):x+4,:3].max(initial=0)>.5)
        fractions.append(sum(hits)/len(hits))
    bpy.data.images.remove(picture)
    assert min(fractions)>.9,(path,fractions)
area=next(ar for ar in bpy.context.screen.areas if ar.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
native_views={('XY',-1):'FRONT',('XY',1):'BACK',('XZ',-1):'BOTTOM',('XZ',1):'TOP',('ZY',-1):'LEFT',('ZY',1):'RIGHT'}
for projection,normal in [('XY',(0,1,0)),('XZ',(0,0,1)),('ZY',(1,0,0))]:
    for sign in (-1,1):
        direction=Vector(normal)*sign
        cam.location=centre+direction*1000
        with bpy.context.temp_override(window=bpy.context.window,area=area,region=region):
            bpy.ops.view3d.view_axis(type=native_views[projection,sign])
        cam.rotation_mode='QUATERNION';cam.rotation_quaternion=area.spaces.active.region_3d.view_rotation
        s['frelled_projection']=projection;s['frelled_negative']=sign<0
        axes.update(s,force=True);fit()
        camera_right=cam.matrix_world.to_quaternion() @ Vector((1,0,0))
        camera_up=cam.matrix_world.to_quaternion() @ Vector((0,1,0))
        for ob in axes.collection(s).objects:
            if ob.type=='FONT' and not ob.hide_render and '[' not in ob.data.body:
                # Principal-face numerical labels must read left to right and upright.
                entry=axes.layout(axes.model(s),projection,sign<0)[ob['axes_label']]
                if not entry['title'] and entry['axis']!=axes.NORMAL[projection]:
                    rotation=ob.rotation_quaternion
                    assert (rotation @ Vector((1,0,0))).dot(camera_right)>.999
                    assert (rotation @ Vector((0,1,0))).dot(camera_up)>.999
        name=f'M33-{projection}-{sign}.png'
        s.render.filepath=str(OUT/name);bpy.ops.render.render(write_still=True)
        verify_box(OUT/name)
        report['renders'].append(name)
cam.location=centre+Vector((450,-750,500));cam.rotation_mode='XYZ';cam.rotation_euler=(centre-cam.location).to_track_quat('-Z','Y').to_euler()
s['frelled_projection']='XY';s['frelled_negative']=True;axes.update(s,force=True);fit()
s.render.filepath=str(OUT/'M33-oblique.png');bpy.ops.render.render(write_still=True)
original_read=coordinates.read_header;original_build=coordinates.build_model
def forbidden(*args,**kwargs):raise AssertionError('Science during stretch')
coordinates.read_header=coordinates.build_model=forbidden
times=[];resources=[(o.as_pointer(),o.data.as_pointer()) for o in axes.collection(s).objects]
try:
    for stretch in (0.,.1,1.,3.75,12.5):
        start=time.perf_counter();p.spectral_stretch=stretch;times.append(time.perf_counter()-start)
        assert resources==[(o.as_pointer(),o.data.as_pointer()) for o in axes.collection(s).objects]
finally:coordinates.read_header=original_read;coordinates.build_model=original_build
p.spectral_stretch=3.75
report['m33_stretch_seconds']=times
report['fixed_resources_no_science']=True
report['six_views_upright_numerical_labels']=True
report['six_views_visible_box_raster']=True
# Preview's scientific mapping is XY, but labels must also face the side views.
s['frelled_projection']='XY'
for projection,normal in [('XY',(0,1,0)),('XZ',(0,0,1)),('ZY',(1,0,0))]:
    for sign in (-1,1):
        axes.set_view(s,Vector(normal)*sign)
        assert axes._signatures[s.as_pointer()][1]=='XY'
        assert axes._signatures[s.as_pointer()][7:]==(projection,sign<0)
report['preview_orientation_independent_of_pixel_mapping']=True
axes._views.pop(s.as_pointer(),None);axes.update(s,force=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-axes-review.blend'))
(OUT/'render-checks.json').write_text(json.dumps(report,indent=2))
