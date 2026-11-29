"""VC1 full-resolution Direct GPU map cost, using unchanged production scalar pages.

Experiment-only shaders replace the shader on an isolated Renderer instance.
No registration, source edits, source FITS writes, or PNG generation occurs.
"""
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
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
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from viewer import gpu_clipping, lookup_transfer, slice_gpu, transfer, work_paths

OUT = work_paths.directory('map-shader')
CACHE = REPO.parent / 'User Stuff/Image Repository/AGESVC1_full_h3_p2_Subset__export__dd065c5c32f24df8b1907cc564c7408b'
BUNDLE = json.loads((CACHE / 'bundle.json').read_text())
MANIFEST = BUNDLE['result']
SETTINGS = MANIFEST['settings']
NZ, NY, NX = MANIFEST['shape']
checks, timings, preparations = [], [], []
resources = []


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def texture(data):
    data = np.ascontiguousarray(data, dtype=np.float32)
    result = gpu.types.GPUTexture((data.shape[1], data.shape[0]), format='R32F',
                                 data=gpu.types.Buffer('FLOAT', data.size, data.ravel()))
    result.filter_mode(False)
    return result


def shader(kind, shape):
    interface = gpu.types.GPUStageInterfaceInfo('map_probe_'+kind)
    interface.smooth('VEC2', 'uv')
    interface.flat('VEC2', 'origin')
    interface.smooth('VEC2', 'sky')
    info = gpu.types.GPUShaderCreateInfo()
    gpu_clipping.shader(info, interface)
    for location, type_, name in ((0, 'VEC3', 'position'), (1, 'VEC2', 'texCoord'), (2, 'VEC2', 'tileOrigin')):
        info.vertex_in(location, type_, name)
    info.vertex_out(interface)
    info.push_constant('MAT4', 'viewProjection')
    info.push_constant('VEC2', 'tileSize')
    info.push_constant('INT', 'diagnostic')
    info.sampler(0, 'FLOAT_2D', 'scalarMap')
    info.sampler(1, 'FLOAT_2D', 'transferMap')
    info.sampler(2, 'FLOAT_2D', 'noiseMap')
    if kind.startswith('affine'):
        info.sampler(3, 'FLOAT_2D', 'continuumMap')
    if not kind.endswith('math'):
        info.sampler(4, 'FLOAT_2D', 'decodeMap')
    info.fragment_out(0, 'VEC4', 'fragColor')
    info.vertex_source('''
    void main() {
      uv=texCoord; origin=tileOrigin; clipPosition=position;
      sky=position.xy/vec2(%s,%s);
      gl_Position=viewProjection*vec4(position,1.0);
    }''' % (float(shape[2]), float(shape[1])))
    low, high = SETTINGS['low'], SETTINGS['high']
    boost = abs(low)+1e-10 if low <= 0 else 0.
    start = low+boost
    span = transfer.log_span(SETTINGS)
    if kind.endswith('math'):
        decode = f'float flux=exp((s-1.0)*{span!r})*(1.0-exp(-s*{span!r}))/{-math.expm1(-span)!r}*{high-low!r}+{low!r};'
    else:
        decode = 'float flux=texelFetch(decodeMap,ivec2(index%256,index/256),0).r;'
    subtract = 'flux-=texture(continuumMap,sky).r;' if kind.startswith('affine') else ''
    info.fragment_source('''
    void main() {''' + gpu_clipping.FRAGMENT + '''
      ivec2 pixel=ivec2(origin+clamp(floor(uv*tileSize),vec2(0),tileSize-vec2(1)));
      float s=texelFetch(scalarMap,pixel,0).r;
      int index=int(floor(clamp(s,0.0,1.0)*65535.0+0.5));
    ''' + decode + subtract + f'''
      flux/=texture(noiseMap,sky).r;
      float corrected=clamp(log(max((flux+{boost!r})/{start!r},1.0))/{span!r},0.0,1.0);
      if(s<=0.0) corrected=0.0;
      index=int(floor(corrected*65535.0+0.5));
      fragColor=diagnostic==1 ? vec4(corrected,corrected,corrected,1.0) :
                texelFetch(transferMap,ivec2(index%256,index/256),0);
    }}''')
    return gpu.shader.create_from_info(info)


