"""Isolated sharp-disc, renderer-switching and mixed-display experiments.

Uses the first study's external synthetic snapshots. No FRELLED viewer import.
--benchmark runs the bounded study and exits. --demo points|switching|mixed
opens an interactive experiment with controls in the Tool sidebar.
"""
import argparse
import ctypes
from ctypes import wintypes
from collections import deque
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
from mathutils import Quaternion, Vector

parser=argparse.ArgumentParser()
parser.add_argument('--benchmark',action='store_true')
parser.add_argument('--demo',choices=('points','switching','mixed'),default='points')
parser.add_argument('--count',type=int,choices=(100_000,1_000_000),default=100_000)
parser.add_argument('--smoke',action='store_true')
parser.add_argument('--initial-switch',choices=('NATIVE','GPU_POINTS','PREPARE'))
parser.add_argument('--extra-only',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
# The older helper has its own CLI parser. Do not give it this script's options.
saved_argv=sys.argv[:]
sys.argv=sys.argv[:sys.argv.index('--')] if '--' in sys.argv else sys.argv
sys.path.insert(0,str(Path(__file__).resolve().parent))
import phase4_feasibility as p
sys.argv=saved_argv
OUT=p.work_paths.directory('phase4-particles-round2')


def emit(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2),encoding='utf8')


def memory():
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD),
                  *[(name,ctypes.c_size_t) for name in ('PeakWorkingSetSize','WorkingSetSize',
                    'QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                    'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]]
    counters=Counters(); counters.cb=ctypes.sizeof(counters)
    kernel=ctypes.WinDLL('kernel32'); kernel.GetCurrentProcess.restype=wintypes.HANDLE
    process=kernel.GetCurrentProcess()
    get_info=ctypes.WinDLL('psapi').GetProcessMemoryInfo
    get_info.argtypes=(wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD)
    get_info.restype=wintypes.BOOL
    ok=get_info(process,ctypes.byref(counters),counters.cb)
    if not ok: raise ctypes.WinError()
    return {'working_set_bytes':counters.WorkingSetSize,'private_bytes':counters.PrivateUsage}


def snapshot(n,frame):
    return np.load(p.OUT/f'frame-{n}-{frame%8}.npy')


def shader():
    info=gpu.types.GPUShaderCreateInfo()
    interface=gpu.types.GPUStageInterfaceInfo('round2_particles')
    interface.smooth('VEC2','uv'); interface.flat('VEC4','particleColor')
    info.vertex_in(0,'VEC2','corner'); info.vertex_out(interface)
    info.push_constant('MAT4','viewProjection')
    # Pack settings into vectors to stay below the portable 128-byte limit.
    info.push_constant('VEC4','viewRightRadius'); info.push_constant('VEC4','viewUpGain')
    info.push_constant('VEC4','pixelScaleStyle')
    info.sampler(0,'FLOAT_2D','positionRadius'); info.sampler(1,'FLOAT_2D','colors')
    info.fragment_out(0,'VEC4','fragColor')
    info.vertex_source('''
    void main() {
      ivec2 at=ivec2(gl_InstanceID%1024,gl_InstanceID/1024);
      vec4 pr=texelFetch(positionRadius,at,0);
      particleColor=texelFetch(colors,at,0); uv=corner;
      int style=int(pixelScaleStyle.z);
      if(style==0) {
        gl_Position=viewProjection*vec4(pr.xyz,1.0);
        gl_Position.xy+=corner*pixelScaleStyle.xy*gl_Position.w;
      } else {
        float radius=style==1 ? viewRightRadius.w : pr.w;
        vec3 offset=(viewRightRadius.xyz*corner.x+viewUpGain.xyz*corner.y)*radius;
        gl_Position=viewProjection*vec4(pr.xyz+offset,1.0);
      }
    }''')
    info.fragment_source('''
    void main() {
      float r=length(uv); if(r>1.0) discard;
      int style=int(pixelScaleStyle.z);
      if(style<2) fragColor=vec4(particleColor.rgb,1.0);
      else {
        float a=viewUpGain.w*(1.0-smoothstep(0.0,1.0,r));
        fragColor=vec4(particleColor.rgb*a,a);
      }
    }''')
    return gpu.shader.create_from_info(info)


