"""Standalone synthetic particle experiments. Never imports the FRELLED viewer.

Run with Blender --python; -- --prepare creates fixtures/config in FRELLED_WORK_DIR.
Default GUI run benchmarks native geometry and custom GPU drawing, then exits.
--demo MODE COUNT leaves an animated isolated scene open. See the evidence report.
"""
import argparse
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('phase4_work_paths', REPO / 'FRELLED 6/viewer/work_paths.py')
work_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work_paths)
OUT = work_paths.directory('phase4-particles')
parser = argparse.ArgumentParser()
parser.add_argument('--prepare', action='store_true')
parser.add_argument('--demo', nargs=2, metavar=('MODE', 'COUNT'))
parser.add_argument('--only', default='')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
config = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == config
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False


def fixture(n, frame):
    rng = np.random.default_rng(4096)
    a = rng.uniform(0, 2*np.pi, n)
    r = np.sqrt(rng.uniform(0, 1, n))*3.0
    a += 1.2*r + frame*0.035/(0.5+r)
    xyz = np.column_stack((r*np.cos(a), r*np.sin(a), rng.normal(0, 0.12, n)))
    halo = np.arange(n) % 4 == 0
    xyz[halo] = rng.normal(0, 1.1, (halo.sum(), 3))
    xyz[halo, 2] += frame*0.015
    h = rng.uniform(0.025, 0.14, n)
    t = r/3
    color = np.column_stack((0.15+0.8*t, 0.65-0.35*t, 1-0.8*t, np.ones(n)))
    color[halo, :3] = (0.65, 0.2, 0.9)
    return np.column_stack((xyz, h, color)).astype('f4')


def stats(values):
    return {'median': float(np.median(values)), 'p95': float(np.percentile(values, 95)),
            'min': float(np.min(values)), 'max': float(np.max(values))}


def emit(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2), encoding='utf8')


def prepare():
    results = {'blender': bpy.app.version_string, 'build': bpy.app.build_hash.decode(), 'io': []}
    for n in (10_000, 100_000, 1_000_000):
        for frame in range(8):
            np.save(OUT / f'frame-{n}-{frame}.npy', fixture(n, frame))
        elapsed = []
        for frame in range(24):
            start = time.perf_counter()
            data = np.load(OUT / f'frame-{n}-{frame%8}.npy')
            elapsed.append(1000*(time.perf_counter()-start))
        results['io'].append({'count': n, 'bytes_per_frame': data.nbytes,
                              'warm_read_ms': stats(elapsed[8:])})
    pc = bpy.data.pointclouds.new('API checks')
    pc.resize(5)
    pc.attributes.new('radius', 'FLOAT', 'POINT')
    pc.attributes.new('color', 'FLOAT_COLOR', 'POINT')
    data = fixture(5, 0)
    pc.attributes['position'].data.foreach_set('vector', data[:, :3].copy().ravel())
    pc.attributes['radius'].data.foreach_set('value', data[:, 3].copy())
    pc.attributes['color'].data.foreach_set('color', data[:, 4:8].copy().ravel())
    actual = np.empty(15, 'f4')
    pc.attributes['position'].data.foreach_get('vector', actual)
    assert np.array_equal(actual.reshape(-1, 3), data[:, :3])
    for size in (2, 0, 8):
        pc.resize(size)
        assert len(pc.points) == size
        assert len(pc.attributes['color'].data) == size
    results['pointcloud_resize_and_bulk_attributes'] = True
    results['legacy_particle_api_present'] = hasattr(bpy.types, 'ParticleSettings')
    results['pointcloud_resize_doc'] = pc.resize.__doc__
    results['protocol'] = '8 files per size, uncompressed float32 pos/h/RGBA, repeated reads after writes (OS cache), no cold-disk claim.'
    emit('prepare.json', results)
    # Only this explicit isolated config receives saved preferences.
    bpy.context.preferences.view.show_splash = False
    bpy.ops.wm.save_userpref()
    print('PHASE4_PREPARED', OUT, flush=True)


