"""Eevee lookup counterpart of the isolated VC1 map shader experiment."""
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe_map_shader as p
from probe_map_shader import bpy,gpu,np,Matrix,Vector,Image,REPO,OUT,CACHE,MANIFEST,SETTINGS,NZ,NY,NX
from viewer import geometry,lookup_transfer,transfer,slice_gpu

timings,preparations=[],[]
objects,materials,images,groups=[],[],[],[]
offscreen=None
window=bpy.context.window
area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
space=area.spaces.active
scene=bpy.context.scene


def image_data(name,data,*,packed=False):
    h,w=data.shape[:2]
    image=bpy.data.images.new(name,width=w,height=h,float_buffer=True,alpha=True)
    image.colorspace_settings.name='Non-Color'
    image.alpha_mode='CHANNEL_PACKED' if packed else 'NONE'
    image.use_half_precision=False
    rgba=np.ones((h,w,4),dtype=np.float32)
    if data.ndim==3: rgba[:]=data
    else: rgba[:,:,:3]=data[:,:,None]
    image.pixels.foreach_set(rgba.ravel());image.update()
    images.append(image)
    return image


def correction(group,kind,noise,continuum):
    nodes,links=group.nodes,group.links
    scalar=nodes['Scalar input'].outputs['Scalar']
    index_node=next(link.to_node for link in scalar.links
                    if link.to_node.type=='MATH' and link.to_node.operation=='MULTIPLY'
                    and link.to_node.inputs[1].default_value==65535)
    def op(operation,*values):
        node=nodes.new('ShaderNodeMath');node.operation=operation
        for i,value in enumerate(values):
            if isinstance(value,(int,float)):node.inputs[i].default_value=value
            else:links.new(value,node.inputs[i])
        return node.outputs[0]
    uv=nodes.new('ShaderNodeUVMap');uv.uv_map='MapUV'
    def sample(image):
        node=nodes.new('ShaderNodeTexImage');node.image=image
        node.interpolation='Closest';node.extension='EXTEND'
        links.new(uv.outputs['UV'],node.inputs['Vector'])
        return node.outputs['Color']
    span=transfer.log_span(SETTINGS)
    # Same physical-flux calculation as the explicit GLSL candidate.
    normal=op('DIVIDE',op('MULTIPLY',op('EXPONENT',op('MULTIPLY',op('SUBTRACT',scalar,1.),span)),
                         op('SUBTRACT',1.,op('EXPONENT',op('MULTIPLY',scalar,-span)))), -math.expm1(-span))
    flux=op('ADD',op('MULTIPLY',normal,SETTINGS['high']-SETTINGS['low']),SETTINGS['low'])
    if kind=='affine_math':flux=op('SUBTRACT',flux,sample(continuum))
    flux=op('DIVIDE',flux,sample(noise))
    encoded=op('DIVIDE',op('LOGARITHM',op('MAXIMUM',op('DIVIDE',op('ADD',flux,1e-10),1e-10),1.),math.e),span)
    encoded=op('MULTIPLY',op('MINIMUM',op('MAXIMUM',encoded,0.),1.),op('GREATER_THAN',scalar,0.))
    links.new(encoded,index_node.inputs[0])


def appearance(noise,continuum):
    props=SimpleNamespace(opacity=.08,clip_alpha=0.,contrast=1.,brightness=0.,
        affect_transparency=False,base_colour=(1,1,1),scheme='viridis',velocity_enabled=False,velocity_scheme='Spectral')
    base=geometry.appearance_group('map-shader-probe',props)
    groups.append(base)
    lookup_transfer.build(base)
    config=dict(encoding=SETTINGS,alpha_range=(.001,.015),colour_range=(.001,.015),
        alpha_log=False,colour_log=False,opacity=.08,clip=0.,brightness=0.,contrast=1.,
        affect=False,scheme='viridis',tint=(1,1,1))
    table=image_data('Probe production transfer',lookup_transfer.table(config),packed=True)
    base.nodes['Transfer lookup'].image=table
    lookup_transfer.route(base,True)
    result={'baseline':base}
    for kind in ('divide_math','affine_math'):
        group=base.copy();group.name='Probe '+kind
        groups.append(group)
        correction(group,kind,noise,continuum)
        result[kind]=group
    return result