class ProbeRenderer(slice_gpu.Renderer):
    def draw(self, *args, **kwargs):
        if self.kind != 'baseline':
            self.shader.bind()
            self.shader.uniform_sampler('noiseMap', self.noise)
            if self.kind.startswith('affine'):
                self.shader.uniform_sampler('continuumMap', self.continuum)
            if not self.kind.endswith('math'):
                self.shader.uniform_sampler('decodeMap', self.decode)
        return super().draw(*args, **kwargs)

    def select(self, kind):
        self.kind = kind
        self.shader = self.shaders[kind]


def configure(renderer, shape, noise, continuum):
    renderer.kind = 'baseline'
    renderer.shaders = {'baseline': renderer.shader}
    for kind in ('divide_math', 'divide_lut', 'affine_lut', 'affine_math'):
        renderer.shaders[kind] = shader(kind, shape)
    renderer.noise, renderer.continuum = texture(noise), texture(continuum)
    scalar = np.arange(65536, dtype=np.float64)/65535
    decoded = SETTINGS['low'] + transfer.convert(scalar, SETTINGS, False)*(SETTINGS['high']-SETTINGS['low'])
    renderer.decode = texture(decoded.reshape(256, 256))
    renderer.transfer(lookup_transfer.table(dict(encoding=SETTINGS, alpha_range=(0.001, .015),
        colour_range=(.001, .015), alpha_log=False, colour_log=False, opacity=.08,
        clip=0., brightness=0., contrast=1., affect=False, scheme='viridis', tint=(1,1,1))))
    return renderer


def complete(renderer):
    with renderer.target[1].bind():
        renderer.target[1].read_color(0, 0, 1, 1, 4, 0, 'FLOAT')


def save(name, rgba):
    rgb = np.maximum(rgba[:, :, :3], 0)
    srgb = np.where(rgb <= .0031308, rgb*12.92, 1.055*rgb**(1/2.4)-.055)
    Image.fromarray(np.uint8(np.clip(srgb[::-1], 0, 1)*255+.5)).save(OUT/(name+'.png'))


