"""Paired production Maximum timing on the retained full-resolution VC1 PNG cache."""
import ast
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode = True
import bpy
import gpu
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'tools'))
from viewer import geometry, lookup_transfer, projection_gpu, slice_gpu, transfer, work_paths

OUT = work_paths.directory('intensity-cost')
CACHE = REPO.parent/'User Stuff/Image Repository/AGESVC1_full_h3_p2_Subset__export__dd065c5c32f24df8b1907cc564c7408b'
report = dict(records=[], checks=[])


def texture(data):
    values = np.asarray(data, np.float32).reshape(1, 6, 4)
    return gpu.types.GPUTexture((6, 1), format='RGBA32F', data=gpu.types.Buffer('FLOAT', values.size, values.ravel()))


def fence(renderer):
    with renderer.target[1].bind():
        renderer.target[1].read_color(0, 0, 1, 1, 4, 0, 'FLOAT')


def boundary_reference(samples, matrix, settings, width, height, mask, baseline, candidate):
    # Independently bound nearest-pixel ambiguity within .001 source pixel.
    # Only pixels whose displayed output differs need this additional oracle.
    y,x=np.nonzero(mask)
    if not len(x):return 0
    inverse=np.linalg.inv(np.asarray(matrix,np.float64))
    ndc=np.stack(((x+.5)/width*2-1,(y+.5)/height*2-1,x*0-1,x*0+1),axis=-1)
    a=ndc@inverse.T;ndc[:,2]=1;b=ndc@inverse.T
    origin=a[:,:3]/a[:,3:];ray=b[:,:3]/b[:,3:]-origin
    lower=np.full(len(x),-1.);upper=lower.copy()
    for i, sample in enumerate(samples):
        t=(i+.5-origin[:,2])/ray[:,2]
        point=origin+ray*t[:,None]
        possibilities=[]
        for dx,dy in ((-.001,-.001),(-.001,.001),(.001,-.001),(.001,.001)):
            xx=np.floor(point[:,0]+dx).astype(int);yy=np.floor(point[:,1]+dy).astype(int)
            valid=(t>=0)&(t<1)&(xx>=0)&(xx<sample.shape[1])&(yy>=0)&(yy<sample.shape[0])
            scalar=sample[np.clip(yy,0,sample.shape[0]-1),np.clip(xx,0,sample.shape[1]-1)]
            possibilities.append(np.where(valid,scalar,-1))
        lower=np.maximum(lower,np.min(possibilities,axis=0));upper=np.maximum(upper,np.max(possibilities,axis=0))
    def decoded(s):
        result=settings['low']+transfer.convert(s,settings,False)*(settings['high']-settings['low'])
        return np.where(s>=0,result,0.)
    low,high=decoded(lower),decoded(upper)
    for renderer,raster in ((baseline,False),(candidate,True)):
        raw=np.array(renderer.offscreen(width,height,matrix,format='RGBA32F',diagnostic=2 if raster else 1,raster=raster).read()).reshape(height,width,4)
        actual=raw[y,x,0]
        tolerance=1e-8+np.maximum(np.abs(low),np.abs(high))*3e-5
        assert np.all((actual>=low-tolerance)&(actual<=high+tolerance)), float(np.max(np.maximum(low-actual,actual-high)))
    return int(np.count_nonzero(lower!=upper))