class QuadRenderer:
    """One shared rectangle, texture-backed per-particle data, three visual styles."""
    def __init__(self,data):
        self.shader=shader()
        self.batch=batch_for_shader(self.shader,'TRIS',
            {'corner':((-1,-1),(1,-1),(1,1),(-1,1))},indices=((0,1,2),(0,2,3)))
        self.style='GPU_POINTS'; self.size_pixels=3.0; self.world_radius=.012; self.gain=.004
        self.visible=False; self.textures=[]; self.error=None
        self.update(data)
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.draw,(),'WINDOW','POST_VIEW')
    def update(self,data):
        self.count=len(data); height=math.ceil(len(data)/1024)
        padded=np.zeros((height*1024,8),'f4'); padded[:len(data)]=data
        textures=[]
        for cols in (slice(0,4),slice(4,8)):
            buf=gpu.types.Buffer('FLOAT',height*1024*4,padded[:,cols].copy().ravel())
            textures.append(gpu.types.GPUTexture((1024,height),format='RGBA32F',data=buf))
        self.textures=textures
    def draw(self):
        if not self.visible or bpy.context.region_data is None: return
        try:
            rv=bpy.context.region_data; region=bpy.context.region
            depth=gpu.state.depth_test_get(); mask=gpu.state.depth_mask_get(); blend=gpu.state.blend_get()
            soft=self.style=='GPU_SOFT'
            gpu.state.depth_test_set('LESS_EQUAL'); gpu.state.depth_mask_set(not soft)
            gpu.state.blend_set('ADDITIVE_PREMULT' if soft else 'NONE')
            try:
                inv=rv.view_matrix.inverted(); sh=self.shader; sh.bind()
                sh.uniform_float('viewProjection',rv.perspective_matrix)
                sh.uniform_float('viewRightRadius',(*inv.col[0].to_3d(),self.world_radius))
                sh.uniform_float('viewUpGain',(*inv.col[1].to_3d(),self.gain))
                sh.uniform_float('pixelScaleStyle',(self.size_pixels/region.width,self.size_pixels/region.height,
                                 {'GPU_POINTS':0,'GPU_WORLD':1,'GPU_SOFT':2}[self.style],0))
                sh.uniform_sampler('positionRadius',self.textures[0]); sh.uniform_sampler('colors',self.textures[1])
                self.batch.draw_instanced(sh,instance_count=self.count)
            finally:
                gpu.state.depth_test_set(depth); gpu.state.depth_mask_set(mask); gpu.state.blend_set(blend)
        except Exception:
            self.error=traceback.format_exc()
    def close(self):
        if self.handle is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW'); self.handle=None
        self.textures=[]


class NativeRenderer:
    def __init__(self,data):
        self.ob,_=p.native_build('native_points',data)
        self.ob.name='Native n-body particles'
        self.update(data); self.visible=False
    @property
    def visible(self): return not self.ob.hide_get()
    @visible.setter
    def visible(self,value): self.ob.hide_set(not value)
    def update(self,data): p.native_update(self.ob,'native_points',data)
    def close(self):
        pc=self.ob.data; mats=list(pc.materials)
        bpy.data.objects.remove(self.ob,do_unlink=True); bpy.data.pointclouds.remove(pc)
        for mat in mats:
            if mat.users==0: bpy.data.materials.remove(mat)


