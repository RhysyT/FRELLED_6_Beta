"""Counterbalanced GUI load/FPS/control tests, isolated from production viewer."""
from pathlib import Path
import sys,json,time,traceback,statistics,math,ctypes,platform
import bpy,numpy as np
from mathutils import Vector,Euler
sys.path.insert(0,str(Path(__file__).resolve().parent));import engine as e
OUT=e.OUT
M33='--m33' in sys.argv
REPORT_NAME='m33-benchmark' if M33 else 'benchmark'
FIXTURES=json.loads((OUT/'m33-fixtures.json').read_text()) if M33 else None
class Memory(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]
class Power(ctypes.Structure):
    _fields_=[('ACLineStatus',ctypes.c_ubyte),('BatteryFlag',ctypes.c_ubyte),('BatteryLifePercent',ctypes.c_ubyte),('SystemStatusFlag',ctypes.c_ubyte),('BatteryLifeTime',ctypes.c_ulong),('BatteryFullLifeTime',ctypes.c_ulong)]
def memory():
    ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Memory),ctypes.c_ulong]
    m=Memory();m.cb=ctypes.sizeof(m)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(m),m.cb):return dict(error=ctypes.GetLastError())
    return dict(working_mib=m.WorkingSetSize/2**20,private_mib=m.PrivateUsage/2**20)
def power():
    p=Power();ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p));return dict(ac=int(p.ACLineStatus),battery_percent=int(p.BatteryLifePercent))
report=dict(blender=bpy.app.version_string,platform=platform.platform(),power_start=power(),cases=[])
queue=[]
for repeat in range(2):
    for n in ((2,) if M33 else ((1,2,4,8) if repeat==0 else (8,4,2,1))):
        for mode in ('3D','2D'):
            for method in (e.METHODS if repeat==0 else tuple(reversed(e.METHODS))):queue.append((repeat,n,mode,method))
index=0;phase='build';state=None;samples=[];iteration=0;current=None;start_total=time.monotonic()

def area():return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def draw():
    a=area();r=next(r for r in a.regions if r.type=='WINDOW')
    with bpy.context.temp_override(area=a,region=r):a.tag_redraw();bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
def stats(values):
    return dict(frames=len(values),mean_ms=float(np.mean(values)),median_ms=float(np.median(values)),p95_ms=float(np.percentile(values,95)),fps=1000/float(np.mean(values)),samples_ms=values)
def save(): (OUT/(REPORT_NAME+'.json')).write_text(json.dumps(report,indent=2))

