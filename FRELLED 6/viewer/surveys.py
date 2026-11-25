"""Region survey maps: asynchronous downloads, packed images and live appearance."""
from . import runtime_locations
from . import component_visibility
from pathlib import Path
import atexit
import json
import time
import uuid
import bpy
from . import region_history
import numpy as np
from . import regions, region_axes, survey_catalog, palettes
from .process_tree import ProcessTree

ROOT = Path(__file__).resolve().parents[1]
active = None


def objects(scene):
    return [o for o in scene.objects if o.get('frelled_survey')]


def settings(p):
    return dict(brightness=p.brightness,contrast=p.contrast,opacity=p.opacity,
                display=p.display,palette=p.image_palette,reverse=p.reverse,invert=p.invert)


def palette_image(token, scheme, reverse=False):
    image = next((im for im in bpy.data.images if im.get('frelled_survey_palette') == token),None)
    if image is None:
        image = bpy.data.images.new('Survey colour scheme',width=256,height=1,alpha=True,float_buffer=True)
        image['frelled_survey_palette'] = token
        image['frelled_survey_owner'] = token
        image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(palettes.table(scheme,reverse).ravel()); image.update(); image.pack()
    return image


def material(image, token, rgb, appearance):
    mat = bpy.data.materials.new('Survey image'); mat['frelled_survey_owner'] = token
    mat.use_nodes = True; mat.surface_render_method = 'BLENDED'; mat.use_transparent_shadow = False
    nodes = mat.node_tree.nodes; links = mat.node_tree.links; nodes.clear()
    tex = nodes.new('ShaderNodeTexImage'); tex.name = 'Survey'; tex.image = image
    tex.interpolation = 'Linear'; tex.extension = 'EXTEND'
    # Linear contrast about mid-grey, then multiplicative brightness. Apply
    # these before the scalar colour scheme so all schemes behave identically.
    offset = nodes.new('ShaderNodeVectorMath'); offset.operation = 'SUBTRACT'; offset.inputs[1].default_value = (.5,.5,.5)
    links.new(tex.outputs['Color'],offset.inputs[0])
    contrast = nodes.new('ShaderNodeVectorMath'); contrast.operation = 'SCALE'; contrast.name = 'Contrast'
    links.new(offset.outputs[0],contrast.inputs[0])
    centre = nodes.new('ShaderNodeVectorMath'); centre.operation = 'ADD'; centre.inputs[1].default_value = (.5,.5,.5)
    links.new(contrast.outputs[0],centre.inputs[0])
    bright = nodes.new('ShaderNodeVectorMath'); bright.operation = 'SCALE'; bright.name = 'Brightness'
    links.new(centre.outputs[0],bright.inputs[0])
    colour = bright.outputs[0]
    if not rgb:
        clamp = nodes.new('ShaderNodeClamp'); links.new(colour,clamp.inputs['Value'])
        index = nodes.new('ShaderNodeMath'); index.operation = 'MULTIPLY_ADD'
        index.inputs[1].default_value = 255/256; index.inputs[2].default_value = .5/256
        links.new(clamp.outputs[0],index.inputs[0])
        uv = nodes.new('ShaderNodeCombineXYZ'); uv.inputs['Y'].default_value = .5; links.new(index.outputs[0],uv.inputs['X'])
        lut = nodes.new('ShaderNodeTexImage'); lut.name = 'Palette'; lut.extension = 'EXTEND'
        lut.image = palette_image(token,appearance['palette'],appearance.get('reverse',False)); links.new(uv.outputs[0],lut.inputs['Vector'])
        colour = lut.outputs['Color']
    emission = nodes.new('ShaderNodeEmission'); links.new(colour,emission.inputs['Color'])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    alpha = nodes.new('ShaderNodeMath'); alpha.name = 'Opacity'; alpha.operation = 'MULTIPLY'
    links.new(tex.outputs['Alpha'],alpha.inputs[0])
    mix = nodes.new('ShaderNodeMixShader'); links.new(alpha.outputs[0],mix.inputs[0])
    links.new(transparent.outputs[0],mix.inputs[1]); links.new(emission.outputs[0],mix.inputs[2])
    out = nodes.new('ShaderNodeOutputMaterial'); links.new(mix.outputs[0],out.inputs['Surface'])
    return mat