def fixture(axis,appearances):
    start=time.perf_counter()
    paths=sorted(CACHE.glob(axis+'_*.png'))
    points=[point for i in range(len(paths)) for point in p.vertices(axis,i,MANIFEST['shape'])]
    mesh=bpy.data.meshes.new('Probe '+axis)
    mesh.from_pydata(points,[],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(len(paths))])
    ob=bpy.data.objects.new('Probe '+axis,mesh);scene.collection.objects.link(ob);objects.append(ob)
    uv=mesh.uv_layers.new(name='SliceUV')
    uv.data.foreach_set('uv',np.tile((0,0,1,0,1,1,0,1),len(paths)).astype(np.float32))
    mapuv=mesh.uv_layers.new(name='MapUV')
    mapuv.data.foreach_set('uv',np.asarray([(point[0]/NX,point[1]/NY) for point in points],dtype=np.float32).ravel())
    mesh.uv_layers.active=uv
    digest=hashlib.sha256()
    for i,path in enumerate(paths):
        digest.update(path.read_bytes())
        image=bpy.data.images.load(str(path),check_existing=False)
        image.colorspace_settings.name='Non-Color';image.alpha_mode='NONE';image.use_half_precision=False
        images.append(image)
        material=bpy.data.materials.new('Probe slice');material.use_nodes=True
        material.surface_render_method='BLENDED';material.use_transparency_overlap=True
        material.use_backface_culling=False;material.use_transparent_shadow=False
        nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
        tex=nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest';tex.extension='CLIP'
        texuv=nodes.new('ShaderNodeUVMap');texuv.uv_map='SliceUV';links.new(texuv.outputs['UV'],tex.inputs['Vector'])
        shader=nodes.new('ShaderNodeGroup');shader.node_tree=appearances['baseline']
        output=nodes.new('ShaderNodeOutputMaterial')
        links.new(tex.outputs['Color'],shader.inputs['Scalar']);links.new(shader.outputs['Shader'],output.inputs['Surface'])
        materials.append(material);mesh.materials.append(material);mesh.polygons[i].material_index=i
    preparations.append(dict(axis=axis,slices=len(paths),seconds=time.perf_counter()-start,png_sha256=digest.hexdigest()))
    scene.view_layers[0].update()
    return ob


def select(appearances,kind):
    for material in materials:
        node=next(n for n in material.node_tree.nodes if n.type=='GROUP')
        if node.node_tree!=appearances[kind]:node.node_tree=appearances[kind]
    scene.view_layers[0].update()


def matrix(axis,view):
    # Invertible equivalents of the Direct GPU face matrices (Eevee needs inverses).
    if axis=='XY':face=Matrix(((2/NX,0,0,-1),(0,2/NY,0,-1),(0,0,1.6/NZ,-.8),(0,0,0,1)))
    elif axis=='XZ':face=Matrix(((2/NX,0,0,-1),(0,0,2/NZ,-1),(0,1.6/NY,0,-.8),(0,0,0,1)))
    else:face=Matrix(((0,2/NY,0,-1),(0,0,2/NZ,-1),(1.6/NX,0,0,-.8),(0,0,0,1)))
    if view=='face':return Matrix.Diagonal((.85,.85,1,1)) @ face
    model=Matrix.Diagonal((2/NX,2/NY,2/NZ,1)) @ Matrix.Translation((-NX/2,-NY/2,-NZ/2))
    rotation=Vector({'XY':(.3,-.25,1),'XZ':(.3,1,.25),'ZY':(1,.3,.25)}[axis]).to_track_quat('Z','Y').to_matrix().to_4x4().inverted()
    return Matrix.Diagonal((.6,.6,.4,1)) @ rotation @ model


counter=0
def draw(projection):
    global counter
    counter+=1
    moved=projection.copy();moved[0][3]+=(.0001 if counter%2 else -.0001)
    offscreen.draw_view3d(scene,scene.view_layers[0],space,region,Matrix.Identity(4),moved,do_color_management=False)
    # One pixel waits for the actual Eevee draw. Never used in production.
    with offscreen.bind():gpu.state.active_framebuffer_get().read_color(0,0,1,1,4,0,'FLOAT')