def numerical():
    # Independent CPU reference, varying in both sky directions and with signed subtraction.
    for axis in ('XY', 'XZ', 'ZY'):
        shape = (7, 5, 9)
        n, h, w = {'XY': (7,5,9), 'XZ': (5,7,9), 'ZY': (9,7,5)}[axis]
        noise = .7+np.arange(45, dtype=np.float32).reshape(5,9)/60
        continuum = np.linspace(-.0003,.0003,45,dtype=np.float32).reshape(5,9)
        codes = np.linspace(0,65535,h*w).reshape(h,w).round().astype(np.float32)
        points = vertices(axis, n//2, shape)
        renderer = configure(ProbeRenderer([codes/65535], [points], [[(0,0),(1,0),(1,1),(0,1)]]), shape, noise, continuum)
        # Face-on matrix maps each quad exactly to the target, with no interpolation across voxels.
        matrix = face_matrix(axis, shape)
        yy, xx = np.indices((h,w))
        sx = xx if axis != 'ZY' else np.full_like(xx, n//2)
        sy = yy if axis == 'XY' else (np.full_like(yy,n//2) if axis == 'XZ' else xx)
        s = codes.astype(np.float64)/65535
        flux = SETTINGS['low']+transfer.convert(s,SETTINGS,False)*(SETTINGS['high']-SETTINGS['low'])
        for kind in ('divide_math','divide_lut','affine_lut','affine_math'):
            renderer.select(kind)
            actual = slice_gpu.pixels(renderer.offscreen(w,h,matrix,format='RGBA32F',diagnostic=1,blend='NONE'))[:,:,0]
            corrected = (flux-(continuum[sy,sx] if kind.startswith('affine') else 0))/noise[sy,sx]
            start=1e-10
            expected=np.clip(np.log(np.maximum((corrected+start)/start,1))/transfer.log_span(SETTINGS),0,1)
            expected[s<=0]=0
            check(axis+' '+kind+' agrees with CPU correction to 2e-6 encoded units', float(np.max(np.abs(actual-expected)))<2e-6)
        renderer.close()
    shape=(1,256,256)
    scalar=np.arange(65536,dtype=np.float32).reshape(256,256)/65535
    renderer=configure(ProbeRenderer([scalar],[vertices('XY',0,shape)],
        [[(0,0),(1,0),(1,1),(0,1)]]),shape,np.ones((256,256),np.float32),np.zeros((256,256),np.float32))
    renderer.select('baseline')
    reference=slice_gpu.pixels(renderer.offscreen(256,256,face_matrix('XY',shape),format='RGBA32F',blend='NONE'))
    for kind in ('divide_math','affine_math'):
        renderer.select(kind)
        actual=slice_gpu.pixels(renderer.offscreen(256,256,face_matrix('XY',shape),format='RGBA32F',diagnostic=1,blend='NONE'))[:,:,0]
        p_error=float(np.max(np.abs(actual-scalar)))
        check(kind+' neutral maps retain every PNG16 code within 2e-6 encoded units',p_error<2e-6)
        coloured=slice_gpu.pixels(renderer.offscreen(256,256,face_matrix('XY',shape),format='RGBA32F',blend='NONE'))
        check(kind+' neutral maps retain lookup colours and alpha',np.array_equal(coloured,reference))
    renderer.close()


def vertices(axis, index, shape):
    nz, ny, nx = shape
    i=index+.5
    if axis=='XY': return [(0,0,i),(nx,0,i),(nx,ny,i),(0,ny,i)]
    if axis=='XZ': return [(0,i,0),(nx,i,0),(nx,i,nz),(0,i,nz)]
    return [(i,0,0),(i,ny,0),(i,ny,nz),(i,0,nz)]


def face_matrix(axis, shape):
    nz,ny,nx=shape
    if axis=='XY': return Matrix(((2/nx,0,0,-1),(0,2/ny,0,-1),(0,0,0,0),(0,0,0,1)))
    if axis=='XZ': return Matrix(((2/nx,0,0,-1),(0,0,2/nz,-1),(0,0,0,0),(0,0,0,1)))
    return Matrix(((0,2/ny,0,-1),(0,0,2/nz,-1),(0,0,0,0),(0,0,0,1)))


def benchmark(axis):
    start=time.perf_counter()
    paths=sorted(CACHE.glob(axis+'_*.png'))
    scalars=[]
    digest=hashlib.sha256()
    for path in paths:
        digest.update(path.read_bytes())
        with Image.open(path) as image:
            scalars.append(np.asarray(image,dtype=np.float32)[::-1].copy()/65535)
    check(axis+' full-resolution slice count',len(paths)=={'XY':NZ,'XZ':NY,'ZY':NX}[axis])
    points=[vertices(axis,i,MANIFEST['shape']) for i in range(len(paths))]
    yy,xx=np.indices((NY,NX),dtype=np.float32)
    noise=.7+.6*(.5+.5*np.sin(xx*.037)*np.cos(yy*.061))
    continuum=.0003*np.sin(xx*.013)*np.cos(yy*.023)
    neutral=os.environ.get('FRELLED_MAP_PROBE_NEUTRAL')=='1'
    if neutral:noise.fill(1.);continuum.fill(0.)
    renderer=configure(ProbeRenderer(scalars,points,[[(0,0),(1,0),(1,1),(0,1)]]*len(paths)),MANIFEST['shape'],noise,continuum)
    if os.environ.get('FRELLED_MAP_PROBE_EXTRA'):
        renderer.shaders = {k:v for k,v in renderer.shaders.items() if k in ('baseline','divide_math','affine_math')}
    resources.append(renderer)
    del scalars
    gc.collect()
    preparations.append(dict(axis=axis,seconds=time.perf_counter()-start,png_sha256=digest.hexdigest(),
        slices=len(paths),scalar_bytes=renderer.scalar_bytes,pages=len(renderer.pages),
        map_bytes=noise.nbytes+continuum.nbytes,decode_bytes=65536*4))
    # Face view fills 85% of the target in both dimensions. Oblique view introduces
    # realistic depth/overdraw while keeping every physical plane and voxel.
    for view in os.environ.get('FRELLED_MAP_PROBE_VIEWS','face,oblique').split(','):
        face=face_matrix(axis,MANIFEST['shape'])
        if view=='face': matrix=Matrix.Diagonal((.85,.85,1,1)) @ face
        else:
            # Rotate normalized cube coordinates so thin spatial axes remain visible.
            model=Matrix.Diagonal((2/NX,2/NY,2/NZ,1)) @ Matrix.Translation((-NX/2,-NY/2,-NZ/2))
            rotation=Vector({'XY':(.3,-.25,1),'XZ':(.3,1,.25),'ZY':(1,.3,.25)}[axis]).to_track_quat('Z','Y').to_matrix().to_4x4().inverted()
            matrix=Matrix.Diagonal((.6,.6,.4,1)) @ rotation @ model
        for pixel in map(int,os.environ.get('FRELLED_MAP_PROBE_PIXELS','1,2').split(',')):
            width,height=1200//pixel,800//pixel
            # Warm compilation, allocation and actual drawing before timing.
            for kind in renderer.shaders:
                renderer.select(kind)
                for _ in range(3): renderer.offscreen(width,height,matrix)
                complete(renderer)
            samples=[]
            kinds=list(renderer.shaders)
            # Alternating blocks reduce bias from order and GPU clock drift.
            for repeat in range(7):
                order=kinds if repeat%2==0 else list(reversed(kinds))
                for kind in order:
                    renderer.select(kind)
                    complete(renderer)
                    begun=time.perf_counter()
                    for _ in range(12): renderer.offscreen(width,height,matrix)
                    complete(renderer)
                    samples.append(dict(repeat=repeat,kind=kind,ms=(time.perf_counter()-begun)*1000/12))
            medians={kind:statistics.median(s['ms'] for s in samples if s['kind']==kind) for kind in kinds}
            result=dict(axis=axis,view=view,pixel_size=pixel,width=width,height=height,neutral=neutral,medians_ms=medians,
                        extra_percent={kind:100*(ms/medians['baseline']-1) for kind,ms in medians.items()},samples=samples)
            timings.append(result)
            print('TIMING',json.dumps({k:v for k,v in result.items() if k!='samples'}),flush=True)
            if view=='face' and pixel==2:
                images={}
                divide='divide_math' if os.environ.get('FRELLED_MAP_PROBE_EXTRA') else 'divide_lut'
                affine='affine_math' if os.environ.get('FRELLED_MAP_PROBE_EXTRA') else 'affine_lut'
                for kind in ('baseline',divide,affine):
                    renderer.select(kind)
                    images[kind]=slice_gpu.pixels(renderer.offscreen(width,height,matrix))
                    save(axis+'-'+kind,images[kind])
                if neutral:
                    check(axis+' neutral correction retains composite exactly',
                          np.array_equal(images['baseline'],images[divide]) and np.array_equal(images['baseline'],images[affine]))
                else:
                    check(axis+' nonuniform division visibly changes composite',float(np.max(np.abs(images['baseline']-images[divide])))>.001)
                    check(axis+' subtraction visibly changes composite',float(np.max(np.abs(images[divide]-images[affine])))>.001)
            (OUT/'partial.json').write_text(json.dumps(dict(timings=timings,preparations=preparations),indent=2)+'\n')
    renderer.close()
    renderer.shaders.clear()
    renderer.noise=renderer.continuum=renderer.decode=None
    resources.remove(renderer)
    del renderer
    gc.collect()


def main():
    from pathlib import Path
    check('Isolated configuration directory',Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve())
    bpy.context.preferences.use_preferences_save=False
    check('PNG16 logarithmic VC1 fixture',MANIFEST['storage']=='PNG16' and SETTINGS['log'] and SETTINGS['low']==0)
    numerical()
    yield .1
    for axis in os.environ.get('FRELLED_MAP_PROBE_AXES','XY,XZ,ZY').split(','):
        print('PREPARING',axis,flush=True)
        benchmark(axis)
        yield .1


sequence=main()
def tick():
    error=None
    try: return next(sequence)
    except StopIteration: pass
    except BaseException:
        error=traceback.format_exc()
        traceback.print_exc()
    for renderer in resources: renderer.close()
    report=dict(passed=error is None,error=error,checks=checks,timings=timings,preparations=preparations,
        shape=MANIFEST['shape'],encoding=SETTINGS,source=str(CACHE),
        backend=gpu.platform.backend_type_get(),device=gpu.platform.renderer_get(),
        blender=bpy.app.version_string,method='Warm alternating 7 blocks of 12 passes, one-pixel completion read at block boundaries; accumulation only, not presented FPS')
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('FINISHED',report['passed'],flush=True)
    bpy.ops.wm.quit_blender()
    return None

if __name__ == '__main__':
    bpy.app.timers.register(tick,first_interval=1.)