class Display:
    """Switchable representations of one snapshot, or two disjoint components."""
    def __init__(self):
        self.native=None; self.gpu=None; self.mode='GPU_POINTS'; self.policy='DISCARD'
        self.serial=0; self.current={}; self.data=None; self.native_fraction=.5
        self.last_switch={}; self.prepare_ms=0
    def close(self):
        if self.gpu: self.gpu.close(); self.gpu=None
        if self.native: self.native.close(); self.native=None
        self.current={}
    def colours(self,data,component):
        result=data.copy()
        result[:,4:8]=(1,.65,.14,1) if component=='native' else (.15,.55,1,1)
        return result
    def ensure(self,kind):
        if getattr(self,kind) is None:
            setattr(self,kind,NativeRenderer(self.data) if kind=='native' else QuadRenderer(self.data))
            self.current[kind]=self.serial
    def update(self,data):
        self.data=data; self.serial+=1
        if self.mode.startswith('MIXED'):
            cut=round(len(data)*self.native_fraction)
            self.native.update(self.colours(data[:cut],'native'))
            self.gpu.update(self.colours(data[cut:],'gpu'))
        else:
            targets=('native','gpu') if self.policy=='CURRENT' else (('native',) if self.mode=='NATIVE' else ('gpu',))
            for kind in targets:
                self.ensure(kind); getattr(self,kind).update(data); self.current[kind]=self.serial
    def switch(self,mode):
        start=time.perf_counter(); old=self.mode
        mixed_change=old.startswith('MIXED')!=mode.startswith('MIXED')
        if mixed_change: self.close()
        if self.policy=='DISCARD' and not mode.startswith('MIXED'):
            if mode=='NATIVE' and self.gpu: self.gpu.close(); self.gpu=None; self.current.pop('gpu',None)
            if mode!='NATIVE' and self.native: self.native.close(); self.native=None; self.current.pop('native',None)
        self.mode=mode
        if mode.startswith('MIXED'):
            cut=round(len(self.data)*self.native_fraction)
            if self.native is None: self.native=NativeRenderer(self.colours(self.data[:cut],'native'))
            if self.gpu is None: self.gpu=QuadRenderer(self.colours(self.data[cut:],'gpu'))
        else:
            kind='native' if mode=='NATIVE' else 'gpu'; self.ensure(kind)
            if self.current.get(kind)!=self.serial:
                getattr(self,kind).update(self.data); self.current[kind]=self.serial
        if self.native: self.native.visible=mode=='NATIVE' or mode.startswith('MIXED')
        if self.gpu:
            self.gpu.style='GPU_POINTS' if mode=='MIXED_POINTS' else 'GPU_SOFT' if mode=='MIXED' else mode if mode!='NATIVE' else 'GPU_POINTS'
            self.gpu.visible=mode!='NATIVE'
        self.last_switch={'from':old,'to':mode,'cpu_ms':1000*(time.perf_counter()-start)}
        return self.last_switch.copy()
    def check(self):
        if self.gpu and self.gpu.error: raise RuntimeError(self.gpu.error)
    def prepare(self,redraw):
        start=time.perf_counter(); mode=self.mode
        if mode.startswith('MIXED'): return
        self.ensure('native'); self.ensure('gpu')
        for kind in ('native','gpu'):
            getattr(self,kind).update(self.data); self.current[kind]=self.serial
        # Warm both rendered paths, including native dependency/evaluation work.
        for target in ('NATIVE','GPU_POINTS'):
            self.switch(target); redraw()
        self.switch(mode); redraw()
        self.prepare_ms=1000*(time.perf_counter()-start)


window,area,region=p.setup_view()
rv=area.spaces.active.region_3d
bpy.context.scene.world.use_nodes=True
bpy.context.scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0


def redraw(iterations=1):
    with bpy.context.temp_override(window=window,area=area,region=region):
        area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=iterations)


def screen(name):
    redraw(2)
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def plane(name,x,alpha):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x-1,-1,0),(x+1,-1,0),(x+1,1,0),(x-1,1,0)],[],[(0,1,2,3)])
    ob=bpy.data.objects.new(name,mesh); bpy.context.scene.collection.objects.link(ob)
    m=bpy.data.materials.new(name); m.use_nodes=True
    nodes=m.node_tree.nodes; links=m.node_tree.links; nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial'); em=nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value=(1,0,0,1) if alpha<1 else (0,.6,0,1)
    if alpha<1:
        mix=nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value=alpha
        transparent=nodes.new('ShaderNodeBsdfTransparent')
        links.new(transparent.outputs[0],mix.inputs[1]); links.new(em.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],output.inputs['Surface']); m.surface_render_method='BLENDED'
        m.use_transparency_overlap=True
    else: links.new(em.outputs[0],output.inputs['Surface'])
    mesh.materials.append(m)
    return ob


def clear_planes():
    for ob in list(bpy.data.objects):
        if ob.type=='MESH':
            mesh=ob.data; mats=list(mesh.materials); bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.meshes.remove(mesh)
            for mat in mats:
                if mat.users==0: bpy.data.materials.remove(mat)


