"""Production M33 numerical and visible Stage 39A experiment, inside native Blender."""
import hashlib
import json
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
from PIL import Image
from mathutils import Matrix, Vector

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / 'FRELLED 6'), str(REPO / 'tools')]
from viewer import geometry, jobs, lookup_transfer, modes, runtime, spectral, work_paths
from stage39a_renderer import Renderer, layout, pack, pixels, production_slices

OUT = work_paths.directory('stage39a')
checks, comparisons, timings, native, resources = [], [], [], [], []
renderer = None
handle = None
method = 'eevee'
draw_error = None
compositor = quad = None
group = None
view = None
SOURCE = REPO.parent / 'User Stuff/FITS Files/M33.fits'
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()

# Declared before capturing: linear RGB, black background. Separate signal/faint
# masks prevent the empty viewport dominating the metric. Edges are retained.
TOLERANCE = dict(whole=.003, signal=.008, faint=.003)


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def save_linear(name, data):
    rgb = np.maximum(data[:, :, :3], 0)
    srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1/2.4) - .055)
    Image.fromarray(np.uint8(np.clip(srgb[::-1], 0, 1) * 255 + .5)).save(OUT / (name+'.png'))


def compare(label, a, b):
    delta = np.abs(a[:, :, :3]-b[:, :, :3])
    level = np.maximum(a[:, :, :3].max(axis=2), b[:, :, :3].max(axis=2))
    signal, faint = level > .01, (level > .002) & (level < .08)
    result = dict(label=label, whole=float(delta.mean()), maximum=float(delta.max()),
                  signal=float(delta[signal].mean()) if signal.any() else 0,
                  faint=float(delta[faint].mean()) if faint.any() else 0,
                  signal_pixels=int(signal.sum()), faint_pixels=int(faint.sum()))
    result['within_tolerance'] = all(result[k] <= value for k, value in TOLERANCE.items())
    comparisons.append(result)
    return result


def table_pixels():
    image = group.nodes['Transfer lookup'].image
    data = np.empty(256*256*4, dtype=np.float32)
    image.pixels.foreach_get(data)
    return data.reshape(256, 256, 4)


def isolate_cube(scene):
    for ob in scene.objects:
        if not (ob.type=='MESH' and ob.get('frelled_owner')==scene['frelled_dataset']
                and ob.data.get('frelled_coordinates')==3):
            ob.hide_set(True,view_layer=scene.view_layers[0])


