"""Focused visual/numerical checks and natural-redraw playback for the isolated PoC."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import phase4_feasibility as p
import bpy
import numpy as np
import time
import traceback
from mathutils import Quaternion, Vector

window,area,region=p.setup_view()
rv=area.spaces.active.region_3d
world=bpy.context.scene.world
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs['Color'].default_value=(0,0,0,1)
world.node_tree.nodes.get('Background').inputs['Strength'].default_value=0
report={'checks':{},'playback':[], 'protocol':'Natural redraw playback: 1 second warm-up, 5 seconds measurement; timer requests new external frames as fast as possible. POST_PIXEL records distinct submitted frames drawn. No forced redraw and no intentional target-FPS delay. OS-cache reads. Draw completion is not physical monitor presentation.'}
state={'draw':None,'ob':None,'serial':0,'seen':-1,'draws':[],'phase':0,'ready':False}
original_velocity=p.velocity


def clear():
    if state['draw']: state['draw'].close(); state['draw']=None
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob,do_unlink=True)
    state['ob']=None
    p.velocity=original_velocity


def redraw():
    with bpy.context.temp_override(window=window,area=area,region=region):
        area.tag_redraw(); bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=2)


def capture(name):
    redraw()
    with bpy.context.temp_override(window=window,area=area,region=region):
        bpy.ops.screen.screenshot(filepath=str(p.OUT/(name+'-screen.png')))
    if state['draw']:
        state['draw'].capture=p.OUT/(name+'-layer.png'); redraw()
        assert state['draw'].error is None,state['draw'].error


def plane(name,x,color,alpha):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([(x-1,-1,0),(x+1,-1,0),(x+1,1,0),(x-1,1,0)],[],[(0,1,2,3)])
    ob=bpy.data.objects.new(name,mesh); bpy.context.scene.collection.objects.link(ob)
    mat=bpy.data.materials.new(name); mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links; nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial'); em=nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(*color,1)
    if alpha<1:
        tr=nodes.new('ShaderNodeBsdfTransparent'); mix=nodes.new('ShaderNodeMixShader'); mix.inputs[0].default_value=alpha
        links.new(tr.outputs[0],mix.inputs[1]); links.new(em.outputs[0],mix.inputs[2]); links.new(mix.outputs[0],out.inputs['Surface'])
        mat.surface_render_method='BLENDED'; mat.use_transparency_overlap=True
    else: links.new(em.outputs[0],out.inputs['Surface'])
    mesh.materials.append(mat)


def draw_observer():
    if state['serial']!=state['seen']:
        state['seen']=state['serial']; state['draws'].append((time.perf_counter(),state['serial']))


observer=bpy.types.SpaceView3D.draw_handler_add(draw_observer,(),'WINDOW','POST_PIXEL')
jobs=['radii','vectors','vectors_native','transparency_native','transparency_gpu',
      'play_native_100k','play_splats_100k','play_splats_1m','play_arrows_100k','play_arrows_1m']
if p.args.only:
    jobs=p.args.only.split(',')
result_name='validation-extra.json' if p.args.only else 'validation.json'


def tick():
    try:
        if state['phase']>=len(jobs):
            clear(); bpy.types.SpaceView3D.draw_handler_remove(observer,'WINDOW')
            report['complete']=True; p.emit(result_name,report)
            print('PHASE4_VALIDATION_COMPLETE',flush=True); bpy.ops.wm.quit_blender(); return None
        job=jobs[state['phase']]
        if not state['ready']:
            clear(); rv.view_rotation=Quaternion((1,0,0,0)); rv.view_distance=8; rv.view_perspective='ORTHO'
            if job=='radii':
                data=np.zeros((4,8),'f4'); data[:,0]=(-2.3,-.9,.7,2.3)
                data[:,3]=(.08,.16,.32,.64); data[:,4:8]=(0.2,0.65,1,1)
                state['draw']=p.GPUDraw('gpu_splats',data); state['draw'].gain=0.8
            elif job.startswith('vectors'):
                data=np.zeros((9,8),'f4'); data[:,:3]=[(x,y,0) for y in (1.3,0,-1.3) for x in (-1.7,0,1.7)]
                data[:,4:8]=(0.2,0.7,1,1)
                v=np.array([(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(0,-1,0),(0,0,-1),(0,0,0),(.5,.5,.5),(.2,-.3,.1)],'f4')*.8
                p.velocity=lambda data:v
                lines=p.vector_lines(data).reshape(9,6,3)
                np.testing.assert_allclose(lines[:,0],data[:,:3]); np.testing.assert_allclose(lines[:,1],data[:,:3]+v)
                assert np.isfinite(lines).all()
                np.testing.assert_allclose(lines[6],np.tile(data[6,:3],(6,1)))
                report['checks']['vector_endpoints_negative_axes_zero_length']=True
                if job=='vectors_native':
                    state['ob'],_=p.native_build('native_vectors',data); p.native_update(state['ob'],'native_vectors',data)
                else: state['draw']=p.GPUDraw('gpu_arrows',data)
                rv.view_rotation=Vector((.3,-.5,1)).to_track_quat('Z','Y')
            elif job.startswith('transparency'):
                data=np.zeros((4,8),'f4'); data[:,0]=(-1.5,-.5,.5,1.5); data[:,2]=(-.7,.7,-.7,.7)
                data[:,3]=.28; data[:,4:8]=(0,0.5,1,1)
                plane('Transparent red slice',-1,(1,0,0),.65)
                plane('Opaque green occluder',1,(0,1,0),1)
                if job=='transparency_native':
                    state['ob'],_=p.native_build('native_points',data); p.native_update(state['ob'],'native_points',data)
                    state['ob'].data.attributes['radius'].data.foreach_set('value',data[:,3].copy())
                    state['ob'].data.update_tag()
                else:
                    state['draw']=p.GPUDraw('gpu_splats',data); state['draw'].gain=1
            else:
                mode='native_points' if 'native' in job else 'gpu_arrows' if 'arrows' in job else 'gpu_splats'
                n=1_000_000 if '1m' in job else 100_000
                data=np.load(p.OUT/f'frame-{n}-0.npy')
                if mode.startswith('native'): state['ob'],_=p.native_build(mode,data); p.native_update(state['ob'],mode,data)
                else: state['draw']=p.GPUDraw(mode,data)
                state.update(mode=mode,n=n,started=time.perf_counter(),submitted=[],draws=[],serial=0,seen=-1)
                rv.view_rotation=Vector((0,-1,.65)).to_track_quat('Z','Y')
            state['ready']=True
            return 1.0 if not job.startswith('play_') else .001
        if job.startswith('play_'):
            now=time.perf_counter()
            if now-state['started']>=6:
                draws=[t for t,s in state['draws'] if t>=state['started']+1]
                submit=[t for t in state['submitted'] if t>=state['started']+1]
                report['playback'].append({'mode':state['mode'],'count':state['n'],
                    'measured_seconds':now-state['started']-1,'submitted':len(submit),'distinct_frames_drawn':len(draws),
                    'drawn_fps':(len(draws)-1)/(draws[-1]-draws[0]) if len(draws)>1 else 0,
                    'draw_interval_ms':p.stats(np.diff(draws)*1000) if len(draws)>1 else None})
                capture(job)
                print('PHASE4_PLAYBACK',report['playback'][-1],flush=True)
            else:
                data=np.load(p.OUT/f"frame-{state['n']}-{state['serial']%8}.npy")
                if state['draw']: state['draw'].update(data)
                else: p.native_update(state['ob'],state['mode'],data)
                state['serial']+=1; state['submitted'].append(time.perf_counter()); area.tag_redraw()
                return .001
        else:
            capture(job)
            if job=='radii':
                rv.view_rotation=Vector((1,-1,.3)).to_track_quat('Z','Y')
                capture('radii-orbit')
                rv.view_perspective='PERSP'; rv.view_distance=4
                capture('radii-perspective')
                report['checks']['splat_views_captured']=['orthographic','orbit','perspective']
        state['ready']=False; state['phase']+=1
        p.emit(result_name,report)
        return .2
    except Exception:
        report['error']=traceback.format_exc(); p.emit(result_name,report); print(report['error'],flush=True)
        bpy.ops.wm.quit_blender(); return None


bpy.app.timers.register(tick,first_interval=2)