def material(name='Particle colour', soft=False, instancer=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    emission = nodes.new('ShaderNodeEmission')
    attr = nodes.new('ShaderNodeAttribute')
    attr.attribute_name = 'color'
    attr.attribute_type = 'INSTANCER' if instancer else 'GEOMETRY'
    links.new(attr.outputs['Color'], emission.inputs['Color'])
    if soft:
        # Additive, unlit visual kernel. Transparent + emission is order independent.
        uv = nodes.new('ShaderNodeTexCoord')
        dist = nodes.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
        links.new(uv.outputs['UV'], dist.inputs[0]); dist.inputs[1].default_value = (0.5, 0.5, 0)
        ramp = nodes.new('ShaderNodeMapRange')
        ramp.interpolation_type = 'SMOOTHERSTEP'
        ramp.inputs['From Min'].default_value = 0
        ramp.inputs['From Max'].default_value = 0.5
        ramp.inputs['To Min'].default_value = 0.004
        ramp.inputs['To Max'].default_value = 0
        links.new(dist.outputs['Value'], ramp.inputs['Value'])
        links.new(ramp.outputs['Result'], emission.inputs['Strength'])
        add = nodes.new('ShaderNodeAddShader')
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        links.new(transparent.outputs[0], add.inputs[0])
        links.new(emission.outputs[0], add.inputs[1])
        links.new(add.outputs[0], output.inputs['Surface'])
        m.surface_render_method = 'BLENDED'
        m.use_transparency_overlap = True
    else:
        links.new(emission.outputs[0], output.inputs['Surface'])
    return m


def cloud(data):
    pc = bpy.data.pointclouds.new('External frame buffer')
    pc.resize(len(data))
    pc.attributes.new('radius', 'FLOAT', 'POINT')
    pc.attributes.new('color', 'FLOAT_COLOR', 'POINT')
    pc.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT')
    ob = bpy.data.objects.new('Particles', pc)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def nodes_modifier(ob):
    ng = bpy.data.node_groups.new('Isolated display', 'GeometryNodeTree')
    ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    mod = ob.modifiers.new('Display', 'NODES'); mod.node_group = ng
    inp = ng.nodes.new('NodeGroupInput'); out = ng.nodes.new('NodeGroupOutput')
    return ng, inp, out


def native_build(mode, data):
    ob = cloud(data)
    if mode == 'native_points':
        ob.data.materials.append(material())
        return ob, None
    ng, inp, out = nodes_modifier(ob)
    nodes, links = ng.nodes, ng.links
    if mode.startswith('volume'):
        vol = nodes.new('GeometryNodePointsToVolume')
        links.new(inp.outputs['Geometry'], vol.inputs['Points'])
        rad = nodes.new('GeometryNodeInputRadius')
        links.new(rad.outputs[0], vol.inputs['Radius'])
        vol.inputs['Voxel Amount'].default_value = int(mode.split('_')[1])
        vol.inputs['Density'].default_value = 0.2
        m = bpy.data.materials.new('Fog preview'); m.use_nodes = True
        sn = m.node_tree.nodes; sn.clear()
        output = sn.new('ShaderNodeOutputMaterial'); pv = sn.new('ShaderNodeVolumePrincipled')
        density = sn.new('ShaderNodeAttribute'); density.attribute_name = 'density'
        m.node_tree.links.new(density.outputs['Fac'], pv.inputs['Density'])
        pv.inputs['Color'].default_value = (0.25, 0.55, 1, 1)
        m.node_tree.links.new(density.outputs['Fac'], pv.inputs['Emission Strength'])
        m.node_tree.links.new(pv.outputs[0], output.inputs['Volume'])
        geo = vol.outputs[0]
    else:
        instance = nodes.new('GeometryNodeInstanceOnPoints')
        links.new(inp.outputs['Geometry'], instance.inputs['Points'])
        m = material(soft=mode=='native_halos', instancer=True)
        if mode == 'native_spheres':
            shape = nodes.new('GeometryNodeMeshIcoSphere'); shape.inputs['Subdivisions'].default_value = 1
            shape.inputs['Radius'].default_value = 1
            rad = nodes.new('GeometryNodeInputRadius')
            links.new(rad.outputs[0], instance.inputs['Scale'])
            geo = shape.outputs['Mesh']
        elif mode == 'native_halos':
            # One shared quad, individual radius, one common view rotation.
            mesh = bpy.data.meshes.new('Billboard')
            mesh.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)], [], [(0,1,2,3)])
            uv = mesh.uv_layers.new()
            uv.data.foreach_set('uv', (0,0,1,0,1,1,0,1))
            source = bpy.data.objects.new('Shared quad', mesh)
            # Unlinked prototype is supplied via Object Info.
            info = nodes.new('GeometryNodeObjectInfo'); info.inputs['Object'].default_value = source
            geo = info.outputs['Geometry']
            rad = nodes.new('GeometryNodeInputRadius'); links.new(rad.outputs[0], instance.inputs['Scale'])
        elif mode == 'native_vectors':
            # One mesh arrow along +Z, shared by all points; never Realize Instances.
            verts=[]; faces=[]
            for z, r in ((0, .025), (.75, .025), (.75, .08)):
                verts += [(r*math.cos(j*math.tau/6),r*math.sin(j*math.tau/6),z) for j in range(6)]
            verts.append((0,0,1))
            for j in range(6):
                k=(j+1)%6
                faces.extend([(j,k,6+k,6+j),(12+j,12+k,18)])
            mesh=bpy.data.meshes.new('Shared arrow'); mesh.from_pydata(verts,[],faces)
            source=bpy.data.objects.new('Shared arrow',mesh)
            info=nodes.new('GeometryNodeObjectInfo'); info.inputs['Object'].default_value=source
            geo=info.outputs['Geometry']
            vel=nodes.new('GeometryNodeInputNamedAttribute'); vel.data_type='FLOAT_VECTOR'; vel.inputs['Name'].default_value='velocity'
            align=nodes.new('FunctionNodeAlignEulerToVector'); align.axis='Z'
            links.new(vel.outputs['Attribute'],align.inputs['Vector']); links.new(align.outputs['Rotation'],instance.inputs['Rotation'])
            length=nodes.new('ShaderNodeVectorMath'); length.operation='LENGTH'; links.new(vel.outputs['Attribute'],length.inputs[0])
            links.new(length.outputs['Value'],instance.inputs['Scale'])
        setmat=nodes.new('GeometryNodeSetMaterial'); setmat.inputs['Material'].default_value=m
        links.new(geo,setmat.inputs['Geometry']); links.new(setmat.outputs[0],instance.inputs['Instance'])
        links.new(instance.outputs[0],out.inputs['Geometry'])
        return ob, instance if mode=='native_halos' else None
    setmat=nodes.new('GeometryNodeSetMaterial'); setmat.inputs['Material'].default_value=m
    links.new(geo,setmat.inputs['Geometry']); links.new(setmat.outputs[0],out.inputs['Geometry'])
    return ob, None