def measure():
    bundle = json.loads((CACHE/'bundle.json').read_text())['result']
    settings = bundle['settings']
    nz, ny, nx = bundle['shape']
    paths = sorted(CACHE.glob('XY_*.png'))
    assert len(paths) == nz
    samples = []
    for path in paths:
        with Image.open(path) as image:
            samples.append(np.asarray(image, np.float32)[::-1].copy()/65535)
    points = [[(0, 0, i+.5), (nx, 0, i+.5), (nx, ny, i+.5), (0, ny, i+.5)] for i in range(nz)]
    report.update(shape=bundle['shape'], cache=str(CACHE), log=settings['log'],
                  hardware=gpu.platform.renderer_get(), backend=gpu.platform.backend_type_get(),
                  method='Seven alternating blocks of three completed draws after warmup. One-pixel completion reads. Excludes upload, native scene drawing and composition. No opaque meshes.')
    # Read the accepted production shader directly from its immutable checkpoint.
    source = subprocess.check_output(['git', 'show', '7109d99:FRELLED 6/viewer/projection_gpu.py'], cwd=REPO, text=True)
    old = next(ast.literal_eval(n.value) for n in ast.parse(source).body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'FRAGMENT' for t in n.targets))
    old = old.replace('void main() {', 'void main() { if(depthScale<0.0){fragColor=vec4(0);return;}')
    current = projection_gpu.FRAGMENT
    projection_gpu.FRAGMENT = old
    baseline = projection_gpu.Renderer(samples, points, settings)
    projection_gpu.FRAGMENT = current
    candidate = projection_gpu.Renderer(samples, points, settings)
    low, high = transfer.coordinates(settings, .001, .015)
    parameters = [low, high, low, high, .08, 0, 1, .5, 1, 1, 1, 0, 0, 0, 0, 0, *([0]*8)]
    for renderer in (baseline, candidate):
        renderer.parameters = texture(parameters)
        renderer.lookup = renderer.parameters
    standard = slice_gpu.Renderer(samples, points, [geometry.UVS]*nz)
    standard.transfer(lookup_transfer.table(dict(encoding=settings, alpha_range=(.001, .015), colour_range=(.001, .015),
        alpha_log=False, colour_log=False, opacity=.08, clip=0., brightness=0., contrast=1., affect=False, scheme='GREY', tint=(1, 1, 1))))
    model = Matrix.Diagonal((2/nx, 2/ny, 2/nz, 1))@Matrix.Translation((-nx/2, -ny/2, -nz/2))
    for view, direction in [('face', (0, 0, 1)), ('oblique', (.3, -.25, 1))]:
        rotation = Vector(direction).to_track_quat('Z', 'Y').to_matrix().to_4x4().inverted()
        matrix = Matrix.Diagonal((.853173, .851279, .4, 1))@rotation@model
        for width, height in ((600, 400), (1200, 800)):
            renderers = [('before', baseline), ('after', candidate), ('standard', standard)]
            def draw(renderer):
                return renderer.offscreen(width,height,matrix,**({'raster':False} if renderer is baseline else {}))
            for _, renderer in renderers:
                for _ in range(3):
                    draw(renderer)
                fence(renderer)
            a = np.array(draw(baseline).read())
            b = np.array(draw(candidate).read())
            mask=np.any(~np.isclose(a,b,atol=2e-6,rtol=2e-5),axis=-1).reshape(height,width)
            differences = int(np.count_nonzero(mask))
            print('RASTER_DIFFERENCES',view,width,differences,float(np.max(np.abs(a-b))),flush=True)
            ambiguous=boundary_reference(samples,matrix,settings,width,height,mask,baseline,candidate)
            report['checks'].append(f'{view} {width} differences bounded by independent nearest-pixel oracle')
            samples_ms = {name: [] for name, _ in renderers}
            for repeat in range(7):
                for name, renderer in (renderers if repeat%2 == 0 else list(reversed(renderers))):
                    start = time.perf_counter()
                    for _ in range(3):
                        draw(renderer)
                    fence(renderer)
                    samples_ms[name].append((time.perf_counter()-start)*1000/3)
            record = dict(view=view, pixels=[width, height], samples_ms=samples_ms,
                          differing_pixels=differences,maximum_colour_error=float(np.max(np.abs(a-b))),
                          independently_ambiguous_pixels=ambiguous,
                          median_ms={name: statistics.median(values) for name, values in samples_ms.items()})
            report['records'].append(record)
            print('TIMING', json.dumps(record), flush=True)
            (OUT/'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    for renderer in (baseline, candidate, standard):
        renderer.close()
    print('INTENSITY_COST_DONE', flush=True)


def run():
    try:
        measure()
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
    bpy.ops.wm.quit_blender()


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    bpy.app.timers.register(run, first_interval=1.)
