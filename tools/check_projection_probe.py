"""Independent ray/reduction oracle and native GPU captures for the demo only."""
import json
from pathlib import Path
import sys
import time
import traceback

sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image,ImageDraw

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'FRELLED 6'),str(REPO/'tools')]
from viewer import work_paths
import projection_probe as probe

OUT=work_paths.directory('M33-projection')
checks=[]
records=[]
handle=None
done=False


def check(label, condition):
    if not condition: raise AssertionError(label)
    checks.append(label)
    print('PASS',label,flush=True)


def inverse_for(shape,direction):
    # Avoid rays lying exactly on voxel faces: nearest-neighbour sampling is
    # discontinuous there and CPU/GPU rounding may choose either neighbour.
    centre=Vector(tuple(n/2+d for n,d in zip(reversed(shape),(.1234,.0713,.0391))))
    forward=Vector(direction).normalized()
    up=Vector((0,1,0)) if abs(forward.y)<.9 else Vector((0,0,1))
    right=forward.cross(up).normalized(); up=right.cross(forward).normalized()
    scale=max(shape)*.65; depth=max(shape)*2
    return Matrix(((right.x*scale,up.x*scale,forward.x*depth,centre.x),
                   (right.y*scale,up.y*scale,forward.y*depth,centre.y),
                   (right.z*scale,up.z*scale,forward.z*depth,centre.z),(0,0,0,1)))


def oracle(decoded,valid,inverse,width,height,stride,cutoff=None,stop_depth=None):
    matrix=np.asarray(inverse,dtype=np.float64)
    size=np.array(decoded.shape[::-1],dtype=np.float64)
    rays=[]
    for y in range(height):
        for x in range(width):
            ndc=np.array([(x+.5)/width*2-1,(y+.5)/height*2-1,-1,1])
            a=matrix@ndc; ndc[2]=1; b=matrix@ndc
            origin=a[:3]/a[3]; ray=b[:3]/b[3]-origin
            enter,leave=0.,1.
            if stop_depth is not None:
                depth=stop_depth if np.isscalar(stop_depth) else stop_depth[y,x]
                ndc[2]=depth*2-1; surface=matrix@ndc
                stop=surface[:3]/surface[3]
                leave=min(leave,float(np.dot(stop-origin,ray)/np.dot(ray,ray)))
            for axis in range(3):
                if abs(ray[axis])<1e-8:
                    if not 0<=origin[axis]<size[axis]: leave=-1
                else:
                    t=sorted([-origin[axis]/ray[axis],(size[axis]-origin[axis])/ray[axis]])
                    enter=max(enter,t[0]); leave=min(leave,t[1])
            values=[]
            if enter<leave:
                axis=int(np.argmax(np.abs(ray)))
                first,last=sorted([origin[axis]+enter*ray[axis],origin[axis]+leave*ray[axis]])
                # Enumerate physical planes independently, rather than calculating
                # the shader's integer start/end indices.
                for plane in np.arange(0,int(size[axis]),stride)+.5:
                    if plane<first-1e-6 or plane>last+1e-6: continue
                    position=origin+ray*((plane-origin[axis])/ray[axis])
                    t=(plane-origin[axis])/ray[axis]
                    if t<enter or t>=leave: continue
                    if np.any(position<0) or np.any(position>=size): continue
                    index=tuple(np.floor(position).astype(int)[::-1])
                    if valid[index] and (cutoff is None or decoded[index]>=cutoff):
                        values.append(decoded[index])
            rays.append(np.array(values,dtype=np.float64))
    return rays


def read(target):
    return np.array(target.texture_color.read(),dtype=np.float32).reshape(target.height,target.width,4)