def numerical():
    # Every PNG16 code, via GPU scalar fetch and lookup, compared independently
    # with its indexed CPU table. The NONE blend exposes RGB and alpha directly.
    scalars = [np.arange(65536, dtype=np.float32).reshape(256, 256)/65535]
    points = [[(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)]]
    uvs = [[(0,0),(1,0),(1,1),(0,1)]]
    test = Renderer(scalars, points, uvs)
    values = table_pixels()
    test.transfer(values)
    identity = Matrix.Identity(4)
    raw = pixels(test.offscreen(256, 256, identity, format='RGBA32F', diagnostic=1, blend='NONE'))
    check('Every PNG16 scalar reconstructed exactly on GPU', np.array_equal(raw[:, :, 0], scalars[0]))
    mapped = pixels(test.offscreen(256, 256, identity, format='RGBA32F', blend='NONE'))
    check('All 65536 lookup RGBA entries match GPU output exactly', np.array_equal(mapped, values))
    check('PNG8 subset maps to the same exact table entries',
          np.array_equal(mapped.reshape(-1,4)[::257], values.reshape(-1,4)[::257]))
    test.close()
    # A sparse physical-index fixture read through the same production adapter.
    mesh=bpy.data.meshes.new('Stage39A sparse fixture')
    indices=(0,3,8)
    mesh.from_pydata([p for i in indices for p in geometry.vertices('XY',i,(9,2,3))],[],
                     [(4*i,4*i+1,4*i+2,4*i+3) for i in range(3)])
    uv=mesh.uv_layers.new(name='SliceUV')
    uv.data.foreach_set('uv',np.tile((0,0,1,0,1,1,0,1),3).astype(np.float32))
    ob=bpy.data.objects.new('Stage39A sparse fixture',mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.scale=(1,2.5,1);ob.location=(2,-1,7)
    fixtures=[]
    for face,i in enumerate(indices):
        im=bpy.data.images.new('Stage39A scalar',width=3,height=2,float_buffer=True)
        data=np.zeros((2,3,4),np.float32);data[:,:,0]=(np.arange(6).reshape(2,3)+i*6)/65535
        im.pixels.foreach_set(data.ravel());im.update();im.pack()
        material=bpy.data.materials.new('Stage39A scalar');material.use_nodes=True
        material.node_tree.nodes.new('ShaderNodeTexImage').image=im
        mesh.materials.append(material);mesh.polygons[face].material_index=face
        fixtures.append((im,material,data[:,:,0].copy()))
    bpy.context.view_layer.update()
    scalar,points,_=production_slices(ob)
    check('Sparse physical positions and object transforms preserved',
          np.allclose(np.asarray(points)[:,0,:],[(2,i*2.5-1,7) for i in indices]))
    check('Packed sparse images sampled without external FITS',
          all(np.array_equal(a,b[2]) for a,b in zip(scalar,fixtures)))
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(mesh)
    for im,material,_ in fixtures:
        bpy.data.materials.remove(material);bpy.data.images.remove(im)
    # Seven asymmetric 3x2 tiles with a forced 6-pixel scalar-page cap need two pages.
    # Each occupies an exact 3x2 patch of the output, testing edges and orientation.
    scalars = [(np.arange(6, dtype=np.float32).reshape(2,3)+10*i)/100 for i in range(7)]
    points = [[(-1+2*i/7,-1,0),(-1+2*(i+1)/7,-1,0),
               (-1+2*(i+1)/7,1,0),(-1+2*i/7,1,0)] for i in range(7)]
    test = Renderer(scalars, points, uvs*7, limit=6)
    test.transfer(values)
    actual = pixels(test.offscreen(21, 2, identity, format='RGBA32F', diagnostic=1, blend='NONE'))
    check('Asymmetric tiles preserve row order and page boundaries',
          len(test.pages)==2 and np.array_equal(actual[:,:,0], np.concatenate(scalars, axis=1)))
    # Overlapping layers across those same page boundaries, checked against an
    # independent back-to-front alpha composite for both drawing orders.
    test.close()
    scalars = [np.full((2,3), i/6, np.float32) for i in range(7)]
    points = [[(-1,-1,i*.01),(1,-1,i*.01),(1,1,i*.01),(-1,1,i*.01)] for i in range(7)]
    test = Renderer(scalars, points, uvs*7, limit=6)
    custom = np.zeros((65536,4), dtype=np.float32)
    s = np.arange(65536)/65535
    custom[:,:3] = np.column_stack((s,1-s,s*.3))
    custom[:,3] = .13
    test.transfer(custom)
    for reverse in (False, True):
        expected = np.zeros(4)
        for i in reversed(range(7)) if reverse else range(7):
            rgba = custom[round(float(scalars[i][0,0])*65535)]
            expected[:3] = rgba[:3]*rgba[3] + expected[:3]*(1-rgba[3])
            expected[3] = rgba[3] + expected[3]*(1-rgba[3])
        result = pixels(test.offscreen(3, 2, identity, reverse, format='RGBA32F'))
        check('Page order matches independent alpha composition '+str(reverse),
              np.max(np.abs(result-expected)) < 2e-6)
    test.close()
    for label, args in (('Oversized scalar slice refused', (7,2,1,6)),
                        ('Allocation budget enforced', (3,2,7,6,1))):
        try:
            layout(*args)
        except ValueError:
            check(label, True)
        else:
            check(label, False)


def composite(texture, *, ui=False):
    global compositor, quad
    from gpu_extras.batch import batch_for_shader
    if compositor is None:
        info = gpu.types.GPUShaderCreateInfo()
        interface = gpu.types.GPUStageInterfaceInfo('stage39a_composite')
        interface.smooth('VEC2','uv')
        info.vertex_in(0,'VEC2','position'); info.vertex_out(interface)
        info.sampler(0,'FLOAT_2D','image'); info.fragment_out(0,'VEC4','fragColor')
        info.push_constant('INT','uiCorrection')
        info.vertex_source('void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}')
        # Blender's overlay merge consumes UI-linear (gamma-2.2) colour. Under
        # Standard/sRGB, convert the complete premultiplied stack only once.
        # Ordinary linear reference targets must bypass this viewport conversion.
        info.fragment_source('''void main(){
          vec4 c=texture(image,uv);
          if(uiCorrection!=0){
            vec3 display=mix(c.rgb*12.92,
              1.055*pow(max(c.rgb,vec3(0)),vec3(1.0/2.4))-.055,
              greaterThan(c.rgb,vec3(.0031308)));
            c.rgb=pow(max(display,vec3(0)),vec3(2.2));
          }
          fragColor=c;
        }''')
        compositor = gpu.shader.create_from_info(info)
        quad = batch_for_shader(compositor, 'TRIS', dict(position=((-1,-1),(1,-1),(1,1),(-1,1))),
                                indices=((0,1,2),(0,2,3)))
    state = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
    try:
        gpu.state.depth_test_set('NONE'); gpu.state.depth_mask_set(False)
        gpu.state.blend_set('ALPHA_PREMULT')
        compositor.bind(); compositor.uniform_sampler('image',texture)
        compositor.uniform_int('uiCorrection',int(ui));quad.draw(compositor)
    finally:
        gpu.state.depth_test_set(state[0]); gpu.state.depth_mask_set(state[1]); gpu.state.blend_set(state[2])


def draw():
    global draw_error
    if not renderer or method=='eevee' or not bpy.context.region_data:
        return
    try:
        rv = bpy.context.region_data
        if method=='active':
            renderer.draw(rv.perspective_matrix, reverse_view(), depth='LESS_EQUAL')
        else:
            value = bpy.context.scene.render.preview_pixel_size
            factor = int(value) if value.isdigit() and int(value)>0 else 1
            texture = renderer.offscreen(max(1,math_ceil(bpy.context.region.width/factor)),
                max(1,math_ceil(bpy.context.region.height/factor)), rv.perspective_matrix, reverse_view())
            texture.filter_mode(False)
            composite(texture,ui=method!='float-uncorrected')
    except BaseException:
        draw_error = traceback.format_exc()


def math_ceil(value):
    return int(np.ceil(value))


def reverse_view():
    direction = view.region_3d.view_rotation @ Vector((0,0,1))
    return direction[geometry.AXES[bpy.context.scene['frelled_projection']]] < 0


def select_method(value):
    global method
    method = value
    if value=='eevee':
        lookup_transfer.route(group, True)
    else:
        output = next(n for n in group.nodes if n.type=='GROUP_OUTPUT')
        transparent = group.nodes.get('Stage39A suppression')
        if transparent is None:
            transparent = group.nodes.new('ShaderNodeBsdfTransparent')
            transparent.name = 'Stage39A suppression'
        group.links.new(transparent.outputs[0], output.inputs['Shader'])
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH':
            ob.data.update()
    bpy.context.view_layer.update()


def screenshot(label):
    path = OUT/(label+'-window.png')
    bpy.ops.screen.screenshot(filepath=str(path))
    region = next(r for r in area.regions if r.type=='WINDOW')
    with Image.open(path) as image:
        crop = image.crop((region.x,image.height-region.y-region.height,
                           region.x+region.width,image.height-region.y))
        crop.save(OUT/(label+'.png'))
        return np.asarray(crop.convert('RGB'), dtype=np.float32)/255


def scenario():
    global renderer, group, view, area, handle
    yield 1.
    runtime.setup()
    for fn in (runtime.tick, runtime.setup):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
    scene = bpy.context.scene
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type=='VIEW_3D')
    region = next(r for r in area.regions if r.type=='WINDOW')
    view = area.spaces.active
    view.show_region_ui = view.show_region_toolbar = False
    view.overlay.show_overlays = False
    view.show_gizmo=False
    view.region_3d.use_clip_planes=False
    p, encoding = scene.frelled, scene.frelled_encoding
    p.filepath = str(SOURCE)
    p.data_min, p.data_max = .001,1.
    p['live_low'],p['live_high'] = .001,1.
    p.log_scale = True; p.opacity=.1; p.sparse_factor=0
    encoding.encoding='LOG'; encoding.storage='PNG16'
    for axis in ('xy','xz','zy'):
        setattr(p,'export_'+axis,True); setattr(p,'import_'+axis,True)
    jobs.default_workers=lambda:2
    jobs.start_job(scene,'export')
    started=time.monotonic()
    while jobs.active:
        check_deadline=time.monotonic()-started < 150
        if not check_deadline:
            raise TimeoutError(p.status)
        jobs.poll_job(); yield .1
    check('M33 loaded through production worker with all projections',
          bool(scene.get('frelled_dataset')) and not p.status.startswith('Operation failed'))
    group=next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset']
               and g.get('frelled_appearance_version')==6 and g.get('frelled_mode','3D')=='3D')
    geometry.set_appearance(scene)
    check('Production lookup selected',group.get('frelled_lookup_active'))
    # Isolate cube for numerical image comparisons. Later tests add opaque geometry.
    for ob in scene.objects:
        if ob.get('frelled_owner')!=scene['frelled_dataset']:
            ob.hide_set(True)
    scene.render.preview_pixel_size='1'
    scene.eevee.taa_samples=1
    scene.eevee.taa_render_samples=1
    scene.render.film_transparent=True
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.view_settings.gamma=1
    view.shading.type='MATERIAL'
    view.shading.use_scene_world=True
    scene.world=bpy.data.worlds.new('Stage39A controlled background')
    scene.world.use_nodes=True
    next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(0,0,0,1)
    runtime.frame_cube(scene,modes.manifest(scene)['shape'])
    scene.frelled.spectral_stretch=2.3
    spectral.apply(scene)
    with bpy.context.temp_override(window=window,area=area,region=region):
        numerical()
    # A separate scene links the actual production object/materials/images and
    # excludes viewer-owned wire drawing from the scientific image comparison.
    isolated=bpy.data.scenes.new('Stage39A isolated production cube')
    isolated.render.engine=scene.render.engine
    isolated.render.film_transparent=True
    isolated.render.preview_pixel_size='1'
    isolated.world=scene.world
    isolated.eevee.taa_samples=isolated.eevee.taa_render_samples=1
    isolated.eevee.use_shadows=False
    isolated.view_settings.view_transform='Standard'
    isolated.view_settings.look='None'
    offscreen=gpu.types.GPUOffScreen(480,360,format='RGBA32F')
    for projection in ('XY','XZ','ZY'):
        geometry.apply_projection(scene,projection,False)
        scene.view_layers[0].update()
        ob=next(o for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']
                and c.get('projection')==projection and c.get('frelled_mode','3D')=='3D' for o in c.objects)
        for other in list(isolated.collection.objects):
            isolated.collection.objects.unlink(other)
        isolated.collection.objects.link(ob)
        isolated['frelled_projection']=projection
        scalars,points,uvs=production_slices(ob)
        manifest=modes.manifest(scene)
        expected=[geometry.vertices(projection,i,manifest['shape']) for i in manifest['indices'][projection]]
        expected=np.asarray(expected,dtype=float);expected[:,:,1]*=p.spectral_stretch
        check('Production coordinates and stretch '+projection,np.allclose(points,expected))
        renderer=Renderer(scalars,points,uvs)
        renderer.transfer(table_pixels())
        check('Packed pages preserve every source scalar '+projection,all(
            np.array_equal(page['data'][j//page['columns']*renderer.size[1]:(j//page['columns']+1)*renderer.size[1],
                                        j%page['columns']*renderer.size[0]:(j%page['columns']+1)*renderer.size[0]],
                           scalars[page['start']+j]) for page in renderer.packed for j in range(page['count'])))
        resources.append(dict(projection=projection,planes=len(scalars),pages=len(renderer.pages),
                              scalar_bytes=renderer.scalar_bytes,limit=renderer.limit))
        # Eevee's viewport cache belongs to the window's scene. Merely overriding
        # context.scene while rendering another scene can crash native Blender.
        window.scene=isolated
        yield .2
        for scheme in ('GREY','viridis'):
            p.scheme=scheme;geometry.set_appearance(scene);renderer.transfer(table_pixels())
            for perspective in ('ORTHO','PERSP'):
                view.region_3d.view_perspective=perspective
                for side in (-1,1):
                    direction=Vector((.65,-1,.4))*side
                    view.region_3d.view_rotation=direction.to_track_quat('Z','Y')
                    geometry.reverse_slots(ob.data,direction[geometry.AXES[projection]]<0)
                    yield .2
                    label=f'{projection}-{scheme}-{perspective}-{side}'
                    with bpy.context.temp_override(window=window,area=area,region=region):
                        rv=view.region_3d
                        offscreen.draw_view3d(isolated,isolated.view_layers[0],view,region,rv.view_matrix,
                                             rv.window_matrix,do_color_management=False)
                        reference=pixels(offscreen.texture_color)
                        result=pixels(renderer.offscreen(480,360,rv.perspective_matrix,reverse_view()))
                    compare(label,reference,result)
                    save_linear(label+'-eevee',reference)
                    save_linear(label+'-float',result)
        if projection=='XY':
            # RGBA8/16F/32F accumulation on exactly the same raster and inputs.
            # This diagnoses blending precision separately from Eevee differences.
            rv=view.region_3d
            with bpy.context.temp_override(window=window,area=area,region=region):
                images={fmt:pixels(renderer.offscreen(480,360,rv.perspective_matrix,reverse_view(),format=fmt))
                        for fmt in ('RGBA8','RGBA16F','RGBA32F')}
            for fmt in ('RGBA8','RGBA16F'):
                compare('accumulation-'+fmt,images['RGBA32F'],images[fmt])
                save_linear('accumulation-'+fmt,images[fmt])
        if projection=='ZY':
            # Entire isolated draw pipeline plus synchronous test readback. The
            # custom modes retain Eevee for the background and blank native slices.
            # These finite offscreen intervals are not interactive/presented FPS.
            for value in ('eevee','active','float','wire-float','hidden-float','eevee'):
                select_method(value if value in ('eevee','active','float') else 'eevee')
                ob.display_type='WIRE' if value=='wire-float' else 'TEXTURED'
                ob.hide_set(value=='hidden-float',view_layer=isolated.view_layers[0])
                isolated.view_layers[0].update()
                samples=[]
                base_maximum=None
                for trial in range(7):
                    with bpy.context.temp_override(window=window,area=area,region=region):
                        started=time.perf_counter()
                        rv=view.region_3d
                        offscreen.draw_view3d(isolated,isolated.view_layers[0],view,region,rv.view_matrix,
                                             rv.window_matrix,do_color_management=False)
                        if trial==0:
                            base_maximum=float(pixels(offscreen.texture_color)[:,:,:3].max())
                        if value!='eevee':
                            with offscreen.bind():
                                gpu.state.viewport_set(0,0,480,360)
                                gpu.state.scissor_set(0,0,480,360)
                                if value=='active':
                                    renderer.draw(rv.perspective_matrix,reverse_view())
                                else:
                                    composite(renderer.offscreen(480,360,rv.perspective_matrix,reverse_view()))
                        timed_image=pixels(offscreen.texture_color)
                        elapsed=(time.perf_counter()-started)*1000
                    if trial>=2:
                        samples.append(elapsed)
                    yield .05
                timings.append(dict(method=value,projection=projection,samples_ms=samples,
                                    median_ms=statistics.median(samples),size=[480,360],
                                    native_base_maximum=base_maximum))
                save_linear('timing-'+value,timed_image)
                ob.display_type='TEXTURED';ob.hide_set(False,view_layer=isolated.view_layers[0])
            select_method('eevee')
        renderer.close();renderer=None
        window.scene=scene
        yield .1
    offscreen.free()
    bpy.data.scenes.remove(isolated)
    # Continue in the full viewport, with native surface suppressed by a transparent
    # branch. Geometry stays selectable so outlines can be inspected independently.
    projection='XY';geometry.apply_projection(scene,projection,False)
    ob=next(o for c in scene.collection.children if c.get('frelled_owner')==scene['frelled_dataset']
            and c.get('projection')==projection and c.get('frelled_mode','3D')=='3D' for o in c.objects)
    scene.view_layers[0].update()
    renderer=Renderer(*production_slices(ob));renderer.transfer(table_pixels())
    view.region_3d.view_perspective='ORTHO'
    view.region_3d.view_rotation=Vector((.65,-1,.4)).to_track_quat('Z','Y')
    geometry.apply_projection(scene,projection,True)
    isolate_cube(scene)
    handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_VIEW')
    captures={}
    for background in (0.,.12):
        next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(background,)*3+(1.,)
        scene.render.film_transparent=False
        for value in ('eevee','active','float'):
            select_method(value);area.tag_redraw();yield 1.
            check('Viewport callback '+value+' background '+str(background),not draw_error)
            captures[background,value]=screenshot('viewport-'+str(background)+'-'+value)
        for value in ('active','float'):
            delta=np.abs(captures[background,'eevee']-captures[background,value])
            native.append(dict(background=background,method=value,display_mean=float(delta.mean()),
                               display_maximum=float(delta.max())))
    # Inspect selection with custom cube drawing and transparent native surfaces.
    view.overlay.show_overlays=True
    ob.hide_select=False;ob.select_set(True);scene.view_layers[0].objects.active=ob
    area.tag_redraw();yield .5
    screenshot('selected-float')
    check('Original cube remains selectable with custom drawing',ob.select_get() and not ob.hide_get())
    view.overlay.show_overlays=False
    # Opaque reference geometry: front, through centre, behind the cube.
    material=bpy.data.materials.new('Stage39A opaque marker');material.use_nodes=True
    nodes=material.node_tree.nodes;nodes.clear()
    emission=nodes.new('ShaderNodeEmission');emission.inputs[0].default_value=(.8,.06,.01,1)
    output=nodes.new('ShaderNodeOutputMaterial');material.node_tree.links.new(emission.outputs[0],output.inputs[0])
    bpy.ops.mesh.primitive_cube_add(size=1)
    marker=bpy.context.object;marker.name='Stage39A depth marker';marker.data.materials.append(material)
    centre=Vector(spectral.centre(manifest['shape'],p.spectral_stretch))
    direction=view.region_3d.view_rotation @ Vector((0,0,1))
    extent=spectral.extent(manifest['shape'],p.spectral_stretch)
    marker.scale=(extent*.17,)*3
    for position,offset in (('front',.65),('inside',0),('behind',-.65)):
        marker.location=centre+direction*extent*offset
        for value in ('eevee','active','float'):
            select_method(value);area.tag_redraw();yield .7
            check('Opaque-object draw '+position+' '+value,not draw_error)
            screenshot('depth-'+position+'-'+value)
    marker.hide_set(True)
    # Opacity, explicit pixel scales and offscreen resize/reuse.
    select_method('float')
    for opacity in (.02,.7):
        p.opacity=opacity;geometry.set_appearance(scene);renderer.transfer(table_pixels());select_method('float')
        check('Live opacity reaches transfer texture '+str(opacity),
              np.isclose(table_pixels()[:,:,3].max(),opacity))
        area.tag_redraw();yield .5;screenshot('opacity-'+str(opacity))
    automatic=next(item.identifier for item in scene.render.bl_rna.properties['preview_pixel_size'].enum_items
                   if 'auto' in item.name.lower())
    for factor in ('1','2','4',automatic):
        scene.render.preview_pixel_size=factor
        area.tag_redraw();yield .5
        check('Pixel-size draw '+factor,not draw_error)
        screenshot('pixels-'+factor)
    with bpy.context.temp_override(window=window,area=area,region=region):
        for size in ((320,200),(641,359),(320,200)):
            texture=renderer.offscreen(*size,view.region_3d.perspective_matrix,reverse_view())
            check('Resize target '+str(size), (texture.width,texture.height)==size and pixels(texture).max()>.1)
    check('Supplied M33 unchanged',hashlib.sha256(SOURCE.read_bytes()).hexdigest()==source_hash)
    check('Float comparisons meet declared image tolerances',
          all(c['within_tolerance'] for c in comparisons if not c['label'].startswith('accumulation-')))


def finish(error=None):
    global renderer,handle
    if handle:
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW');handle=None
    if renderer:
        renderer.close();renderer=None
    report=dict(passed=error is None,error=error,checks=checks,comparisons=comparisons,
                native=native,timings=timings,resources=resources,tolerance=TOLERANCE,
                source_sha256=source_hash,blender=bpy.app.version_string,
                gpu=dict(vendor=gpu.platform.vendor_get(),renderer=gpu.platform.renderer_get(),
                         version=gpu.platform.version_get()),
                note='Timing and depth screenshots require interpretation. No production renderer changed.')
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('STAGE39A',report['passed'],error or '',flush=True)
    bpy.ops.wm.quit_blender()


def tick():
    try:
        return next(steps)
    except StopIteration:
        finish();return None
    except BaseException:
        error=traceback.format_exc();traceback.print_exc();finish(error);return None


if __name__=='__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.view.show_splash=False
    bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'),use_scripts=True)
    steps=scenario()
    bpy.app.timers.register(tick,first_interval=.5)
