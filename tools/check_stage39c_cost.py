"""M33 production-path depth integration and bounded GPU-completion timings."""
import sys, time, statistics, json, traceback
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'tools'),str(REPO/'FRELLED 6')]
import check_stage39b as base
from check_stage39b import bpy,gpu,runtime,geometry,regions,Vector
from viewer import opaque_gpu
import gpu as device
pending=False
layout='occluding'
measurements=[]
original=gpu.composite


def composite(texture,window):
    global pending
    original(texture,window)
    if not pending:return
    pending=False
    ctx=bpy.context
    ob,_,_=gpu.eligible(ctx.scene)
    renderer=gpu._entries[gpu.entry_key(ctx,ob)]['renderer']
    width,height=texture.width,texture.height
    matrix=ctx.region_data.perspective_matrix @ ob.matrix_world
    samples=[]
    for repeat in range(5):
        for enabled in ((False,True) if repeat%2==0 else (True,False)):
            callback=opaque_gpu.prepare(ctx) if enabled else None
            renderer.offscreen(width,height,matrix,depth_pass=callback)
            with renderer.target[1].bind():renderer.target[1].read_color(0,0,1,1,4,0,'FLOAT')
            started=time.perf_counter()
            for _ in range(100):
                callback=opaque_gpu.prepare(ctx) if enabled else None
                renderer.offscreen(width,height,matrix,depth_pass=callback)
            with renderer.target[1].bind():renderer.target[1].read_color(0,0,1,1,4,0,'FLOAT')
            samples.append(dict(depth=enabled,ms=(time.perf_counter()-started)*1000/100))
    plain=statistics.median(s['ms'] for s in samples if not s['depth'])
    depth=statistics.median(s['ms'] for s in samples if s['depth'])
    measurements.append(dict(layout=layout,pixel_size=ctx.scene.render.preview_pixel_size,width=width,height=height,
        baseline_ms=plain,depth_ms=depth,extra_ms=depth-plain,percent=100*(depth/plain-1),samples=samples,
        backend=device.platform.backend_type_get(),device=device.platform.renderer_get()))
    print(json.dumps(measurements[-1]),flush=True)


def scenario():
    global pending,layout
    yield 1.
    runtime.setup()
    for fn in (runtime.tick,runtime.setup):
        if bpy.app.timers.is_registered(fn):bpy.app.timers.unregister(fn)
    scene=bpy.context.scene
    scene.eevee.taa_samples=scene.eevee.taa_render_samples=1
    base.area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D')
    view=base.area.spaces.active
    view.shading.type='MATERIAL';view.shading.use_scene_world=True
    view.show_object_viewport_mesh=True
    view.show_region_ui=view.show_region_toolbar=False
    view.overlay.show_overlays=False;view.show_gizmo=False
    runtime.frame_cube(scene,base.modes.manifest(scene)['shape'])
    view.region_3d.use_clip_planes=False
    view.region_3d.view_perspective='ORTHO'
    view.region_3d.view_rotation=Vector((.65,-1,.4)).to_track_quat('Z','Y')
    geometry.apply_projection(scene,'XY',True)
    cube=base.source(scene)
    bpy.context.view_layer.update()
    corners=[cube.matrix_world @ v.co for v in cube.data.vertices]
    centre=Vector(tuple((max(p[i] for p in corners)+min(p[i] for p in corners))/2 for i in range(3)))
    span=max(max(p[i] for p in corners)-min(p[i] for p in corners) for i in range(3))
    assert span>0, (cube.name,span)
    print('Cost fixture bounds:',cube.name,tuple(centre),span,flush=True)
    with bpy.context.temp_override(area=base.area,region=next(r for r in base.area.regions if r.type=='WINDOW')):
        for i in range(8):
            bpy.ops.mesh.primitive_cube_add(size=span*.1,location=centre+Vector(((i-3.5)*span*.1,0,0)))
            ob=bpy.context.object;ob['stage39_cost_box']=True;regions.set_colour(ob,(.8,.1,.1))
            for coll in list(ob.users_collection): coll.objects.unlink(ob)
            scene.collection.objects.link(ob)
            if view.local_view: ob.local_view_set(view,True)
    scene.frelled_encoding.renderer='EEVEE'
    bpy.context.view_layer.update()
    print('Fixture state:',view.shading.type,view.local_view,view.show_object_viewport_mesh,
          [(o.name,tuple(o.location),o.display_type,o.hide_render,len(o.data.vertices)) for o in scene.objects if o.get('stage39_cost_box')],flush=True)
    base.area.tag_redraw();yield 1.
    for o in scene.objects:
        if o.get('stage39_cost_box'):
            p=view.region_3d.perspective_matrix @ o.matrix_world @ Vector((0,0,0,1))
            print('BOX DIAGNOSTIC',o.name,tuple(o.matrix_world.translation),tuple(p/p.w),o.visible_get(viewport=view),
                  [(n.type,n.is_active_output if n.type=='OUTPUT_MATERIAL' else '') for n in o.active_material.node_tree.nodes],flush=True)
    base.captures('native-boxes')
    scene.frelled_encoding.renderer='GPU'
    yield from base.settle(scene)
    base.check('Eight test boxes are visible in the active view layer',
               sum(o.visible_get(viewport=view) for o in scene.objects if o.get('stage39_cost_box'))==8)
    base.check('Test boxes are outside cube projection collections and remain native surfaces',
               all(gpu.MARKER not in o and o.display_type!='BOUNDS' for o in scene.objects if o.get('stage39_cost_box')))
    base.check('Production renderer activates with opaque region geometry',base.active(scene))
    picture=base.captures('opaque-regions')
    base.check('Opaque region-material boxes are visible as red surfaces',
        int(((picture[:,:,0]>.3)&(picture[:,:,0]>picture[:,:,1]*1.5)&(picture[:,:,0]>picture[:,:,2]*1.5)).sum())>50)
    gpu.composite=composite
    for layout in ('occluding','behind'):
        if layout=='behind':
            for ob in scene.objects:
                if ob.get('stage39_cost_box'): ob.location -= Vector((.65,-1,.4)).normalized()*800
        for pixel in ('1','2'):
            scene.render.preview_pixel_size=pixel
            yield .3
            pending=True;base.area.tag_redraw()
            yield 1.
            base.check('Completed bounded depth timing '+layout+' pixel size '+pixel,not pending)
    gpu.composite=original
    state=opaque_gpu.context(bpy.context.window.as_pointer())
    before=state['builds']
    target=next(o for o in scene.objects if o.get('stage39_cost_box'))
    target.data.vertices[0].co.x+=2;target.data.update()
    yield .5;base.area.tag_redraw();yield .5
    base.check('Geometry edits invalidate and rebuild opaque batches',state['builds']>before)
    scene.frelled_encoding.renderer='EEVEE';yield .3
    base.check('Eevee restores native cube drawing',all(gpu.MARKER not in o for o in scene.objects))
    gpu.reset()
    base.check('Reset releases opaque GPU contexts',not opaque_gpu._contexts)
    (base.OUT/'timings.json').write_text(json.dumps(measurements,indent=2)+'\n')


bpy.ops.wm.open_mainfile(filepath=str(REPO.parent/'Beta Release Testing/G39/a7/p/temp/quit.blend'),use_scripts=True)
sequence=scenario()
def tick():
    try:return next(sequence)
    except StopIteration:base.finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();gpu.composite=original;base.finish(error);return None
bpy.app.timers.register(tick,first_interval=.5,persistent=True)