def apply_appearance(ob, values):
    mat = ob.data.materials[0]; nodes = mat.node_tree.nodes
    previous = json.loads(ob.get('frelled_survey_appearance','{}'))
    nodes['Brightness'].inputs['Scale'].default_value = values['brightness']
    nodes['Contrast'].inputs['Scale'].default_value = values['contrast']
    nodes['Opacity'].inputs[1].default_value = values['opacity'] if values['display'] == 'TRANSPARENT' else 1.
    # Fully opaque maps bypass image alpha as well as the opacity slider.
    # This also upgrades packed materials from earlier saved projects.
    emission = next(n for n in nodes if n.type == 'EMISSION')
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    shader = emission if values['display'] == 'OPAQUE' else next(n for n in nodes if n.type == 'MIX_SHADER')
    mat.node_tree.links.new(shader.outputs[0], output.inputs['Surface'])
    mat.surface_render_method = 'DITHERED' if values['display'] == 'OPAQUE' else 'BLENDED'
    # Upgrade saved materials in place. Keep alpha on the independent
    # Transparent branch while inverting the final RGB.
    if 'Invert' not in nodes:
        emission = next(n for n in nodes if n.type == 'EMISSION')
        colour = emission.inputs['Color'].links[0].from_socket
        invert = nodes.new('ShaderNodeInvert'); invert.name = 'Invert'
        mat.node_tree.links.new(colour,invert.inputs['Color'])
        mat.node_tree.links.new(invert.outputs['Color'],emission.inputs['Color'])
    nodes['Invert'].inputs['Fac'].default_value = float(values.get('invert',False))
    if 'Palette' in nodes and (previous.get('palette') != values['palette'] or previous.get('reverse',False) != values.get('reverse',False)):
        nodes['Palette'].image = palette_image(ob['frelled_survey'],values['palette'],values.get('reverse',False))
    ob['frelled_survey_appearance'] = json.dumps(values)
    mat['frelled_survey_opacity_version'] = 2


def appearance(props, context):
    if not context.scene or props != context.scene.frelled_mapping.survey: return
    owners = set(regions.selected(context))
    try: variant = survey_catalog.product(props)['variant']
    except ValueError: return
    if active and active['scene'] == context.scene and active['request']['product']['variant'] == variant:
        active['appearance'] = settings(props)
    for ob in objects(context.scene):
        if ob.get('frelled_mapping_region') in owners and ob.get('frelled_mapping_variant') == variant:
            apply_appearance(ob,settings(props))


def visible(scene, ob, *, extra_hidden=False):
    owner = ob.get('frelled_mapping_region')
    hide = extra_hidden or bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or owner.name not in scene.objects
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide): ob.hide_set(component_visibility.local_hidden(ob, hide),view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)


def update(scene):
    for ob in objects(scene):
        if ob.data.materials[0].get('frelled_survey_opacity_version', 0) < 2:
            apply_appearance(ob, json.loads(ob['frelled_survey_appearance']))
        if not ob.get('frelled_map_plane'):
            # Upgrade saved front-plane maps using their preserved footprint.
            result = json.loads(ob['frelled_survey_provenance'])
            ob['frelled_map_plane'] = True
            ob['frelled_map_depth'] = result['grid']['bounds'][1][2]
        visible(scene,ob)


def remove(ob):
    token = ob['frelled_survey']; mesh = ob.data
    bpy.data.objects.remove(ob,do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    cleanup(token)


def cleanup(token):
    for mat in list(bpy.data.materials):
        if mat.get('frelled_survey_owner') == token and mat.users == 0: bpy.data.materials.remove(mat)
    for image in list(bpy.data.images):
        if image.get('frelled_survey_owner') == token and image.users == 0: bpy.data.images.remove(image)


def remove_owner(owner):
    for ob in list(bpy.data.objects):
        if ob.get('frelled_survey') and ob.get('frelled_mapping_region') == owner: remove(ob)


def image_from_result(result, token):
    path = result['path']; grid = result['grid']
    if result['product']['rgb']:
        image = bpy.data.images.load(path,check_existing=False)
        image['frelled_survey_owner'] = token; image.pack()
        return image
    from astropy.io import fits
    with fits.open(path,memmap=False) as hdus: data = np.asarray(hdus[0].data,dtype=np.float32)
    valid = np.isfinite(data)
    low,high = result['stats']['low'],result['stats']['high']
    # Keep outliers outside 0..1 in the float texture. Brightness/contrast can
    # recover them. The untouched FITS cutout also remains in the local cache.
    values = (np.where(valid,data,low)-low)/(high-low)
    rgba = np.empty((*data.shape,4),dtype=np.float32)
    rgba[:,:,:3] = values[:,:,None]; rgba[:,:,3] = valid
    image = bpy.data.images.new('Survey band',width=grid['width'],height=grid['height'],alpha=True,float_buffer=True)
    image['frelled_survey_owner'] = token; image.colorspace_settings.name = 'Non-Color'
    image.file_format = 'OPEN_EXR'; image.alpha_mode = 'STRAIGHT'
    image.pixels.foreach_set(rgba.ravel()); image.update(); image.pack()
    return image


def build(scene, owner, result, appearance):
    from .mapping import check_mesh_budget
    check_mesh_budget([4])
    token = uuid.uuid4().hex; ob = mesh = None
    try:
        image = image_from_result(result,token)
        mat = material(image,token,result['product']['rgb'],appearance)
        lo,hi = result['grid']['bounds']
        mesh = bpy.data.meshes.new('Survey map')
        mesh.from_pydata([(lo[0],0,lo[1]),(hi[0],0,lo[1]),(hi[0],0,hi[1]),(lo[0],0,hi[1])],[],[(0,1,2,3)])
        mesh.materials.append(mat)
        uv = mesh.uv_layers.new(name='Survey UV')
        for loop,coord in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): loop.uv = coord
        ob = bpy.data.objects.new(owner.name+' '+result['product']['variant'],mesh)
        ob['frelled_survey'] = token
        ob['frelled_map_plane'] = True; ob['frelled_map_depth'] = hi[2]
        ob['frelled_mapping_product'] = 'SURVEY'; ob['frelled_mapping_variant'] = result['product']['variant']
        ob['frelled_mapping_region'] = owner
        ob['frelled_survey_provenance'] = json.dumps(result,allow_nan=False)
        ob['frelled_mapping_hidden'] = False
        ob.location.y = hi[2]*scene.frelled.spectral_stretch
        apply_appearance(ob,appearance)
        scene.collection.objects.link(ob)
        for layer in scene.view_layers:
            layer.update(); ob.hide_set(True,view_layer=layer)
        ob.hide_render = True
        return ob
    except Exception:
        if ob is not None: bpy.data.objects.remove(ob,do_unlink=True)
        if mesh is not None and mesh.users == 0: bpy.data.meshes.remove(mesh)
        cleanup(token)
        raise