def velocity(data):
    xyz=data[:,:3]
    return np.column_stack((-xyz[:,1]*.12,xyz[:,0]*.12,np.full(len(data),.05))).astype('f4')


def native_update(ob, mode, data):
    pc=ob.data
    if len(pc.points)!=len(data): pc.resize(len(data))
    pc.attributes['position'].data.foreach_set('vector',data[:,:3].copy().ravel())
    radius=data[:,3].copy() if 'halos' in mode or mode.startswith('volume') else np.full(len(data),.012,'f4')
    pc.attributes['radius'].data.foreach_set('value',radius)
    pc.attributes['color'].data.foreach_set('color',data[:,4:8].copy().ravel())
    if mode=='native_vectors': pc.attributes['velocity'].data.foreach_set('vector',velocity(data).ravel())
    pc.update_tag()


def gpu_shader(soft):
    import gpu
    interface=gpu.types.GPUStageInterfaceInfo('particle_interface')
    interface.smooth('VEC4','particleColor')
    info=gpu.types.GPUShaderCreateInfo()
    info.push_constant('MAT4','viewProjection')
    info.push_constant('FLOAT','pixelsPerUnit')
    info.push_constant('FLOAT','soft')
    info.push_constant('FLOAT','gain')
    info.vertex_in(0,'VEC3','pos'); info.vertex_in(1,'FLOAT','radius'); info.vertex_in(2,'VEC4','color')
    info.vertex_out(interface); info.fragment_out(0,'VEC4','fragColor')
    info.vertex_source('''
    void main() {
      gl_Position = viewProjection * vec4(pos,1.0);
      gl_PointSize = soft > 0.5 ? max(1.0,2.0*radius*pixelsPerUnit/gl_Position.w) : 3.0;
      particleColor = color;
    }''')
    info.fragment_source('''
    void main() {
      float r = length(gl_PointCoord*2.0-1.0);
      if(r>1.0) discard;
      float a = soft>0.5 ? gain*(1.0-smoothstep(0.0,1.0,r)) : 1.0;
      fragColor=vec4(particleColor.rgb*a,a);
    }''')
    return gpu.shader.create_from_info(info)