def compare(r,decoded,valid,label,inverse,stride=1,cutoff=None,width=13,height=11,depth_texture=None,stop_depth=None):
    rays=oracle(decoded,valid,inverse,width,height,stride,cutoff,stop_depth)
    reducers={'MAXIMUM':np.max,'MINIMUM':np.min,'SUM':np.sum,'MEAN':np.mean,'MEDIAN':np.median}
    for mode,reducer in reducers.items():
        actual=read(r.offscreen(width,height,inverse,mode,stride=stride,cutoff=cutoff,diagnostic=True,depth_texture=depth_texture)).reshape(-1,4)
        expected=np.array([reducer(values) if len(values) else 0 for values in rays])
        counts=np.array([len(values) for values in rays])
        check(label+' '+mode+' valid counts',np.array_equal(actual[:,1],counts))
        good=counts>0
        mismatch=good & ~np.isclose(actual[:,0],expected,rtol=3e-5,atol=2e-5)
        if mismatch.any():
            print('MISMATCH',label,mode,[(int(k),float(actual[k,0]),float(expected[k]),rays[k].tolist()) for k in np.flatnonzero(mismatch)[:5]],flush=True)
        check(label+' '+mode+' decoded reduction',np.allclose(actual[good,0],expected[good],rtol=3e-5,atol=2e-5))
        check(label+' '+mode+' empty rays',np.all(actual[~good,0]==0))
        records.append(dict(case=label,mode=mode,maximum_error=float(np.max(np.abs(actual[:,0]-expected))),rays=len(rays)))