def release(job):
    tree = job.get('tree')
    if tree:
        try:
            if job['process'].poll() is None: tree.stop()
        finally: tree.close(); job['tree'] = None
    if job.get('log'): job['log'].close(); job['log'] = None


def cancel(message='Survey generation cancelled. Previous maps retained.'):
    global active
    job = active; active = None
    if job:
        release(job)
        try: job['scene'].frelled_mapping.status = message
        except ReferenceError: pass
    if bpy.app.timers.is_registered(poll): bpy.app.timers.unregister(poll)


atexit.register(cancel)


@region_history.map_operation('SURVEY', submitted=True)
def start(context):
    global active
    from . import jobs, modes, survey_science
    if active or jobs.active or modes.active_build: raise ValueError('Wait for the current operation or cancel it first.')
    if bpy.app.is_job_running('RENDER'): raise ValueError('Wait for rendering to finish.')
    scene = context.scene; p = scene.frelled_mapping.survey
    owners = regions.selected(context)
    if not owners: raise ValueError('Select one or more regions first.')
    source = Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve()
    survey_science.celestial(source)  # Reject unsupported WCS before any download.
    product = survey_catalog.product(p)
    context.view_layer.update()
    bounds = [region_axes.bounds(scene,ob) for ob in owners]
    from . import project_assets, work_paths
    directory = work_paths.job('survey')
    from . import safety_limits, survey_sources
    request = dict(max_side=safety_limits.limit(scene, 'survey_pixels'),source=str(source),product=product,cache=str(project_assets.ensure_project(scene)/'Assets/Surveys'),
                   regions=[dict(bounds=b) for b in bounds], enabled_sources=survey_sources.choices(),
                   fix_sources=survey_sources.fixed())
    (directory/'request.json').write_text(json.dumps(request),encoding='utf-8')
    log = (directory/'worker.log').open('w',encoding='utf-8'); tree = None
    try:
        tree = ProcessTree(1)
        process = tree.start(runtime_locations.worker_command('survey_worker.py', directory),log)
    except Exception:
        if tree: tree.close()
        log.close(); raise
    active = dict(scene=scene,owners=owners,bounds=bounds,request=request,directory=directory,
                  process=process,tree=tree,log=log,started=time.monotonic(),appearance=settings(p))
    scene.frelled_mapping.status = 'Retrieving survey image...'
    if not bpy.app.background: bpy.app.timers.register(poll,first_interval=.1)