def visual_checks():
    """Sparse checks distinguish hard depth writes, clipping, sizes and mixed depth."""
    rv.view_rotation=Quaternion((1,0,0,0)); rv.view_distance=8; rv.view_perspective='ORTHO'
    d=np.zeros((6,8),'f4')
    d[:,:3]=[(-1.8,0,.5),(-1.8,0,-.5),(0,0,-.5),(0,0,.5),(1.8,0,.5),(1.8,0,-.5)]
    d[:,3]=.3
    d[:,4:8]=[(0,.4,1,1),(1,.1,0,1),(1,.1,0,1),(0,.4,1,1),(0,.4,1,1),(1,.1,0,1)]
    q=QuadRenderer(d); q.visible=True; q.size_pixels=64
    screen('hard-depth-order')
    assert q.error is None,q.error
    q.style='GPU_WORLD'; q.world_radius=.3
    screen('hard-world-size'); rv.view_distance=4; screen('hard-world-size-zoom')
    q.style='GPU_POINTS'; screen('hard-pixel-size-zoom')
    q.close(); rv.view_distance=8
    # Native + hard GPU disc in the same depth locations, two orders.
    d=d[:4].copy(); d[:,0]=(-1.5,-.5,.5,1.5); d[:,2]=(.5,-.5,.5,-.5)
    d[:,4:8]=(1,.55,0,1)
    native=NativeRenderer(d); native.visible=True
    native.ob.data.attributes['radius'].data.foreach_set('value',np.full(4,.28,'f4')); native.ob.data.update_tag()
    g=d.copy(); g[:,2]*=-1; g[:,4:8]=(0,.4,1,1)
    q=QuadRenderer(g); q.style='GPU_WORLD'; q.world_radius=.28; q.visible=True
    screen('mixed-hard-native-depth')
    native.close(); q.close()
    # Transparent-slice surrogate, repeated with native + fast SPH on disjoint sites.
    plane('Transparent test slice',-1,.65); plane('Opaque occluder',1,1)
    d=np.zeros((8,8),'f4'); d[:,0]=[-1.5,-.5,.5,1.5]*2
    d[:4,1]=.45; d[4:,1]=-.45; d[:,2]=[-.7,.7,-.7,.7]*2
    d[:,3]=.23; d[:,4:8]=(1,.55,0,1)
    native=NativeRenderer(d[:4]); native.visible=True
    native.ob.data.attributes['radius'].data.foreach_set('value',d[:4,3].copy()); native.ob.data.update_tag()
    d[4:,4:8]=(0,.4,1,1)
    q=QuadRenderer(d[4:]); q.style='GPU_SOFT'; q.gain=.8; q.visible=True
    screen('mixed-transparency'); q.close(); native.close(); clear_planes()
    rv.view_rotation=Vector((0,-1,.65)).to_track_quat('Z','Y'); rv.view_distance=9
    return {'captures':['hard-depth-order','hard-world-size','hard-world-size-zoom',
                        'hard-pixel-size-zoom','mixed-hard-native-depth','mixed-transparency']}


