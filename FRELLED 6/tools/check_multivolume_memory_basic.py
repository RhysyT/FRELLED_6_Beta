"""Bounded GPU-format/memory accounting using three representative cached images."""
from pathlib import Path
import sys,json,traceback,subprocess,ctypes
from types import SimpleNamespace
import bpy,gpu
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/multi-volume-memory-basic';OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import ui,geometry
viewer.register()
report={};images=[]
class Memory(ctypes.Structure):
    _fields_=[('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage')]
def memory():
    ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
    ctypes.windll.psapi.GetProcessMemoryInfo.argtypes=[ctypes.c_void_p,ctypes.POINTER(Memory),ctypes.c_ulong]
    m=Memory();m.cb=ctypes.sizeof(m)
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),ctypes.byref(m),m.cb)
    return dict(working_mib=m.WorkingSetSize/2**20,private_mib=m.PrivateUsage/2**20)
def smi():
    return subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,memory.used,memory.free','--format=csv,noheader'],text=True,creationflags=0x08000000).strip()
def run():
    try:
        for action in ('remove','up','down'):
            expected='Remove the selected volume' if action=='remove' else 'Change volume order'
            assert ui.FRELLED_OT_volume_list.description(bpy.context,SimpleNamespace(action=action))==expected
        assert ui.FRELLED_OT_add_volume.bl_description=='Select a FITS file to load'
        assert ui.FRELLED_OT_load_volume.bl_description=='Overlay the selected FITS file using the current export range and projection settings'
        prop=bpy.context.scene.frelled.bl_rna.properties['additional_filepath']
        assert prop.description=='Full path of the additional FITS file to load' and prop.subtype=='NONE'
        report['ui_metadata_checks']=True
        cache=ROOT/'work/viewer-cache';records=[]
        for prefix in ('NGC2903_CO_21_p2_SN__export__','Synthetic_NGC2903_ring__export__'):
            paths=sorted((p/'result.json' for p in cache.glob(prefix+'*') if (p/'result.json').exists()),key=lambda p:p.stat().st_mtime,reverse=True)
            result=json.loads(paths[0].read_text());records.append(result)
        report['before']=smi();report['textures']=[]
        for axis,paths in records[0]['projections'].items():
            im=geometry.dataset_image('memory-probe',paths[len(paths)//2]);images.append(im)
            texture=gpu.texture.from_image(im)
            report['textures'].append(dict(axis=axis,width=texture.width,height=texture.height,format=texture.format,image_channels=im.channels,image_depth=im.depth))
        report['after_three_images']=smi()
        report['sources']=[dict(source=r['source'],shape=r['shape'],sparse=r.get('sparse_factor'),counts={a:len(paths) for a,paths in r['projections'].items()}) for r in records]
        report['texels_per_source']=[sum(len(paths)*({'XY':r['shape'][1]*r['shape'][2],'XZ':r['shape'][0]*r['shape'][2],'ZY':r['shape'][0]*r['shape'][1]}[a]) for a,paths in r['projections'].items()) for r in records]
        report['sample_before_gpu']=smi();report['sample_before_ram']=memory()
        # Twelve distinct images: enough to distinguish base texture and mip allocations,
        # without loading either full cube or creating renderer meshes/materials.
        for path in records[0]['projections']['XY'][:12]:
            im=geometry.dataset_image('memory-probe',path);images.append(im);gpu.texture.from_image(im)
        report['sample_texels']=12*records[0]['shape'][1]*records[0]['shape'][2]
        bpy.app.timers.register(finish,first_interval=1)
        return None
    except Exception:report['error']=traceback.format_exc();print(report['error'])
    (OUT/'probe.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender()
    return None
def finish():
    report['sample_after_gpu']=smi();report['sample_after_ram']=memory();report['success']=True
    s=bpy.context.scene;s['frelled_viewer']=True
    # Inspect the updated panel in this disposable session, without a full dataset.
    bpy.utils.unregister_class(ui.FRELLED_PT_volumes);ui.FRELLED_PT_volumes.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_volumes)
    from viewer import runtime
    runtime.setup()
    bpy.app.timers.register(capture,first_interval=1)
    return None
def capture():
    bpy.ops.screen.screenshot(filepath=str(OUT/'panel.png'))
    (OUT/'probe.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(run,first_interval=2)