def commit(job, results):
    scene = job['scene']
    if Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve() != Path(job['request']['source']):
        raise ValueError('Analysis source changed during the download.')
    if len(results) != len(job['owners']): raise ValueError('Incomplete survey results.')
    for owner,expected in zip(job['owners'],job['bounds']):
        if owner.name not in scene.objects or not np.allclose(region_axes.bounds(scene,owner),expected,rtol=1e-6,atol=1e-4):
            raise ValueError('A region changed during the download. Generate again.')
    stat = Path(job['request']['source']).stat()
    if list((str(Path(job['request']['source']).resolve()),stat.st_size,stat.st_mtime_ns)) != results[0]['grid']['identity']:
        raise ValueError('Analysis FITS changed during the download.')
    staged = []
    try:
        for owner,result in zip(job['owners'],results): staged.append(build(scene,owner,result,job['appearance']))
    except Exception:
        for ob in staged: remove(ob)
        raise
    owners = set(job['owners']); variant = job['request']['product']['variant']
    for ob in objects(scene):
        if ob not in staged and ob.get('frelled_mapping_region') in owners and ob.get('frelled_mapping_variant') == variant:
            remove(ob)
    for owner in owners: regions.display(owner,'WIRE')
    update(scene)
    from . import map_layers
    map_layers.initialize(scene)
    from . import runtime
    runtime.material_view(scene)
    empty = sum(r['stats']['coverage']=='empty' for r in results)
    dims = ', '.join(f'{r["grid"]["width"]} x {r["grid"]["height"]}' for r in results[:3])
    sources = ', '.join(dict.fromkeys(r.get('source','CDS') for r in results))
    scene.frelled_mapping.status = f'{variant}: {len(staged)} map(s), {dims} pixels. Source: {sources}.'+ (f' {empty} without coverage.' if empty else '')


def progress(job):
    """Show concise progress, relaying each technical diagnostic once."""
    path = job['directory']/'progress.json'
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return
    job['scene'].frelled_mapping.status = record['status']
    from . import survey_sources
    failed = set(record.get('failed_sources', [])) - job.get('failed_sources', set())
    if failed:
        survey_sources.failed(failed)
        job.setdefault('failed_sources', set()).update(failed)
    from . import diagnostics
    details = record.get('diagnostics',[])
    for message in details[job.get('diagnostic_count',0):]:
        diagnostics.report_error(message)
    job['diagnostic_count'] = len(details)


def poll():
    global active
    if active is None: return None
    job = active; scene = job['scene']
    try:
        if time.monotonic()-job['started'] > max(300,600*len(job['owners'])):
            raise ValueError('Survey download timed out.')
        progress(job)
        if job['process'].poll() is None:
            return .1
        # The worker can write its final cumulative failures after the first
        # progress read but before poll() observes its exit.
        progress(job)
        release(job)
        result = json.loads((job['directory']/'result.json').read_text(encoding='utf-8'))
        if 'error' in result:
            from . import diagnostics
            if not result.get('service_error') or not job.get('diagnostic_count'):
                diagnostics.report_error('Survey image retrieval failed: '+result['error'])
            scene.frelled_mapping.status = result.get('message','Survey image retrieval failed. See "Blender controls" for details.')
            active = None
            return None
        job['results'] = result['results']
        # An actual operator gives the completed scene change a Blender undo step.
        with bpy.context.temp_override(scene=scene): bpy.ops.frelled.survey_commit()
        if job.get('commit_error'): raise ValueError(job['commit_error'])
    except Exception as exc:
        release(job)
        scene.frelled_mapping.status = 'Survey maps not updated. '+str(exc)
        from . import diagnostics
        diagnostics.report_error(scene.frelled_mapping.status)
    active = None
    return None


def action(context, action, target=''):
    if action == 'CANCEL': cancel(); return 0
    if action == 'GENERATE': start(context); return None
    owners = set(regions.selected(context))
    if not owners: raise ValueError('Select one or more regions first.')
    if action == 'CLEAR_SURVEYS':
        if active and active['scene'] == context.scene and owners.intersection(active['owners']): cancel()
        matches = [o for o in objects(context.scene) if o.get('frelled_mapping_region') in owners]
    else:
        variant = target if action == 'VISIBILITY' and target else survey_catalog.product(context.scene.frelled_mapping.survey)['variant']
        matches = [o for o in objects(context.scene) if o.get('frelled_mapping_region') in owners and o.get('frelled_mapping_variant') == variant]
    if action in ('DELETE','CLEAR_SURVEYS'):
        for ob in matches: remove(ob)
        update(context.scene)
    elif action == 'SELECT':
        for ob in context.selected_objects:
            if ob not in owners: ob.select_set(False)
        for ob in matches:
            ob['frelled_mapping_hidden'] = False; visible(context.scene,ob); ob.select_set(True)
            context.view_layer.objects.active = ob
    elif action == 'VISIBILITY':
        hide = bool(matches) and all(not o.hide_get() for o in matches)
        for ob in matches:
            ob['frelled_mapping_hidden'] = hide; visible(context.scene,ob)
    return len(matches)


class FRELLED_OT_survey_commit(bpy.types.Operator):
    bl_idname = 'frelled.survey_commit'
    bl_label = 'Generate survey maps'
    bl_options = {'UNDO', 'INTERNAL'}

    def execute(self, context):
        if active is None or 'results' not in active: return {'CANCELLED'}
        try:
            commit(active,active['results'])
        except Exception as exc:
            active['commit_error'] = str(exc)
            return {'CANCELLED'}
        return {'FINISHED'}


CLASSES = (FRELLED_OT_survey_commit,)