def run():
    global done
    if done: return
    done=True
    try:
        rng=np.random.default_rng(501)
        values=rng.uniform(-3,7,size=(7,5,6)).astype(np.float32)
        values[:,0,0]=np.nan; values[0,1,1]=np.inf; values[1,1,1]=-np.inf
        values[:,2,2]=-np.arange(1,8,dtype=np.float32)
        values[:,3,3]=0
        values[2:,4,4]=np.nan  # even valid count, two distinct central values
        codes,valid,encoding=probe.encode(values)
        decoded=probe.decode(codes,encoding)
        r=probe.Renderer(codes,valid,encoding)
        for name,direction in [('Z',(0,0,1)),('minus-Z',(0,0,-1)),('X',(1,0,0)),('Y',(0,1,0)),('oblique',(.37,.52,1))]:
            compare(r,decoded,valid,name,inverse_for(values.shape,direction))
        compare(r,decoded,valid,'sparse-2',inverse_for(values.shape,(.37,.52,1)),stride=2)
        compare(r,decoded,valid,'sparse-4-cutoff',inverse_for(values.shape,(.37,.52,1)),stride=4,cutoff=1.)
        # Hit exactly every XY column, including zero, all-invalid, negative-only
        # and even sample count columns. Other grids above include misses too.
        nz,ny,nx=values.shape
        exact=Matrix(((nx/2,0,0,nx/2),(0,ny/2,0,ny/2),(0,0,nz,nz/2),(0,0,0,1)))
        compare(r,decoded,valid,'special-columns',exact,width=nx,height=ny)
        empty=probe.Renderer(codes,np.zeros_like(valid),encoding)
        compare(empty,decoded,np.zeros_like(valid),'all-invalid',exact,width=nx,height=ny)
        empty.close_target()
        # Accumulation is checked independently on a single front-to-back ray.
        line=np.array([-2.,0.,.1,.4,.7,np.nan,1.],np.float32).reshape(7,1,1)
        lc,lv,le=probe.encode(line); ld=probe.decode(lc,le)
        lr=probe.Renderer(lc,lv,le)
        matrix=Matrix(((1,0,0,.5),(0,1,0,.5),(0,0,7,3.5),(0,0,0,1)))
        rgb=alpha=0.
        for value in ld[lv]:
            q=float(np.clip(value,0,1)); a=q*.2
            rgb+=(1-alpha)*a*q; alpha+=(1-alpha)*a
        expected=rgb*12.92 if rgb<=.0031308 else 1.055*rgb**(1/2.4)-.055
        actual=read(lr.offscreen(1,1,matrix,'ACCUMULATION',limits=(0,1),opacity=.2))[0,0,0]
        check('Accumulation independent signed/invalid reference',abs(actual-expected)<2e-6)
        lr.close_target(); r.close_target()
        # A non-affine inverse exercises perspective ray construction too.
        perspective=inverse_for(values.shape,(.37,.52,1))
        perspective[3][2]=.15
        r=probe.Renderer(codes,valid,encoding)
        compare(r,decoded,valid,'perspective',perspective)
        r.close_target()

        codes,valid,encoding=probe.unpack(); decoded=probe.decode(codes,encoding)
        r=probe.Renderer(codes,valid,encoding)
        for name,direction in [('M33-sky',(0,0,1)),('M33-oblique',(.37,.52,1)),('M33-opposite',(-.37,-.52,-1))]:
            compare(r,decoded,valid,name,inverse_for(codes.shape,direction),width=17,height=13)
        compare(r,decoded,valid,'M33-sparse-cutoff',inverse_for(codes.shape,(.37,.52,1)),stride=4,cutoff=.005,width=17,height=13)
        # Six comparable images from each of two actual viewport orientations.
        p=bpy.context.scene.projection_settings
        scene=bpy.context.scene
        ranges=json.loads(scene['projection_ranges'])
        model=probe.model_matrix(codes.shape)
        timings=[]
        for view in ('SKY','OBLIQUE'):
            bpy.ops.projection_probe.view(direction=view)
            rv=bpy.context.space_data.region_3d
            # Use explicit projection/aspect for stable scientific comparison captures.
            rotation=rv.view_rotation.to_matrix().to_4x4()
            camera=Matrix.Translation(Vector((0,0,0))) @ rotation
            view_matrix=camera.inverted()
            projection=Matrix.Diagonal((1/260,1/215,-1/2000,1))
            inverse=(projection @ view_matrix @ model).inverted()
            sheet=Image.new('RGB',(3*400,2*350),(24,24,24))
            for i,mode in enumerate(probe.MODES):
                start=time.perf_counter()
                image=read(r.offscreen(400,326,inverse,mode,limits=ranges[mode],colour=1))
                elapsed=time.perf_counter()-start
                timings.append(dict(view=view,mode=mode,seconds=elapsed,pixels=[400,326]))
                rgb=np.uint8(np.clip(image[::-1,:,:3],0,1)*255+.5)
                capture=Image.fromarray(rgb)
                capture.save(OUT/(view.lower()+'-'+mode.lower()+'.png'))
                x,y=i%3*400,i//3*350
                sheet.paste(capture,(x,y+24))
                ImageDraw.Draw(sheet).text((x+8,y+5),probe.LABELS[i]+' '+str(ranges[mode]),fill='white')
            sheet.save(OUT/(view.lower()+'-comparison.png'))
        check('M33 embedded validity retains invalid samples',int((~valid).sum())==846080)
        check('Selectable reference object retained',bpy.data.objects.get('M33 bounds (X, spectral, Y)') is not None)
        check('Normal preference autosave disabled',not bpy.context.preferences.use_preferences_save)
        r.close_target()
        # Exercise the actual saved-file controls, including per-mode contrast.
        p.mode='SUM'; p.low=-.25; p.high=9.
        p.mode='MINIMUM'; p.mode='SUM'
        check('Mode switches retain their own contrast',p.low==-.25 and p.high==9.)
        p.mode='MAXIMUM'
        check('Maximum retains initial contrast',p.low==0 and p.high==1.5)
        for mode in probe.MODES:
            p.mode=mode
            probe.renderer().offscreen(64,48,inverse,mode,limits=(p.low,p.high),colour=int(p.colour))
        check('All six modes selectable in saved UI',p.mode=='MINIMUM')
        p.mode='MAXIMUM'
        p.use_cutoff=True; p.cutoff=.02; p.stride='4'; p.pixels='4'
        probe.renderer().offscreen(64,48,inverse,p.mode,stride=4,cutoff=.02)
        check('Saved UI accepts cutoff and sparse settings',p.use_cutoff and p.stride=='4')
        p.use_cutoff=False; p.stride='1'; p.pixels='2'
        result=bpy.ops.projection_probe.fit()
        check('Fit contrast works in saved UI',result=={'FINISHED'} and p.high>p.low)
        p.low=0.; p.high=1.5
        box=bpy.data.objects['M33 bounds (X, spectral, Y)']
        box.select_set(True); bpy.context.view_layer.objects.active=box
        # Restore the intended initial view before taking a native screenshot.
        bpy.ops.projection_probe.view(direction='OBLIQUE')
        (OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks,comparisons=records,timings=timings),indent=2),encoding='utf-8')
        print('PROJECTION_CHECKS '+str(len(checks)),flush=True)
        bpy.app.timers.register(finish,first_interval=2.)
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        traceback.print_exc()
        bpy.app.timers.register(quit_failed,first_interval=.5)