def benchmark():
    display=Display()
    report_name='round2-extra.json' if args.extra_only else 'round2.json'
    report={'version':bpy.app.version_string,'gpu':gpu.platform.renderer_get(),
      'backend':gpu.platform.backend_type_get(),'viewport':[region.width,region.height],
      'playback':[],'switches':[],'preparations':[],
      'protocol':'Playback: 1 second warm-up + 5 seconds normal redraw; each update reads an external OS-cached snapshot. Switching: current snapshot already in RAM, CPU switch + first forced redraw; shader/driver caches may be warm. No physical scanout claim. Preparation renders both paths once. Resident-stale refreshes on switch. Resident-current updates both on each frame. Total logical particle count never exceeds one million.'}
    state={'serial':0,'seen':-1,'draws':[],'job':-1,'started':0,'kind':'start'}
    def observe():
        if state['serial']!=state['seen']:
            state['seen']=state['serial']; state['draws'].append((time.perf_counter(),state['serial']))
    observer=bpy.types.SpaceView3D.draw_handler_add(observe,(),'WINDOW','POST_PIXEL')
    jobs=[(n,mode,policy,fraction) for n in (100_000,1_000_000)
          for mode,policy,fraction in [('GPU_POINTS','DISCARD',.5),('GPU_WORLD','DISCARD',.5),
              ('GPU_SOFT','DISCARD',.5),('NATIVE','DISCARD',.5),('MIXED','DISCARD',.5),
              ('MIXED','DISCARD',.1),('GPU_POINTS','CURRENT',.5)]]
    if args.extra_only: jobs=[(n,'MIXED_POINTS','DISCARD',.5) for n in (100_000,1_000_000)]
    def switches(n):
        for policy in ('DISCARD','LAZY','CURRENT'):
            display.close(); display.policy='DISCARD'; display.mode='GPU_POINTS'
            display.data=snapshot(n,0); display.switch('GPU_POINTS'); redraw(2)
            baseline=memory(); display.policy=policy
            if policy!='DISCARD':
                display.prepare(redraw)
                report['preparations'].append({'count':n,'policy':policy,'ms':display.prepare_ms,
                                               'before':baseline,'after':memory()})
            for i in range(8):
                # Advance the source; a hidden LAZY renderer is intentionally stale.
                display.update(snapshot(n,i+1)); redraw()
                target='NATIVE' if display.mode!='NATIVE' else 'GPU_POINTS'
                start=time.perf_counter(); row=display.switch(target); switched=time.perf_counter()
                redraw(); ended=time.perf_counter(); display.check()
                row.update(count=n,policy=policy,trial=i,first_draw_ms=1000*(ended-switched),
                           total_ms=1000*(ended-start),memory=memory())
                report['switches'].append(row)
        # Same textures and shader: only hard/soft display state changes.
        display.close(); display.policy='LAZY'; display.mode='GPU_POINTS'; display.data=snapshot(n,0)
        display.switch('GPU_POINTS'); redraw(2)
        display.switch('GPU_SOFT'); redraw(2); display.switch('GPU_POINTS'); redraw()
        for i in range(8):
            target='GPU_SOFT' if display.mode!='GPU_SOFT' else 'GPU_POINTS'
            start=time.perf_counter(); row=display.switch(target); switched=time.perf_counter(); redraw()
            row.update(count=n,policy='SAME_GPU_BUFFER',trial=i,first_draw_ms=1000*(time.perf_counter()-switched),
                       total_ms=1000*(time.perf_counter()-start))
            report['switches'].append(row)
        emit(report_name,report)
    def tick():
        try:
            if state['kind']=='start':
                if not args.extra_only: report['visual_checks']=visual_checks()
                state['kind']='next'
            if state['kind']=='next':
                display.close(); state['job']+=1
                if state['job']>=len(jobs):
                    if args.extra_only:
                        display.close(); bpy.types.SpaceView3D.draw_handler_remove(observer,'WINDOW')
                        report['complete']=True; emit(report_name,report)
                        print('ROUND2_EXTRA_COMPLETE',flush=True); bpy.ops.wm.quit_blender(); return None
                    state['kind']='switch'; state['switch_n']=100_000; return .2
                n,mode,policy,fraction=jobs[state['job']]
                display.mode='GPU_POINTS'; display.policy='DISCARD'; display.native_fraction=fraction
                display.data=snapshot(n,0); display.switch(mode); display.policy=policy
                if policy=='CURRENT': display.prepare(redraw)
                redraw(2)
                state.update(started=time.perf_counter(),serial=0,seen=-1,draws=[],submitted=[],kind='play')
                return .001
            if state['kind']=='play':
                n,mode,policy,fraction=jobs[state['job']]; now=time.perf_counter()
                if now-state['started']>=6:
                    times=[t for t,s in state['draws'] if t>=state['started']+1]
                    row={'count':n,'mode':mode,'policy':policy,'native_fraction':fraction if mode.startswith('MIXED') else None,
                         'frames_drawn':len(times),'measured_seconds':now-state['started']-1,
                         'drawn_fps':(len(times)-1)/(times[-1]-times[0]),
                         'draw_interval_ms':p.stats(np.diff(times)*1000),'memory':memory()}
                    report['playback'].append(row); emit(report_name,report)
                    print('ROUND2_PLAYBACK',json.dumps(row),flush=True)
                    if n==100_000 and policy=='DISCARD' and (mode!='MIXED' or fraction==.5): screen('play-'+mode.lower())
                    state['kind']='next'; return .1
                display.update(snapshot(n,state['serial'])); state['serial']+=1
                state['submitted'].append(time.perf_counter()); area.tag_redraw(); display.check(); return .001
            if state['kind']=='switch':
                switches(state['switch_n'])
                print('ROUND2_SWITCHES',state['switch_n'],flush=True)
                if state['switch_n']==100_000: state['switch_n']=1_000_000; return .2
                display.close(); bpy.types.SpaceView3D.draw_handler_remove(observer,'WINDOW')
                report['complete']=True; emit(report_name,report)
                print('ROUND2_COMPLETE',flush=True); bpy.ops.wm.quit_blender(); return None
        except Exception:
            report['error']=traceback.format_exc(); emit(report_name,report); print(report['error'],flush=True)
            display.close(); bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick,first_interval=2)