def vector_lines(data, heads=True):
    start=data[:,:3]; vec=velocity(data); end=start+vec
    if not heads: return np.stack((start,end),axis=1).reshape(-1,3).astype('f4')
    norm=np.linalg.norm(vec,axis=1,keepdims=True)
    direction=vec/np.maximum(norm,1e-10)
    side=np.cross(direction,np.tile((0,0,1),(len(data),1)))
    bad=np.linalg.norm(side,axis=1)<1e-6
    side[bad]=np.cross(direction[bad],(0,1,0))
    side/=np.maximum(np.linalg.norm(side,axis=1,keepdims=True),1e-10)
    back=end-.25*vec
    left=back+.12*norm*side; right=back-.12*norm*side
    return np.stack((start,end,end,left,end,right),axis=1).reshape(-1,3).astype('f4')


def splat_shader(arrows=False):
    import gpu
    info=gpu.types.GPUShaderCreateInfo()
    interface=gpu.types.GPUStageInterfaceInfo('splat_interface')
    interface.smooth('VEC2','uv'); interface.flat('VEC4','particleColor')
    info.vertex_in(0,'VEC2','corner'); info.vertex_out(interface)
    info.push_constant('MAT4','viewProjection')
    if not arrows:
        info.push_constant('VEC3','viewRight'); info.push_constant('VEC3','viewUp')
        info.push_constant('FLOAT','gain')
    info.sampler(0,'FLOAT_2D','positionRadius'); info.sampler(1,'FLOAT_2D','colors')
    if arrows: info.sampler(2,'FLOAT_2D','velocities')
    info.fragment_out(0,'VEC4','fragColor')
    info.vertex_source('''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec4 pr=texelFetch(positionRadius,at,0);
      particleColor=texelFetch(colors,at,0);
      vec3 offset=(viewRight*corner.x+viewUp*corner.y)*pr.w;
      gl_Position=viewProjection*vec4(pr.xyz+offset,1.0);
      uv=corner;
    }''' if not arrows else '''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec4 pr=texelFetch(positionRadius,at,0);
      vec3 v=texelFetch(velocities,at,0).xyz;
      vec3 direction=v/max(length(v),1e-10);
      vec3 side=cross(direction,vec3(0,0,1));
      if(length(side)<1e-6) side=cross(direction,vec3(0,1,0));
      side/=max(length(side),1e-10);
      vec3 p=pr.xyz+corner.x*v+corner.y*length(v)*side;
      gl_Position=viewProjection*vec4(p,1.0);
      particleColor=texelFetch(colors,at,0); uv=vec2(0);
    }''')
    info.fragment_source('''
    void main() {
      float r=length(uv); if(r>1.0) discard;
      float a=gain*(1.0-smoothstep(0.0,1.0,r));
      fragColor=vec4(particleColor.rgb*a,a);
    }''' if not arrows else 'void main(){fragColor=particleColor;}')
    return gpu.shader.create_from_info(info)


