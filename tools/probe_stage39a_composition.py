"""Small constant-layer native experiment isolating POST_VIEW colour and alpha."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
import bpy
import gpu
import numpy as np
from PIL import Image
from mathutils import Vector
from gpu_extras.batch import batch_for_shader

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'tools'))
sys.path.insert(0,str(REPO/'FRELLED 6/viewer'))
from stage39a_renderer import Renderer
import work_paths

OUT=work_paths.directory('stage39a')
records=[]
checks=[]
mode='eevee'
background=0.
request_sample=False
sample=None
error=None
renderer=None
handles=[]
shaders={}
COLOUR=np.array((.01,.04,.16),dtype=np.float32)
ALPHA=.12
COUNT=8


def srgb(rgb):
    rgb=np.asarray(rgb)
    return np.where(rgb<=.0031308,rgb*12.92,1.055*np.maximum(rgb,0)**(1/2.4)-.055)


def centre(framebuffer):
    viewport=gpu.state.viewport_get()
    return np.asarray(framebuffer.read_color(viewport[0]+viewport[2]//2,
        viewport[1]+viewport[3]//2,1,1,4,0,'FLOAT')).reshape(4).tolist()


def composite(texture):
    if mode not in shaders:
        info=gpu.types.GPUShaderCreateInfo()
        interface=gpu.types.GPUStageInterfaceInfo('s39_composition_uv')
        interface.smooth('VEC2','uv')
        info.vertex_in(0,'VEC2','position');info.vertex_out(interface)
        info.sampler(0,'FLOAT_2D','image')
        info.push_constant('FLOAT','background')
        info.fragment_out(0,'VEC4','fragColor')
        info.vertex_source('void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}')
        source='vec4 c=texture(image,uv);'
        if mode=='float-opaque':
            source+='c=vec4(c.rgb+vec3(background)*(1-c.a),1);'
        elif mode=='float-straight':
            source+='c.rgb=c.a>0?c.rgb/c.a:vec3(0);'
        elif mode=='float-ui':
            source+='c.rgb=pow(mix(c.rgb*12.92,1.055*pow(max(c.rgb,vec3(0)),vec3(1.0/2.4))-.055,greaterThan(c.rgb,vec3(.0031308))),vec3(2.2));'
        elif mode=='pixel-srgb':
            source+='c.rgb=mix(c.rgb*12.92,1.055*pow(max(c.rgb,vec3(0)),vec3(1.0/2.4))-.055,greaterThan(c.rgb,vec3(.0031308)));'
        info.fragment_source('void main(){'+source+'fragColor=c;}')
        shader=gpu.shader.create_from_info(info)
        quad=batch_for_shader(shader,'TRIS',dict(position=((-1,-1),(1,-1),(1,1),(-1,1))),
                              indices=((0,1,2),(0,2,3)))
        shaders[mode]=(shader,quad)
    shader,quad=shaders[mode]
    state=gpu.state.depth_test_get(),gpu.state.depth_mask_get(),gpu.state.blend_get()
    try:
        gpu.state.depth_test_set('NONE');gpu.state.depth_mask_set(False)
        gpu.state.blend_set('NONE' if mode=='float-opaque' else 'ALPHA' if mode=='float-straight' else 'ALPHA_PREMULT')
        shader.bind();shader.uniform_sampler('image',texture)
        if mode=='float-opaque':
            shader.uniform_float('background',background)
        quad.draw(shader)
    finally:
        gpu.state.depth_test_set(state[0]);gpu.state.depth_mask_set(state[1]);gpu.state.blend_set(state[2])


def draw(phase):
    global request_sample,sample,error
    if bpy.context.area!=area or not bpy.context.region_data:
        return
    required='POST_PIXEL' if mode.startswith('pixel-') or mode=='eevee' else 'POST_VIEW'
    if phase!=required:
        return
    try:
        framebuffer=gpu.state.active_framebuffer_get()
        before=centre(framebuffer) if request_sample else None
        accumulated=None
        if mode=='active':
            renderer.draw(bpy.context.region_data.perspective_matrix)
        elif mode!='eevee':
            texture=renderer.offscreen(bpy.context.region.width,bpy.context.region.height,
                                       bpy.context.region_data.perspective_matrix)
            if request_sample:
                with renderer.target[1].bind():
                    accumulated=centre(gpu.state.active_framebuffer_get())
            composite(texture)
        if request_sample:
            sample=dict(before=before,after=centre(framebuffer),accumulated=accumulated)
            request_sample=False
    except BaseException:
        error=traceback.format_exc()


def steps():
    global renderer,mode,background,request_sample,area
    scene=bpy.context.scene
    bpy.data.batch_remove(ids=list(scene.objects))
    area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
    space=area.spaces.active
    space.show_region_ui=space.show_region_toolbar=False
    space.show_gizmo=False;space.overlay.show_overlays=False
    space.region_3d.use_clip_planes=False
    space.shading.type='MATERIAL';space.shading.use_scene_world=True
    space.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
    space.region_3d.view_location=(0,.08,0)
    space.region_3d.view_distance=4
    space.region_3d.view_perspective='ORTHO'
    scene.render.engine='BLENDER_EEVEE'
    scene.render.preview_pixel_size='1'
    scene.eevee.taa_samples=1;scene.eevee.taa_render_samples=1
    scene.eevee.use_shadows=False
    scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.view_settings.look='None'
    scene.view_settings.exposure=0;scene.view_settings.gamma=1
    scene.world=bpy.data.worlds.new('Stage39A composition world');scene.world.use_nodes=True
    world=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
    material=bpy.data.materials.new('Constant layers');material.use_nodes=True
    material.surface_render_method='BLENDED';material.use_transparency_overlap=True
    nodes=material.node_tree.nodes;nodes.clear()
    emission=nodes.new('ShaderNodeEmission');emission.inputs[0].default_value=(*COLOUR,1)
    transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=ALPHA
    output=nodes.new('ShaderNodeOutputMaterial')
    links=material.node_tree.links
    links.new(transparent.outputs[0],mix.inputs[1]);links.new(emission.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],output.inputs[0])
    points=[[(-1,i*.02,-1),(1,i*.02,-1),(1,i*.02,1),(-1,i*.02,1)] for i in range(COUNT)]
    mesh=bpy.data.meshes.new('Constant layers')
    mesh.from_pydata([p for plane in points for p in plane],[],
                     [(4*i,4*i+1,4*i+2,4*i+3) for i in range(COUNT)])
    mesh.materials.append(material)
    ob=bpy.data.objects.new('Constant layers',mesh);scene.collection.objects.link(ob)
    renderer=Renderer([np.ones((2,2),np.float32)]*COUNT,points,[[(0,0),(1,0),(1,1),(0,1)]]*COUNT)
    table=np.empty((256,256,4),np.float32);table[:,:,:3]=COLOUR;table[:,:,3]=ALPHA
    renderer.transfer(table)
    for phase in ('POST_VIEW','POST_PIXEL'):
        handles.append(bpy.types.SpaceView3D.draw_handler_add(draw,(phase,),'WINDOW',phase))
    yield 1.
    for background in (0.,.12):
        world.inputs[0].default_value=(background,)*3+(1.,)
        for mode in ('eevee','active','float','float-ui','float-opaque','pixel-float','pixel-srgb','eevee'):
            ob.display_type='TEXTURED' if mode=='eevee' else 'WIRE'
            bpy.context.view_layer.update()
            request_sample=True;area.tag_redraw();yield .5
            if error:
                raise RuntimeError(error)
            if request_sample:
                raise RuntimeError('Draw callback did not supply the requested sample')
            label=str(len(records))+'-'+str(background)+'-'+mode
            bpy.ops.screen.screenshot(filepath=str(OUT/(label+'.png')))
            region=next(r for r in area.regions if r.type=='WINDOW')
            with Image.open(OUT/(label+'.png')) as image:
                x=region.x+region.width//2;y=image.height-region.y-region.height//2
                displayed=np.asarray(image,dtype=np.float32)[y-2:y+3,x-2:x+3,:3].mean(axis=(0,1))/255
            a=1-(1-ALPHA)**COUNT
            expected=srgb(COLOUR*a+background*(1-a))
            records.append(dict(label=label,mode=mode,background=background,display=displayed.tolist(),
                expected=expected.tolist(),maximum_error=float(np.max(np.abs(displayed-expected))),**sample))
            print(json.dumps(records[-1]),flush=True)
    checks.append('All sixteen native composition samples captured')


def finish(failure=None):
    for handle in handles:
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
    if renderer:
        renderer.close()
    (OUT/'report.json').write_text(json.dumps(dict(passed=failure is None,error=failure,
        checks=checks,samples=records,colour=COLOUR.tolist(),alpha=ALPHA,layers=COUNT),indent=2)+'\n')
    bpy.ops.wm.quit_blender()


assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False
sequence=steps()


def tick():
    try:
        return next(sequence)
    except StopIteration:
        finish();return None
    except BaseException:
        failure=traceback.format_exc();traceback.print_exc();finish(failure);return None


bpy.app.timers.register(tick,first_interval=.5)