DEMO=None


class Demo:
    def __init__(self):
        self.display=Display(); self.frame=0; self.times=deque(maxlen=90); self.pending=True
        self.switch_pending=False; self.reload=True; self.last_frame=0; self.started=time.perf_counter()
        self.quit_started=None
    def apply(self):
        scene=bpy.context.scene
        need_prepare=(self.reload or self.display.policy!=scene.p4_policy or
                      self.display.native is None or self.display.gpu is None or
                      self.display.mode.startswith('MIXED')!=scene.p4_mode.startswith('MIXED'))
        if self.reload:
            self.display.close(); self.display.mode='GPU_POINTS'; self.display.data=snapshot(int(scene.p4_count),self.frame)
            self.reload=False
        self.display.native_fraction=.5
        self.display.policy=scene.p4_policy
        self.display.switch(scene.p4_mode)
        if need_prepare and scene.p4_policy!='DISCARD' and not scene.p4_mode.startswith('MIXED'): self.display.prepare(redraw)
        self.display.check(); self.pending=False; area.tag_redraw()
    def tick(self):
        try:
            scene=bpy.context.scene
            if self.pending: self.apply()
            if scene.p4_play:
                self.display.update(snapshot(int(scene.p4_count),self.frame)); self.frame=(self.frame+1)%8
                self.times.append(time.perf_counter()); area.tag_redraw()
            if args.smoke and time.perf_counter()-self.started>2:
                # Exercise the interactive callbacks/controls before closing.
                if self.quit_started is None:
                    bpy.ops.phase4.mode(mode='NATIVE' if args.demo=='switching' else 'GPU_WORLD' if args.demo=='points' else 'MIXED')
                    scene.p4_policy='LAZY' if args.demo=='switching' else 'DISCARD'
                    if args.demo=='switching': scene.p4_count='1000000'
                    if args.demo=='mixed': bpy.ops.phase4.mode(mode='MIXED_POINTS')
                    self.quit_started=time.perf_counter()
                elif time.perf_counter()-self.quit_started>2:
                    if args.demo=='switching':
                        # Verify that leaving a mixed display restores prepared
                        # full-size alternatives, rather than retaining halves.
                        scene.p4_play=False
                        bpy.ops.phase4.mode(mode='MIXED'); self.apply()
                        bpy.ops.phase4.mode(mode='GPU_POINTS'); self.apply()
                        assert self.display.native is not None and self.display.gpu is not None
                        assert len(self.display.native.ob.data.points)==int(scene.p4_count)
                        assert self.display.gpu.count==int(scene.p4_count)
                        bpy.ops.phase4.mode(mode='NATIVE'); self.apply()
                    self.display.check(); screen('demo-'+args.demo)
                    emit('demo-'+args.demo+'.json',{'complete':True,'mode':scene.p4_mode,
                         'count':int(scene.p4_count),'policy':scene.p4_policy,'last_switch':self.display.last_switch})
                    self.display.close(); bpy.ops.wm.quit_blender(); return None
            return .02
        except Exception:
            emit('demo-error.json',{'error':traceback.format_exc()}); print(traceback.format_exc(),flush=True)
            bpy.ops.wm.quit_blender(); return None


def changed(self,context):
    if DEMO: DEMO.pending=True


def count_changed(self,context):
    if DEMO: DEMO.pending=True; DEMO.reload=True


class P4_OT_mode(bpy.types.Operator):
    bl_idname='phase4.mode'; bl_label='Change particle representation'
    mode:bpy.props.StringProperty()
    def execute(self,context): context.scene.p4_mode=self.mode; return {'FINISHED'}