def finish():
    global handle
    module=bpy.app.driver_namespace[probe.KEY]['module']
    check('Viewport draw has no runtime error',not module['_error'])
    bpy.ops.screen.screenshot(filepath=str(OUT/'viewport.png'))
    # Teardown/re-registration runs after screenshots so the normal opening UI
    # remains available for inspection. Keep GPU classes in their owning module.
    module['cleanup']()
    check('Probe teardown removes draw handler',module['_handle'] is None and not hasattr(bpy.types.Scene,'projection_settings'))
    module['start']()
    check('Probe restarts in same Blender session',hasattr(bpy.types.Scene,'projection_settings'))
    bpy.context.preferences.filepaths.save_version=0
    from viewer.saving import save_project
    check('Demo copy saves through project save route',save_project(str(OUT/'reopen-check.blend'),copy=True,show_save_modified_images_dialog=False)=={'FINISHED'})
    report=json.loads((OUT/'checks.json').read_text(encoding='utf-8'))
    report.update(passed=len(checks),checks=checks)
    (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW'); handle=None
    if probe._renderer: probe._renderer.close_target()
    probe._renderer=None
    module['cleanup']()
    bpy.ops.wm.quit_blender()


def quit_failed():
    bpy.ops.wm.quit_blender()


def draw_once():
    run()


if __name__=='__main__':
    if '--reopen' in sys.argv:
        import hashlib
        scene=bpy.context.scene
        check('Saved copy starts embedded controller',probe.KEY in bpy.app.driver_namespace)
        check('Saved projection restored',scene.projection_settings.mode=='MAXIMUM')
        check('Saved contrast restored',scene.projection_settings.low==0 and scene.projection_settings.high==1.5)
        check('Saved opaque occlusion enabled',scene.projection_settings.occlusion)
        check('Saved 3D cursor visible',all(a.spaces.active.overlay.show_cursor for a in bpy.context.screen.areas if a.type=='VIEW_3D'))
        check('Saved four reference meshes retained',len(bpy.data.collections['Occlusion examples (Sky view order)'].objects)==4)
        codes,valid,encoding=probe.unpack()
        check('Saved cube and validity reopen',codes.shape==(80,270,300) and int(valid.sum())==5633920)
        check('Embedded controller matches authoritative source',bpy.data.texts['projection_probe.py'].as_string()==Path(probe.__file__).read_text(encoding='utf-8'))
        source=REPO.parent/'User Stuff/FITS Files/M33.fits'
        check('Input FITS unchanged',hashlib.sha256(source.read_bytes()).hexdigest()==scene['source_sha256'])
        (OUT/'reopen.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2),encoding='utf-8')
    else:
        handle=bpy.types.SpaceView3D.draw_handler_add(draw_once,(),'WINDOW','POST_PIXEL')