class GPUDraw:
    def __init__(self,mode,data):
        import gpu
        self.mode=mode
        self.gain=0.004
        self.shader=(splat_shader(mode=='gpu_arrows') if mode in ('gpu_splats','gpu_arrows') else
                     gpu.shader.from_builtin('SMOOTH_COLOR') if 'vectors' in mode else gpu_shader('halos' in mode))
        self.update(data)
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.draw,(),'WINDOW','POST_VIEW')
        self.draw_calls=0
        self.error=None
        self.capture=None
        self.draw_times=[]
    def update(self,data):
        from gpu_extras.batch import batch_for_shader
        if self.mode in ('gpu_splats','gpu_arrows'):
            import gpu
            self.count=len(data)
            height=math.ceil(len(data)/1024)
            padded=np.zeros((height*1024,8),'f4'); padded[:len(data)]=data
            self.textures=[]
            for cols in (slice(0,4),slice(4,8)):
                buffer=gpu.types.Buffer('FLOAT',height*1024*4,padded[:,cols].copy().ravel())
                self.textures.append(gpu.types.GPUTexture((1024,height),format='RGBA32F',data=buffer))
            if self.mode=='gpu_arrows':
                v=np.zeros((height*1024,4),'f4'); v[:len(data),:3]=velocity(data)
                self.textures.append(gpu.types.GPUTexture((1024,height),format='RGBA32F',data=gpu.types.Buffer('FLOAT',height*1024*4,v.ravel())))
                self.batch=batch_for_shader(self.shader,'LINES',{'corner':((0,0),(1,0),(1,0),(.75,.12),(1,0),(.75,-.12))})
            else:
                self.batch=batch_for_shader(self.shader,'TRIS',{'corner':((-1,-1),(1,-1),(1,1),(-1,1))},indices=((0,1,2),(0,2,3)))
        elif 'vectors' in self.mode:
            pos=vector_lines(data, self.mode!='gpu_vectors_noheads')
            mult=len(pos)//len(data)
            self.batch=batch_for_shader(self.shader,'LINES',{'pos':pos,'color':np.repeat(data[:,4:8],mult,axis=0)})
        else:
            self.batch=batch_for_shader(self.shader,'POINTS',{'pos':data[:,:3].copy(),'radius':data[:,3].copy(),'color':data[:,4:8].copy()})
    def draw(self):
        import gpu
        try:
            region=bpy.context.region; rv=bpy.context.region_data
            if rv is None: return
            depth=gpu.state.depth_test_get(); mask=gpu.state.depth_mask_get(); blend=gpu.state.blend_get()
            gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(False)
            gpu.state.blend_set('ADDITIVE_PREMULT' if 'halos' in self.mode or self.mode=='gpu_splats' else 'NONE')
            try:
                self.shader.bind()
                if self.mode in ('gpu_splats','gpu_arrows'):
                    self.shader.uniform_float('viewProjection',rv.perspective_matrix)
                    if self.mode=='gpu_splats':
                        inverse=rv.view_matrix.inverted()
                        self.shader.uniform_float('viewRight',inverse.col[0].to_3d())
                        self.shader.uniform_float('viewUp',inverse.col[1].to_3d())
                        self.shader.uniform_float('gain',self.gain)
                    self.shader.uniform_sampler('positionRadius',self.textures[0])
                    self.shader.uniform_sampler('colors',self.textures[1])
                    if self.mode=='gpu_arrows': self.shader.uniform_sampler('velocities',self.textures[2])
                    self.batch.draw_instanced(self.shader,instance_count=self.count)
                elif 'vectors' not in self.mode:
                    gpu.state.program_point_size_set(True)
                    self.shader.uniform_float('viewProjection',rv.perspective_matrix)
                    self.shader.uniform_float('pixelsPerUnit',region.height*rv.window_matrix[1][1]/2)
                    self.shader.uniform_float('soft',1.0 if 'halos' in self.mode else 0.0)
                    self.shader.uniform_float('gain',self.gain)
                if self.mode not in ('gpu_splats','gpu_arrows'): self.batch.draw(self.shader)
                self.draw_calls+=1
                self.draw_times.append(time.perf_counter())
                if self.capture:
                    # Read actual viewport framebuffer, including POST_VIEW handlers.
                    x,y,w,h=gpu.state.viewport_get()
                    pixels=gpu.state.active_framebuffer_get().read_color(x,y,w,h,4,0,'FLOAT')
                    im=bpy.data.images.new('GPU viewport capture',w,h,alpha=True,float_buffer=True)
                    pixels.dimensions=w*h*4
                    im.pixels.foreach_set(pixels)
                    im.filepath_raw=str(self.capture); im.file_format='PNG'; im.save()
                    bpy.data.images.remove(im); self.capture=None
            finally:
                gpu.state.program_point_size_set(False)
                gpu.state.depth_test_set(depth); gpu.state.depth_mask_set(mask); gpu.state.blend_set(blend)
        except Exception:
            self.error=traceback.format_exc()
    def close(self):
        bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW')