class P4_PT_demo(bpy.types.Panel):
    bl_label='Isolated particle experiment'; bl_idname='P4_PT_demo'
    bl_space_type='VIEW_3D'; bl_region_type='UI'; bl_category='Tool'; bl_order=-100
    def draw(self,context):
        layout=self.layout; scene=context.scene
        layout.prop(scene,'p4_count',text='Particles')
        for mode,label in [('GPU_POINTS','GPU sharp points (3 pixels)'),('GPU_WORLD','GPU sharp points (world size)'),
                           ('GPU_SOFT','GPU soft particles'),('NATIVE','Native points'),('MIXED','Native stars + GPU soft gas'),
                           ('MIXED_POINTS','Native stars + GPU sharp points')]:
            op=layout.operator('phase4.mode',text=label,depress=scene.p4_mode==mode); op.mode=mode
        layout.prop(scene,'p4_play',text='Animate external snapshots')
        row=layout.row(); row.enabled=not scene.p4_mode.startswith('MIXED')
        row.prop(scene,'p4_policy',text='Switching')
        layout.label(text='Mixed: 50% native, 50% GPU.')
        layout.label(text='MMB: orbit. Wheel: zoom. N: Tool sidebar.')
        if DEMO:
            layout.separator()
            layout.label(text=f"Last switch CPU: {DEMO.display.last_switch.get('cpu_ms',0):.1f} ms")
            layout.label(text=f'Last preparation: {DEMO.display.prepare_ms:.1f} ms')
            layout.label(text='Pausing holds the current snapshot.')


def demo():
    global DEMO
    for cls in (P4_OT_mode,P4_PT_demo): bpy.utils.register_class(cls)
    bpy.types.Scene.p4_mode=bpy.props.EnumProperty(items=[(s,s,'') for s in ('GPU_POINTS','GPU_WORLD','GPU_SOFT','NATIVE','MIXED','MIXED_POINTS')],update=changed)
    bpy.types.Scene.p4_count=bpy.props.EnumProperty(items=[('100000','100,000',''),('1000000','1,000,000','')],update=count_changed)
    bpy.types.Scene.p4_policy=bpy.props.EnumProperty(items=[('DISCARD','Build on demand','Keep only the active representation'),
        ('LAZY','Prepare, update on switch','Keep both, refresh the hidden representation when selected'),
        ('CURRENT','Keep both current','Update both representations during playback')],update=changed)
    bpy.types.Scene.p4_play=bpy.props.BoolProperty(default=True)
    scene=bpy.context.scene; scene.p4_count=str(args.count)
    scene.p4_mode={'points':'GPU_POINTS','switching':'GPU_POINTS','mixed':'MIXED'}[args.demo]
    scene.p4_policy='LAZY' if args.demo=='switching' else 'DISCARD'
    area.spaces.active.show_region_ui=True
    DEMO=Demo(); bpy.app.timers.register(DEMO.tick,first_interval=1)
    print('ROUND2_DEMO_READY',args.demo,flush=True)


def initial_switch():
    def tick():
        try:
            display=Display(); display.data=snapshot(args.count,0)
            source='GPU_POINTS' if args.initial_switch in ('NATIVE','PREPARE') else 'NATIVE'
            display.switch(source); redraw(2)
            before=memory(); start=time.perf_counter()
            if args.initial_switch=='PREPARE':
                display.policy='LAZY'; display.prepare(redraw); row={'preparation_ms':display.prepare_ms}
            else: row=display.switch(args.initial_switch)
            switched=time.perf_counter(); redraw()
            row.update(count=args.count,total_ms=1000*(time.perf_counter()-start),
                       first_draw_ms=1000*(time.perf_counter()-switched),before=before,after=memory())
            display.check(); emit('initial-'+args.initial_switch.lower()+'.json',row)
            display.close(); print('ROUND2_INITIAL_SWITCH',json.dumps(row),flush=True)
        except Exception:
            emit('initial-error.json',{'error':traceback.format_exc()}); print(traceback.format_exc(),flush=True)
        bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick,first_interval=2)


if args.initial_switch: initial_switch()
elif args.benchmark: benchmark()
else: demo()
