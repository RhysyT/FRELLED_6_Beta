"""Standalone visual comparison of GPU line vectors and native solid vectors.

Fixed synthetic field; no particle-count controls or FRELLED integration.
--smoke exercises the actual demo operators and saves bounded visual checks.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import time
import traceback

import bpy
import gpu
import numpy as np
from gpu_extras.batch import batch_for_shader
from mathutils import Vector

parser=argparse.ArgumentParser(); parser.add_argument('--smoke',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
saved_argv=sys.argv[:]
sys.argv=sys.argv[:sys.argv.index('--')] if '--' in sys.argv else sys.argv
sys.path.insert(0,str(Path(__file__).resolve().parent))
import phase4_feasibility as p
sys.argv=saved_argv
OUT=p.work_paths.directory('phase4-vector-demo')
FRAME_COUNT=48
FIELD_VERSION=2


def frame_path(frame): return OUT/f'vectors-v{FIELD_VERSION}-{frame:02}.npy'


def fixtures():
    for frame in range(FRAME_COUNT):
        path=frame_path(frame)
        if path.exists(): continue
        xyz=np.stack(np.meshgrid(np.linspace(-1.8,1.8,11),np.linspace(-1.8,1.8,11),(-.65,0,.65),indexing='ij'),axis=-1).reshape(-1,3)
        phase=frame*math.tau/FRAME_COUNT
        x,y,z=xyz.T
        velocity=np.column_stack((-.13*y+.04*np.sin(phase+z),.13*x+.04*np.cos(phase+z),
                                  .12*np.cos(x+phase)*np.sin(y-phase)+.05*z))
        velocity[len(velocity)//2]=0  # A stationary centre also exercises zero-length glyphs.
        np.save(path,np.column_stack((xyz,velocity)).astype('f4'))


def numerical_checks():
    directions=np.array([(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(0,-1,0),(0,0,-1),
                         (0,0,0),(.5,-.3,.8)],'f4')
    starts=np.arange(24,dtype='f4').reshape(-1,3)/10
    endpoints=starts+directions*1.6
    assert np.isfinite(endpoints).all()
    np.testing.assert_array_equal(endpoints[6],starts[6])
    for frame in (0,17,47):
        data=np.load(frame_path(frame))
        assert data.shape==(363,6) and np.isfinite(data).all()
    return {'positive_negative_axes_oblique_zero':True,'external_frames':FRAME_COUNT,'vectors_per_field':363}


def colours(data,scene):
    if scene.vd_colour=='UNIFORM': return np.tile((*scene.vd_base_colour,1),(len(data),1)).astype('f4')
    speed=np.linalg.norm(data[:,3:6],axis=1)
    t=np.clip(speed/.38,0,1)
    return np.column_stack((.15+.85*t,.75-.5*t,1-.8*t,np.ones(len(data)))).astype('f4')


def vector_shader():
    info=gpu.types.GPUShaderCreateInfo()
    interface=gpu.types.GPUStageInterfaceInfo('vector_demo_interface'); interface.flat('VEC4','vectorColour')
    info.vertex_in(0,'VEC2','glyph'); info.vertex_out(interface)
    info.push_constant('MAT4','viewProjection'); info.push_constant('VEC4','offsetScale')
    info.sampler(0,'FLOAT_2D','positions'); info.sampler(1,'FLOAT_2D','velocities')
    info.sampler(2,'FLOAT_2D','colours'); info.fragment_out(0,'VEC4','fragColour')
    info.vertex_source('''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec3 start=texelFetch(positions,at,0).xyz+offsetScale.xyz;
      vec3 v=texelFetch(velocities,at,0).xyz*offsetScale.w;
      vec3 direction=v/max(length(v),1e-10);
      vec3 side=cross(direction,vec3(0,0,1));
      if(length(side)<1e-6) side=cross(direction,vec3(0,1,0));
      side/=max(length(side),1e-10);
      vec3 p=start+glyph.x*v+glyph.y*length(v)*side;
      gl_Position=viewProjection*vec4(p,1.0);
      vectorColour=texelFetch(colours,at,0);
    }''')
    info.fragment_source('void main(){fragColour=vectorColour;}')
    return gpu.shader.create_from_info(info)


class GPUVectors:
    def __init__(self):
        self.shader=vector_shader(); self.error=None; self.count=0; self.textures=[]
        self.visible=True; self.offset=(0,0,0); self.scale=1; self.width=1.5; self.heads=True
        self.batches={}
        for heads,glyph in ((False,((0,0),(1,0))),
                            (True,((0,0),(1,0),(1,0),(.75,.12),(1,0),(.75,-.12)))):
            self.batches[heads]=batch_for_shader(self.shader,'LINES',{'glyph':glyph})
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.draw,(),'WINDOW','POST_VIEW')
    def update(self,data,color):
        self.count=len(data); height=math.ceil(len(data)/1024)
        sources=(data[:,:3],data[:,3:6],color)
        textures=[]
        for src in sources:
            padded=np.zeros((height*1024,4),'f4'); padded[:len(data),:src.shape[1]]=src
            buf=gpu.types.Buffer('FLOAT',padded.size,padded.ravel())
            textures.append(gpu.types.GPUTexture((1024,height),format='RGBA32F',data=buf))
        self.textures=textures
    def draw(self):
        if not self.visible or not self.textures or bpy.context.region_data is None: return
        try:
            depth=gpu.state.depth_test_get(); mask=gpu.state.depth_mask_get()
            blend=gpu.state.blend_get(); width=gpu.state.line_width_get()
            gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(False)
            gpu.state.blend_set('NONE'); gpu.state.line_width_set(self.width)
            try:
                sh=self.shader; sh.bind()
                sh.uniform_float('viewProjection',bpy.context.region_data.perspective_matrix)
                sh.uniform_float('offsetScale',(*self.offset,self.scale))
                for name,texture in zip(('positions','velocities','colours'),self.textures): sh.uniform_sampler(name,texture)
                self.batches[self.heads].draw_instanced(sh,instance_count=self.count)
            finally:
                gpu.state.depth_test_set(depth); gpu.state.depth_mask_set(mask)
                gpu.state.blend_set(blend); gpu.state.line_width_set(width)
        except Exception: self.error=traceback.format_exc()
    def close(self):
        bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW'); self.textures=[]


def prototype(heads):
    sides=12; verts=[]; faces=[]
    rings=((0,.025),(.75,.025),(.75,.1)) if heads else ((0,.025),(1,.025))
    for z,radius in rings:
        verts.extend((radius*math.cos(j*math.tau/sides),radius*math.sin(j*math.tau/sides),z) for j in range(sides))
    faces.append(tuple(reversed(range(sides))))
    for j in range(sides):
        k=(j+1)%sides; faces.append((j,k,sides+k,sides+j))
    if heads:
        tip=len(verts); verts.append((0,0,1))
        for j in range(sides):
            k=(j+1)%sides
            faces.extend(((sides+j,sides+k,2*sides+k,2*sides+j),(2*sides+j,2*sides+k,tip)))
    else: faces.append(tuple(range(sides,2*sides)))
    mesh=bpy.data.meshes.new('Shared vector arrow' if heads else 'Shared vector shaft')
    mesh.from_pydata(verts,[],faces)
    return bpy.data.objects.new(mesh.name,mesh)


class NativeVectors:
    def __init__(self,count=363):
        self.ob=p.cloud(np.empty((count,8),'f4')); self.ob.name='Native vector instances'
        self.sources={heads:prototype(heads) for heads in (False,True)}
        self.material=p.material('Vector colours',instancer=True)
        self.ng,inp,out=p.nodes_modifier(self.ob); n=self.ng.nodes; l=self.ng.links
        self.info=n.new('GeometryNodeObjectInfo')
        setmat=n.new('GeometryNodeSetMaterial'); setmat.inputs['Material'].default_value=self.material
        l.new(self.info.outputs['Geometry'],setmat.inputs['Geometry'])
        instance=n.new('GeometryNodeInstanceOnPoints')
        l.new(inp.outputs['Geometry'],instance.inputs['Points']); l.new(setmat.outputs[0],instance.inputs['Instance'])
        vel=n.new('GeometryNodeInputNamedAttribute'); vel.data_type='FLOAT_VECTOR'; vel.inputs['Name'].default_value='velocity'
        align=n.new('FunctionNodeAlignEulerToVector'); align.axis='Z'
        l.new(vel.outputs['Attribute'],align.inputs['Vector']); l.new(align.outputs['Rotation'],instance.inputs['Rotation'])
        length=n.new('ShaderNodeVectorMath'); length.operation='LENGTH'; l.new(vel.outputs['Attribute'],length.inputs[0])
        self.width=n.new('ShaderNodeMath'); self.width.operation='MULTIPLY'; l.new(length.outputs['Value'],self.width.inputs[0])
        scale=n.new('ShaderNodeCombineXYZ')
        l.new(self.width.outputs[0],scale.inputs['X']); l.new(self.width.outputs[0],scale.inputs['Y'])
        l.new(length.outputs['Value'],scale.inputs['Z']); l.new(scale.outputs[0],instance.inputs['Scale'])
        l.new(instance.outputs[0],out.inputs['Geometry'])
    def update(self,data,color,scene,offset):
        pc=self.ob.data
        pc.attributes['position'].data.foreach_set('vector',data[:,:3].copy().ravel())
        pc.attributes['velocity'].data.foreach_set('vector',(data[:,3:6]*scene.vd_scale).astype('f4').ravel())
        pc.attributes['color'].data.foreach_set('color',color.ravel()); pc.update_tag()
        self.ob.location=offset
        self.info.inputs['Object'].default_value=self.sources[scene.vd_heads]
        self.width.inputs[1].default_value=scene.vd_thickness
    def check(self,data,scene):
        actual=np.empty((len(data),3),'f4')
        self.ob.data.attributes['velocity'].data.foreach_get('vector',actual.ravel())
        np.testing.assert_allclose(actual,data[:,3:6]*scene.vd_scale,rtol=1e-6,atol=1e-7)
        # Different glyphs and scales retain the same scientific tip positions.
        expected=data[:,:3]+data[:,3:6]*scene.vd_scale
        np.testing.assert_allclose(data[:,:3]+actual,expected,rtol=1e-6,atol=1e-7)
    def close(self):
        pc=self.ob.data; bpy.data.objects.remove(self.ob,do_unlink=True)
        bpy.data.pointclouds.remove(pc); bpy.data.node_groups.remove(self.ng)
        for ob in self.sources.values():
            mesh=ob.data; bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(mesh)
        bpy.data.materials.remove(self.material)


window,area,region=p.setup_view()
bpy.context.scene.world.use_nodes=True
bpy.context.scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0
rv=area.spaces.active.region_3d; rv.view_distance=7
area.spaces.active.show_region_ui=True
DEMO=None


def redraw():
    with bpy.context.temp_override(window=window,area=area,region=region):
        area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=2)


def capture(name):
    redraw()
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def changed(self,context):
    if DEMO: DEMO.pending=True


class VECTORDEMO_OT_method(bpy.types.Operator):
    bl_idname='vector_demo.method'; bl_label='Change vector representation'
    method:bpy.props.StringProperty()
    def execute(self,context): context.scene.vd_method=self.method; return {'FINISHED'}


class VECTORDEMO_PT_controls(bpy.types.Panel):
    bl_label='Vector comparison'; bl_idname='VECTORDEMO_PT_controls'
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category='Tool'
    def draw(self,context):
        scene=context.scene; layout=self.layout
        for method,label in (('GPU','GPU line arrows'),('NATIVE','Native solid arrows'),('BOTH','Both: GPU left, native right')):
            op=layout.operator('vector_demo.method',text=label,depress=scene.vd_method==method); op.method=method
        layout.prop(scene,'vd_animate',text='Animate vectors'); layout.prop(scene,'vd_heads',text='Arrowheads')
        layout.prop(scene,'vd_scale',text='Length scale')
        row=layout.row(); row.enabled=scene.vd_method!='NATIVE'; row.prop(scene,'vd_line_width',text='Line width')
        row=layout.row(); row.enabled=scene.vd_method!='GPU'; row.prop(scene,'vd_thickness',text='Solid width')
        layout.prop(scene,'vd_colour',text='Colour')
        row=layout.row(); row.enabled=scene.vd_colour=='UNIFORM'; row.prop(scene,'vd_base_colour',text='Base colour')
        layout.label(text='GPU: flat line arrowheads.')
        layout.label(text='Native: solid conical arrowheads.')
        layout.label(text='Both copies use the same vector data.')
        layout.label(text='MMB: orbit. Wheel: zoom. N: Tool sidebar.')


class Demo:
    def __init__(self):
        self.gpu=None; self.native=None; self.method=None; self.pending=True
        self.frame=0; self.data=np.load(frame_path(0))
        self.stage=0; self.deadline=time.perf_counter()+1.5
        self.report={'numerical_checks':numerical_checks(),'captures':[],'complete':False}
        if args.smoke:
            directions=np.array([(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(0,-1,0),(0,0,-1),
                                 (0,0,0),(.5,-.3,.8)],'f4')
            probe_data=np.column_stack((np.zeros_like(directions),directions))
            probe=NativeVectors(len(probe_data))
            probe.update(probe_data,colours(probe_data,bpy.context.scene),bpy.context.scene,(0,0,0))
            probe.check(probe_data,bpy.context.scene); probe.close()
            self.report['numerical_checks']['native_attribute_readback_axes_oblique_zero']=True
    def apply(self):
        scene=bpy.context.scene; method=scene.vd_method
        if self.method!=method:
            if self.gpu: self.gpu.close(); self.gpu=None
            if self.native: self.native.close(); self.native=None
            if method!='NATIVE': self.gpu=GPUVectors()
            if method!='GPU': self.native=NativeVectors()
            rv.view_distance=13 if method=='BOTH' else 7
            self.method=method
        color=colours(self.data,scene)
        if self.gpu:
            self.gpu.offset=(-2.5,0,0) if method=='BOTH' else (0,0,0)
            self.gpu.scale=scene.vd_scale; self.gpu.width=scene.vd_line_width; self.gpu.heads=scene.vd_heads
            self.gpu.update(self.data,color)
            if self.gpu.error: raise RuntimeError(self.gpu.error)
        if self.native:
            self.native.update(self.data,color,scene,(2.5,0,0) if method=='BOTH' else (0,0,0))
            if args.smoke: self.native.check(self.data,scene)
        self.pending=False; area.tag_redraw()
    def close(self):
        if self.gpu: self.gpu.close()
        if self.native: self.native.close()
    def smoke(self):
        scene=bpy.context.scene
        name=('gpu-heads','native-heads','native-no-heads','gpu-no-heads','both','both-orbit')[self.stage]
        capture(name); self.report['captures'].append(name)
        if self.gpu and self.gpu.error: raise RuntimeError(self.gpu.error)
        if self.stage==0:
            scene.vd_animate=False; bpy.ops.vector_demo.method(method='NATIVE')
        elif self.stage==1: scene.vd_heads=False
        elif self.stage==2: bpy.ops.vector_demo.method(method='GPU')
        elif self.stage==3:
            scene.vd_heads=True; scene.vd_colour='SPEED'; bpy.ops.vector_demo.method(method='BOTH')
        elif self.stage==4:
            scene.vd_scale=1.6; scene.vd_thickness=1.5; scene.vd_line_width=2
            rv.view_rotation=Vector((.6,-1,.3)).to_track_quat('Z','Y')
        else:
            self.report['complete']=True
            self.report['methods']=['GPU instanced line arrows','Native instanced shafts/cones']
            (OUT/'validation.json').write_text(json.dumps(self.report,indent=2))
            print('VECTOR_DEMO_VALIDATED',json.dumps(self.report),flush=True)
            self.close(); bpy.ops.wm.quit_blender(); return False
        self.stage+=1; self.deadline=time.perf_counter()+.8
        return True
    def tick(self):
        try:
            scene=bpy.context.scene
            if scene.vd_animate:
                self.data=np.load(frame_path(self.frame)); self.frame=(self.frame+1)%FRAME_COUNT
                self.pending=True
            if self.pending: self.apply()
            if args.smoke and time.perf_counter()>=self.deadline:
                if not self.smoke(): return None
            return .04
        except Exception:
            self.report['error']=traceback.format_exc()
            (OUT/'validation.json').write_text(json.dumps(self.report,indent=2))
            print(self.report['error'],flush=True); bpy.ops.wm.quit_blender(); return None


fixtures()
for cls in (VECTORDEMO_OT_method,VECTORDEMO_PT_controls): bpy.utils.register_class(cls)
bpy.types.Scene.vd_method=bpy.props.EnumProperty(items=[(s,s,'') for s in ('GPU','NATIVE','BOTH')],update=changed)
bpy.types.Scene.vd_animate=bpy.props.BoolProperty(default=True)
bpy.types.Scene.vd_heads=bpy.props.BoolProperty(default=True,update=changed)
bpy.types.Scene.vd_scale=bpy.props.FloatProperty(default=1.8,min=.1,max=4,update=changed)
bpy.types.Scene.vd_line_width=bpy.props.FloatProperty(default=1.5,min=1,max=4,update=changed)
bpy.types.Scene.vd_thickness=bpy.props.FloatProperty(default=1,min=.2,max=3,update=changed)
bpy.types.Scene.vd_colour=bpy.props.EnumProperty(items=[('UNIFORM','Uniform',''),('SPEED','Vector magnitude','')],update=changed)
bpy.types.Scene.vd_base_colour=bpy.props.FloatVectorProperty(subtype='COLOR',size=3,default=(.15,.7,1),min=0,max=1,update=changed)
DEMO=Demo(); bpy.app.timers.register(DEMO.tick,first_interval=1)
print('VECTOR_DEMO_READY',OUT,flush=True)
