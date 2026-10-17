"""Staged full-assembly rebuild timing, not a production Add/Remove operator."""
from pathlib import Path
import sys,time,json,traceback,ctypes
import bpy,gpu
sys.path.insert(0,str(Path(__file__).resolve().parent));import engine as e
class Memory(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Memory),ctypes.c_ulong]
def memory():
    m=Memory();m.cb=ctypes.sizeof(m);okay=ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(m),m.cb)
    return dict(working_mib=m.WorkingSetSize/2**20,private_mib=m.PrivateUsage/2**20) if okay else dict(error=ctypes.GetLastError())
KINDS=('objects','meshes','materials','node_groups','images')
queue=[(m,n) for m in e.METHODS for n in (2,4,2)];index=0;state=None;phase='build';rows=[];old=None;iteration=0
def area():return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def save(): (e.OUT/'operations.json').write_text(json.dumps(rows,indent=2))
def tick():
    global index,state,phase,old,current,iteration,start
    try:
        a=area();space=a.spaces.active;r=space.region_3d
        if phase=='build':
            if index==len(queue):save();bpy.ops.wm.quit_blender();return None
            method,n=queue[index];fresh=index%3==0
            old=None if fresh else {k:list(getattr(bpy.data,k)) for k in KINDS}
            if old:
                for ob in state['objects']:ob.hide_set(True);ob.hide_render=True
            current=dict(method=method,target=n,operation='initial' if fresh else ('add 2 -> 4' if n==4 else 'remove 4 -> 2'),memory_before=memory())
            start=time.perf_counter();state=e.build(method,n,'3D',clear_scene=fresh);current['construction_seconds']=state['construction_seconds']
            space.shading.type='MATERIAL';space.shading.use_scene_world=True;space.shading.use_scene_lights=True;space.overlay.show_overlays=False;space.show_gizmo=False;space.show_region_ui=False;space.show_region_toolbar=False
            r.view_location=(50,50,50);r.view_distance=200;r.view_perspective='ORTHO'
            t=time.perf_counter()
            for im in state['pool'].values():gpu.texture.from_image(im)
            current['upload_seconds']=time.perf_counter()-t;iteration=0;phase='prime';return .001
        if phase=='prime':
            axis=('XY','XZ','ZY')[iteration%3];negative=iteration>=3;e.choose(state,axis,negative);r.view_rotation=e.orientation(axis,-1 if negative else 1)
            region=next(x for x in a.regions if x.type=='WINDOW')
            with bpy.context.temp_override(area=a,region=region):a.tag_redraw();bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=1)
            iteration+=1
            if iteration<6:return .001
            current['ready_seconds']=time.perf_counter()-start;current['memory_before_commit']=memory();t=time.perf_counter()
            if old:
                for k in KINDS:
                    for item in old[k]:
                        if k!='images' or item.users==0:getattr(bpy.data,k).remove(item,do_unlink=True)
            current['retire_previous_seconds']=time.perf_counter()-t;current['memory_after_commit']=memory();current['resources']=e.counts(state)
            rows.append(current);save();print('ASSEMBLY',current,flush=True);index+=1;phase='build';return .1
    except Exception:
        rows.append(dict(error=traceback.format_exc()));save();bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