def setup_view():
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.render.resolution_x=1100; scene.render.resolution_y=760; scene.render.resolution_percentage=100
    scene.world.color=(0,0,0)
    scene.view_settings.view_transform='Standard'
    scene.eevee.taa_samples=16
    scene.eevee.taa_render_samples=16
    window=bpy.context.window_manager.windows[0]
    area=max((a for a in window.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
    space=area.spaces.active
    space.shading.type='RENDERED'; space.shading.use_scene_world_render=True
    space.overlay.show_overlays=True
    space.overlay.show_floor=False; space.overlay.show_axis_x=False; space.overlay.show_axis_y=False
    space.overlay.show_cursor=False; space.overlay.show_extras=False
    space.overlay.show_outline_selected=True
    rv=space.region_3d; rv.view_distance=9; rv.view_location=(0,0,0)
    rv.view_rotation=Vector((0,-1,.65)).to_track_quat('Z','Y'); rv.view_perspective='ORTHO'
    region=next(r for r in area.regions if r.type=='WINDOW')
    return window,area,region


def run_gui():
    import gpu
    window,area,region=setup_view()
    report={'version':bpy.app.version_string,'build':bpy.app.build_hash.decode(),
            'gpu':gpu.platform.renderer_get(),'vendor':gpu.platform.vendor_get(),
            'backend':gpu.platform.backend_type_get(),'driver':gpu.platform.version_get(),
            'viewport':[region.width,region.height], 'samples':16,
            'protocol':'8 warm-up updates, then 16 measured external-file read + attribute/batch update + DRAW_WIN_SWAP. This is forced single-redraw latency, not sustained playback FPS. Warm OS file cache. Native and custom GPU paths use the same rendered viewport. No interpolation or prefetch.',
            'cases':[]}
    modes=['native_points','native_spheres','native_halos','gpu_points','gpu_halos','gpu_splats','gpu_arrows','gpu_vectors_noheads','gpu_vectors','native_vectors','volume_96']
    cases=[(mode,n) for mode in modes for n in ((10_000,100_000) if mode in ('native_spheres','native_vectors','native_halos','volume_96') else (100_000,1_000_000))]
    if args.only: cases=[c for c in cases if c[0] in args.only.split(',')]
    if args.demo: cases=[(args.demo[0],int(args.demo[1]))]
    state={'case':-1,'step':0,'ob':None,'draw':None,'billboard':None}

    def clean():
        if state['draw']: state['draw'].close(); state['draw']=None
        for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
        for groups in (bpy.data.pointclouds,bpy.data.meshes,bpy.data.materials,bpy.data.node_groups):
            for block in list(groups):
                if block.users==0: groups.remove(block)
    def tick():
        try:
            if state['case']<0 or (state['step']>=24 and not args.demo):
                if state['case']>=0:
                    result=state['result']
                    for key in ('read_ms','update_ms','draw_ms','total_ms'): result[key]=stats(result.pop(key+'_raw'))
                    if state['draw']:
                        result['draw_calls']=state['draw'].draw_calls
                        if state['draw'].error: raise RuntimeError(state['draw'].error)
                    report['cases'].append(result)
                    emit('viewport'+('-'+args.only.replace(',','-') if args.only else '')+'.json',report)
                    print('PHASE4_CASE',result['mode'],result['count'],result['total_ms'],flush=True)
                    # Capture a modest count for readable views; outside timed path.
                    if result['count']==100_000:
                        with bpy.context.temp_override(window=window,area=area,region=region):
                            if state['draw']:
                                state['draw'].capture=OUT/(result['mode']+'.png')
                                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
                            else:
                                bpy.context.scene.render.filepath=str(OUT/(result['mode']+'.png'))
                                bpy.ops.render.opengl(write_still=True,view_context=True)
                    clean()
                state['case']+=1
                if state['case']>=len(cases):
                    report['complete']=True
                    emit('viewport'+('-'+args.only.replace(',','-') if args.only else '')+'.json',report)
                    bpy.ops.wm.quit_blender(); return None
                mode,n=cases[state['case']]
                data=np.load(OUT/f'frame-{n}-0.npy')
                start=time.perf_counter()
                if mode.startswith('gpu'): state['draw']=GPUDraw(mode,data)
                else:
                    state['ob'],state['billboard']=native_build(mode,data)
                    native_update(state['ob'],mode,data)
                state['step']=0
                state['result']={'mode':mode,'count':n,'setup_ms':1000*(time.perf_counter()-start),
                                 **{k+'_raw':[] for k in ('read_ms','update_ms','draw_ms','total_ms')}}
                return 1.5
            mode,n=cases[state['case']]; step=state['step']
            start=time.perf_counter()
            data=np.load(OUT/f'frame-{n}-{step%8}.npy')
            read=time.perf_counter()
            if state['draw']: state['draw'].update(data)
            else:
                native_update(state['ob'],mode,data)
                if state['billboard']: state['billboard'].inputs['Rotation'].default_value=area.spaces.active.region_3d.view_rotation.to_euler()
            update=time.perf_counter()
            with bpy.context.temp_override(window=window,area=area,region=region):
                area.tag_redraw()
                bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
            end=time.perf_counter()
            if step>=8 and not args.demo:
                for key,value in zip(('read_ms','update_ms','draw_ms','total_ms'),(read-start,update-read,end-update,end-start)):
                    state['result'][key+'_raw'].append(value*1000)
            state['step']+=1
            return 0.02 if args.demo else 0.04
        except Exception:
            report['error']=traceback.format_exc(); emit('error.json',report)
            print(report['error'],flush=True)
            bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick,first_interval=2)


if __name__ == '__main__':
    if args.prepare: prepare()
    else: run_gui()
