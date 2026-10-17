"""Bounded Windows export tests using only M33 and a tiny crop of it."""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import importlib.util
import json
import re
import sys
import time
import types
import numpy as np
from PIL import Image
from astropy.io import fits

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/colour-2d/parallel'
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'viewer'))
from process_tree import ProcessTree
from fits_data import select_cube, scale_cube
source=ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'
data,_=select_cube(source)
tiny=OUT/'M33-crop.fits'
fits.writeto(tiny,data[39:41,:3,:4],overwrite=True)
report={}

def launch(name, source=source, workers=2, failure=None):
    dest=OUT/name; dest.mkdir(exist_ok=True)
    req=dict(version=1,operation='export',source=str(source),directory=str(dest),
             settings=dict(low=.001,high=1.,log=True),workers=workers)
    request=dest/'request.json'; request.write_text(json.dumps(req))
    result=dest/'result.json'; result.unlink(missing_ok=True)
    if failure=='write':
        (dest/'XY_00000.png').mkdir(exist_ok=True)
    logpath=dest/'worker.log'
    peak=0; killed=False; extra=False; process_images=[]
    with logpath.open('w') as log:
        tree=ProcessTree(3 if workers==2 else 1)
        start=time.monotonic()
        try:
            process=tree.start([sys.executable,str(ROOT/'viewer/External_RenderImages.py'),
                                '--request',str(request),'--result',str(result)],log)
            while process.poll() is None:
                active,total=tree.counts(); peak=max(peak,active)
                assert active <= (6 if workers==2 else 2)
                if active > (3 if workers==2 else 1) and not extra:
                    class Pids(C.Structure):
                        _fields_=[('assigned',W.DWORD),('count',W.DWORD),('pids',C.c_size_t*16)]
                    pids=Pids()
                    tree._check(tree.api.QueryInformationJobObject(tree.handle,3,C.byref(pids),C.sizeof(pids),None))
                    api=tree.api
                    api.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; api.OpenProcess.restype=W.HANDLE
                    api.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
                    for pid in list(pids.pids)[:pids.count]:
                        handle=api.OpenProcess(0x1000,False,pid)
                        buf=C.create_unicode_buffer(4096); length=W.DWORD(4096)
                        if handle:
                            api.QueryFullProcessImageNameW(handle,0,buf,C.byref(length))
                            api.CloseHandle(handle)
                        process_images.append(buf.value)
                    python_count=sum(Path(p).name.lower()=='python.exe' for p in process_images)
                    assert python_count <= (3 if workers==2 else 1)
                    assert all(Path(p).name.lower() in ('python.exe','conhost.exe') for p in process_images)
                    extra=True
                if time.monotonic()-start>60:
                    raise TimeoutError(name)
                text=logpath.read_text(errors='replace')
                match=re.search(r'Worker PIDs: (\d+), (\d+)',text)
                if match and failure=='cancel':
                    tree.stop(); break
                if match and failure=='crash' and not killed:
                    api=C.WinDLL('kernel32',use_last_error=True)
                    api.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; api.OpenProcess.restype=W.HANDLE
                    api.TerminateProcess.argtypes=[W.HANDLE,W.UINT]
                    api.CloseHandle.argtypes=[W.HANDLE]
                    handle=api.OpenProcess(1,False,int(match[1]))
                    assert handle
                    try: assert api.TerminateProcess(handle,7)
                    finally: api.CloseHandle(handle)
                    killed=True
                time.sleep(.01)
            elapsed=time.monotonic()-start
            result_data=json.loads(result.read_text()) if result.exists() else None
            total=tree.counts()[1]
            tree.stop()
            assert tree.counts()[0]==0
        finally:
            tree.close()
            (dest/'scalar-working.npy').unlink(missing_ok=True)
    if failure:
        assert not result_data or not result_data['success'],(failure,result_data)
        if failure=='crash': assert killed
    else:
        assert process.returncode==0 and result_data['success'],logpath.read_text()
        # Windows may count a hidden conhost per console-subsystem executable
        # in job accounting; verify these identities above, not extra workers.
        assert total <= (6 if workers==2 else 2),(name,total)
    report[name]=dict(seconds=elapsed,peak_processes=peak,total_processes=total,
                      success=bool(result_data and result_data['success']),no_children_after=True,
                      observed_process_images=process_images)
    return result_data

if __name__=='__main__':
    # Tiny bootstrap before any full M33 parallel export.
    launch('tiny-bootstrap',source=tiny)
    launch('tiny-write-failure',source=tiny,failure='write')
    launch('M33-cancel',failure='cancel')
    launch('M33-crash',failure='crash')
    # Compare current serial and parallel outputs with the preserved exporter.
    baseline_dir=OUT/'baseline'; baseline_dir.mkdir(exist_ok=True)
    spec=importlib.util.spec_from_file_location('baseline_export',OUT.parent/'baseline/External_RenderImages.py')
    old=importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    start=time.monotonic()
    baseline=old.run(dict(version=1,operation='export',source=str(source),directory=str(baseline_dir),
                          settings=dict(low=.001,high=1.,log=True)))
    report['baseline_seconds']=time.monotonic()-start
    serial=launch('M33-serial',workers=1)
    parallel=launch('M33-parallel')
    encoded=scale_cube(data,.001,1.,True)
    count=0
    for projection,axis in [('XY',0),('XZ',1),('ZY',2)]:
        for i,path in enumerate(baseline['projections'][projection]):
            expected=np.flipud(np.take(encoded,i,axis=axis))
            for manifest in (baseline,serial,parallel):
                with Image.open(manifest['projections'][projection][i]) as im:
                    assert np.array_equal(np.asarray(im),expected),(projection,i)
            count+=1
    assert count==650
    report['exact_slices_all_three_exporters']=count
    (OUT/'checks.json').write_text(json.dumps(report,indent=2))
    print('PARALLEL_CHECKS_PASSED',json.dumps(report),flush=True)