def main():
    global offscreen
    p.check('Isolated configuration directory',Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve())
    bpy.context.preferences.use_preferences_save=False
    for ob in list(scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
    scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    scene.eevee.use_shadows=False
    scene.render.film_transparent=True
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.world.use_nodes=True
    next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(0,0,0,1)
    space.shading.type='MATERIAL';space.shading.use_scene_world=True;space.overlay.show_overlays=False;space.show_gizmo=False
    yy,xx=np.indices((NY,NX),dtype=np.float32)
    neutral=os.environ.get('FRELLED_MAP_PROBE_NEUTRAL')=='1'
    noise=image_data('Probe noise',np.ones((NY,NX),np.float32) if neutral else .7+.6*(.5+.5*np.sin(xx*.037)*np.cos(yy*.061)))
    continuum=image_data('Probe continuum',np.zeros((NY,NX),np.float32) if neutral else .0003*np.sin(xx*.013)*np.cos(yy*.023))
    appearances=appearance(noise,continuum)
    permanent=set(images)
    for axis in os.environ.get('FRELLED_MAP_PROBE_AXES','XY,XZ,ZY').split(','):
        print('PREPARING EEVEE',axis,flush=True)
        ob=fixture(axis,appearances)
        yield .2
        for view in os.environ.get('FRELLED_MAP_PROBE_VIEWS','face,oblique').split(','):
            projection=matrix(axis,view)
            for pixel in map(int,os.environ.get('FRELLED_MAP_PROBE_PIXELS','1,2').split(',')):
                # draw_view3d does not provide the normal pixel-size reduction.
                # Use explicit matched accumulation sizes instead of assuming it does.
                scene.render.preview_pixel_size='1'
                width,height=1200//pixel,800//pixel
                offscreen=gpu.types.GPUOffScreen(width,height,format='RGBA16F')
                print('WARMING EEVEE',axis,view,width,height,flush=True)
                with bpy.context.temp_override(window=window,area=area,region=region):
                    for kind in appearances:
                        select(appearances,kind)
                        for _ in range(12):draw(projection)
                # Allow pending material compilation to finish before collecting timings.
                yield 2.
                samples=[]
                for repeat in range(5):
                    kinds=list(appearances)
                    for kind in (kinds if repeat%2==0 else list(reversed(kinds))):
                        with bpy.context.temp_override(window=window,area=area,region=region):
                            select(appearances,kind)
                            frames=int(os.environ.get('FRELLED_MAP_PROBE_EEVEE_FRAMES','4'))
                            for _ in range(max(3,frames)):draw(projection)
                            started=time.perf_counter()
                            for _ in range(frames):draw(projection)
                            ms=(time.perf_counter()-started)*1000/frames
                            samples.append(dict(repeat=repeat,kind=kind,ms=ms))
                        yield .01
                medians={kind:statistics.median(s['ms'] for s in samples if s['kind']==kind) for kind in appearances}
                result=dict(axis=axis,view=view,pixel_size=pixel,width=width,height=height,neutral=neutral,frames_per_block=frames,medians_ms=medians,
                    extra_percent={kind:100*(ms/medians['baseline']-1) for kind,ms in medians.items()},samples=samples)
                timings.append(result)
                print('TIMING EEVEE',json.dumps({k:v for k,v in result.items() if k!='samples'}),flush=True)
                if view=='face' and pixel==2:
                    captures={}
                    for kind in appearances:
                        with bpy.context.temp_override(window=window,area=area,region=region):
                            select(appearances,kind)
                            for _ in range(4):draw(projection)
                            captures[kind]=slice_gpu.pixels(offscreen.texture_color)
                            p.save('eevee-'+axis+'-'+kind,captures[kind])
                    if neutral:
                        error=max(float(np.max(np.abs(captures['baseline']-captures[k]))) for k in ('divide_math','affine_math'))
                        p.check(axis+' Eevee neutral correction retains composite within 0.001',error<.001)
                    else:
                        p.check(axis+' Eevee division visibly changes composite',float(np.max(np.abs(captures['baseline']-captures['divide_math'])))>.001)
                        p.check(axis+' Eevee subtraction visibly changes composite',float(np.max(np.abs(captures['divide_math']-captures['affine_math'])))>.001)
                offscreen.free();offscreen=None
                (OUT/'partial.json').write_text(json.dumps(dict(timings=timings,preparations=preparations),indent=2)+'\n')
        mesh=ob.data;bpy.data.objects.remove(ob,do_unlink=True);objects.remove(ob);bpy.data.meshes.remove(mesh)
        for material in materials:bpy.data.materials.remove(material)
        materials.clear()
        for image in list(images):
            if image not in permanent:bpy.data.images.remove(image);images.remove(image)
        gc.collect()
        yield .1


sequence=main()
def tick():
    error=None
    try:return next(sequence)
    except StopIteration:pass
    except BaseException:error=traceback.format_exc();traceback.print_exc()
    if offscreen:offscreen.free()
    report=dict(passed=error is None,error=error,checks=p.checks,timings=timings,preparations=preparations,
        shape=MANIFEST['shape'],encoding=SETTINGS,source=str(CACHE),backend=gpu.platform.backend_type_get(),
        device=gpu.platform.renderer_get(),blender=bpy.app.version_string,
        method='Eevee draw_view3d, 1 sample, moving view, 5 alternating blocks of '+os.environ.get('FRELLED_MAP_PROBE_EEVEE_FRAMES','4')+' complete draws; includes native Eevee pipeline, excludes UI/presentation')
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FINISHED',report['passed'],flush=True)
    bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(tick,first_interval=1.)