def tick():
    global index,phase,state,samples,iteration,current,first_start
    try:
        a=area();space=a.spaces.active;r=space.region_3d
        if phase=='build':
            if index==len(queue):
                report['power_end']=power();report['elapsed_seconds']=time.monotonic()-start_total;report['complete']=True;save();bpy.ops.wm.quit_blender();return None
            repeat,n,mode,method=queue[index];print('CASE_START',repeat,n,mode,method,flush=True)
            current=dict(repeat=repeat,count=n,mode=mode,method=method,power=power(),memory_before=memory())
            state=e.build(method,n,mode,fixtures=FIXTURES);current['construction_seconds']=state['construction_seconds'];current['resources']=e.counts(state);current['memory_after_build']=memory()
            space.shading.type='MATERIAL';space.shading.use_scene_world=True;space.shading.use_scene_lights=True;space.show_region_ui=False;space.show_region_toolbar=False;space.overlay.show_overlays=False;space.show_gizmo=False
            r.view_location=(50,50,50);r.view_distance=200;r.view_perspective='ORTHO';r.view_rotation=e.orientation('XY',-1)
            current['window']=[bpy.context.window.width,bpy.context.window.height];window_region=next(x for x in a.regions if x.type=='WINDOW');current['viewport']=[window_region.width,window_region.height]
            first_start=time.perf_counter();import gpu
            for im in bpy.data.images:
                if im.users:gpu.texture.from_image(im)
            current['upload_seconds']=time.perf_counter()-first_start
            first_start=time.perf_counter();iteration=0;phase='prime';return .05
        if phase=='prime':
            axis=('XY','XZ','ZY')[iteration%3];negative=bool((iteration//3)%2);e.choose(state,axis,negative);r.view_rotation=e.orientation(axis,-1 if negative else 1);draw();iteration+=1
            if iteration==12:
                current['prime_draw_seconds']=time.perf_counter()-first_start
                current['cached_load_seconds']=current['construction_seconds']+current['upload_seconds']+current['prime_draw_seconds']
                current['memory_after_prime']=memory();iteration=0;samples=[];phase='orbit'
            return .001
        if phase=='orbit':
            # 72 timed views, traversing projections and both signs. The first
            # 12 extra frames warm the repeat; use identical paths for all cases.
            i=iteration;angle=i/72*math.tau
            direction=Vector((math.cos(angle)*math.cos(.75*math.sin(angle*2)),math.sin(angle)*math.cos(.75*math.sin(angle*2)),math.sin(.75*math.sin(angle*2))))
            start=time.perf_counter();r.view_rotation=direction.to_track_quat('Z','Y');axis=e.geometry.choose_projection(direction,state['projection']);e.choose(state,axis,direction[e.geometry.AXES[axis]]<0);draw();elapsed=(time.perf_counter()-start)*1000
            if iteration>=12:samples.append(elapsed)
            iteration+=1
            if iteration==84:current['orbit']=stats(samples);samples=[];iteration=0;phase='controls';e.choose(state,'XY',False);r.view_rotation=e.orientation('XY',1)
            return .001
        if phase=='controls':
            p=state['props'][0];start=time.perf_counter();p.high=.55+.35*(.5+.5*math.sin(iteration*.4));e.update(state['groups'][0],p,state['fixtures'][0]['manifest']['settings']);draw();elapsed=(time.perf_counter()-start)*1000
            if iteration>=4:samples.append(elapsed)
            iteration+=1
            if iteration==20:
                current['live_range']=stats(samples);p.high=1.;e.update(state['groups'][0],p,state['fixtures'][0]['manifest']['settings']);samples=[];iteration=0;phase='palette'
            return .001
        if phase=='palette':
            p=state['props'][0];start=time.perf_counter();p.scheme=('hot','viridis')[iteration%2];e.update(state['groups'][0],p,state['fixtures'][0]['manifest']['settings']);draw();samples.append((time.perf_counter()-start)*1000);iteration+=1
            if iteration==4:
                current['palette_change']=stats(samples)
                p.scheme=e.SCHEMES[0];e.update(state['groups'][0],p,state['fixtures'][0]['manifest']['settings']);samples=[];iteration=0
                phase='playback' if state['mode']=='2D' else 'finish'
            return .001
        if phase=='playback':
            start=time.perf_counter();e.set_frame(state,35+iteration%16);draw();samples.append((time.perf_counter()-start)*1000);iteration+=1
            if iteration==16:current['playback_first']=stats(samples);samples=[]
            if iteration==32:current['playback_warm']=stats(samples);phase='finish'
            return .001
        if phase=='finish':
            current['memory_final']=memory();current['resources_final']=e.counts(state)
            if current['repeat']==0 and current['count'] in (2,8):bpy.ops.screen.screenshot(filepath=str(OUT/f"{REPORT_NAME}-{current['method']}-{current['count']}-{current['mode']}.png"))
            report['cases'].append(current);save();print('CASE_DONE',current['method'],current['count'],current['mode'],round(current['cached_load_seconds'],3),round(current['orbit']['fps'],2),flush=True)
            index+=1;phase='build';return .2
    except Exception:
        error=traceback.format_exc();print(error,flush=True);report['error']=error;report['failed_case']=current;save();bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
