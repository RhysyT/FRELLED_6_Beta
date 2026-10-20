"""GPU checks of compact layout, FITS-only clipping and temporary region isolation."""
import json
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from PIL import Image
from astropy.io import fits
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, figure_export as export, figure_capture, runtime, regions, geometry
OUT = work_paths.directory('Figure refinement checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'),use_scripts=True)
checks=[]
state={'step':0}

def check(label, value):
    assert value,label
    checks.append(label)
    print('PASS: '+label,flush=True)

def select(ob):
    for item in bpy.context.selected_objects:item.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob

def plane(scene,name,cx,cy,cz,rx,rz,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(cx-rx,cy,cz-rz),(cx+rx,cy,cz-rz),(cx+rx,cy,cz+rz),(cx-rx,cy,cz+rz)],[],[(0,1,2,3)])
    uv=mesh.uv_layers.new(name='SliceUV')
    for loop,point in zip(uv.data,[(0,0),(1,0),(1,1),(0,1)]):loop.uv=point
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    mesh.materials.append(mat)
    return ob

def step():
    try:
        scene=bpy.context.scene
        window=bpy.context.window
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        region=next(r for r in area.regions if r.type=='WINDOW')
        space=area.spaces.active
        target=scene.objects['Figure_001']
        cam=export.camera_for(scene,target)
        p=cam.data.frelled_image
        with bpy.context.temp_override(window=window,area=area,region=region):
            i=state['step']
            if i==0:
                runtime.setup()
                space.show_region_toolbar=False
                space.show_region_ui=True
                next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Figures'
                select(target)
                p.format='PNG'
                scene.frelled_image.title_size=1.6
                scene.frelled_image.title_gap=3
                scene.frelled_mapping.axes.label_size=1.25
                bpy.ops.frelled.figure_camera(action='EDIT')
                export.auto(bpy.context,cam)
            elif i==1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'compact-panel.png'))
                export.capture(bpy.context,cam,str(OUT/'larger-labels.png'),'PNG')
                # This small diagnostic slice deliberately has no loader manifest.
                # Suspend the normal loader timer while inspecting its material.
                if bpy.app.timers.is_registered(runtime.tick):bpy.app.timers.unregister(runtime.tick)
                # Real M33 slice through the maintained opaque FITS material path.
                cube=fits.getdata(scene.frelled_analysis.filepath)
                values=np.asarray(cube[cube.shape[0]//2],dtype=np.float32)
                valid=np.isfinite(values)&(np.abs(values)<1e20)
                low,high=np.percentile(values[valid],[1,99])
                values=np.where(valid,np.clip((values-low)/max(float(high-low),1e-12),0,1),0)
                values=.25+.75*values
                h,w=values.shape
                slice_path=OUT/'m33-slice.png'
                Image.fromarray(np.rint(values*255).astype(np.uint8)).save(slice_path)
                scene['frelled_dataset']='capture-gpu-check'
                scene.frelled.base_colour=(1,0,0)
                scene.frelled.scheme='GREY'
                scene.frelled.velocity_enabled=False
                scene.frelled.brightness=0
                scene.frelled.contrast=1
                group=geometry.appearance_group('capture-gpu-check',scene.frelled,opaque=True)
                mat=geometry.material(str(slice_path), 'capture-gpu-check',group,0)
                cx,cy,cz=target.location
                rx,ry,rz=(v/2 for v in target.dimensions)
                fits_ob=plane(scene,'FITS diagnostic slice',cx,cy-ry*.5,cz,rx*2,rz*2,mat)
                fits_ob['frelled_owner']='capture-gpu-check'
                other=regions.create(bpy.context,'Other_001','CUBOID',(cx+rx*1.5,cy,cz),np.diag([1,1,1]))
                yellow=bpy.data.materials.new('Other-region yellow marker');yellow.use_nodes=True
                nodes=yellow.node_tree.nodes;nodes.clear()
                e=nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(1,1,0,1)
                out=nodes.new('ShaderNodeOutputMaterial');yellow.node_tree.links.new(e.outputs[0],out.inputs['Surface'])
                marker=plane(scene,'Other region map',cx+rx*1.5,cy-ry,cz,rx*.12,rz*.15,yellow)
                marker['frelled_mapping_region']=other
                annotation=next(o for o in scene.objects if o.get('frelled_annotation_region')==target and o.type=='FONT')
                annotation.location=(cx-rx*.5,cy-ry,cz+rz*1.35)
                select(target)
                p.fov*=1.8
                export.clipping(cam)
                export.frame_preview(bpy.context,cam)
                state['mat']=mat
            elif i==2:
                mat=state['mat']
                # Camera previews now carry the same live mask as saved images.
                from viewer import figure_preview
                figure_preview.resume(scene)
                old=(len(mat.node_tree.nodes),len(bpy.data.node_groups))
                fits_ob=scene.objects['FITS diagnostic slice']
                fits_ob.hide_set(True)
                p.clip_fits=p.hide_others=False
                export.capture(bpy.context,cam,str(OUT/'without-fits.png'),'PNG')
                baseline=np.asarray(Image.open(OUT/'without-fits.png').convert('RGB'))
                fits_ob.hide_set(False)
                snapshots=[]
                for clip,hide,name in [(False,False,'unrestricted'),(True,False,'clipped'),(True,True,'isolated')]:
                    p.clip_fits,p.hide_others=clip,hide
                    export.capture(bpy.context,cam,str(OUT/(name+'.png')),'PNG')
                    snapshots.append(np.asarray(Image.open(OUT/(name+'.png')).convert('RGB')))
                a,b,c=snapshots
                red=lambda im:(im[:,:,0]>40)&(im[:,:,1]<8)&(im[:,:,2]<8)
                green=lambda im:(im[:,:,1]>100)&(im[:,:,0]<30)&(im[:,:,2]<30)
                yellow=lambda im:(im[:,:,0]>150)&(im[:,:,1]>150)&(im[:,:,2]<20)
                scene.render.resolution_x,scene.render.resolution_y=p.width,p.height
                points=[world_to_camera_view(scene,cam,v) for v in export.corners(target)]
                x0,x1=int(min(v.x for v in points)*p.width),int(max(v.x for v in points)*p.width)+1
                y0,y1=int((1-max(v.y for v in points))*p.height),int((1-min(v.y for v in points))*p.height)+1
                outside=np.ones(a.shape[:2],dtype=bool);outside[y0-2:y1+2,x0-2:x1+2]=False
                # Exclude the retained colour bar's own red pixels.
                outside &= ~red(baseline)
                check('FITS clipping removes pixels outside the region bounding box',np.count_nonzero(red(a)&outside)>1000 and np.count_nonzero(red(b)&outside)==0)
                check('FITS remains visible within the region',np.count_nonzero(red(c)&~outside)>1000)
                check('Target annotation outside the region survives FITS clipping',np.count_nonzero(green(c)&outside)>100)
                marker=scene.objects['Other region map']
                marker_points=[world_to_camera_view(scene,cam,v) for v in export.corners(marker)]
                mx0,mx1=int(min(v.x for v in marker_points)*p.width),int(max(v.x for v in marker_points)*p.width)+1
                my0,my1=int((1-max(v.y for v in marker_points))*p.height),int((1-min(v.y for v in marker_points))*p.height)+1
                marker_area=(slice(my0,my1),slice(mx0,mx1))
                check('Other-region map remains when Hide others is off',np.count_nonzero(yellow(b)[marker_area])>100)
                check('Hide others removes the other-region map',np.count_nonzero(yellow(c)[marker_area])==0)
                check('Every export restores the FITS material graph',old==(len(mat.node_tree.nodes),len(bpy.data.node_groups)))
                check('Other-region map visibility is restored after saving',not marker.hide_get() and not marker.hide_render)
                # Compare the entire unchanged centre, allowing antialiasing at the boundary.
                centre=(slice(y0+5,y1-5),slice(x0+5,x1-5))
                check('Clipping preserves central FITS pixels',np.max(np.abs(a[centre].astype(int)-b[centre].astype(int)))<=2)
                # A second, translucent FITS slice lies inside the projected box
                # but in front of its near depth boundary. It must disappear too.
                scene.frelled.base_colour=(0,0,1)
                scene.frelled.opacity=1
                group=geometry.appearance_group('capture-gpu-check',scene.frelled,opaque=False)
                depth_mat=geometry.material(str(OUT/'m33-slice.png'),'capture-gpu-check',group,1)
                cx,cy,cz=target.location
                rx,ry,rz=(v/2 for v in target.dimensions)
                depth=plane(scene,'Outside-depth FITS slice',cx,cy-ry*1.5,cz,rx*.7,rz*.7,depth_mat)
                depth['frelled_owner']='capture-gpu-check'
                p.clip_fits=False
                export.capture(bpy.context,cam,str(OUT/'depth-unclipped.png'),'PNG')
                p.clip_fits=True
                export.capture(bpy.context,cam,str(OUT/'depth-clipped.png'),'PNG')
                d=np.asarray(Image.open(OUT/'depth-unclipped.png').convert('RGB'))
                e=np.asarray(Image.open(OUT/'depth-clipped.png').convert('RGB'))
                check('A translucent FITS slice beyond the box depth is clipped',np.count_nonzero(d[centre][:,:,2]>c[centre][:,:,2]+10)>1000 and np.max(np.abs(e.astype(int)-c.astype(int)))<=2)
                (OUT/'gui-checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
                bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
                return None
        state['step']+=1
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=4)
