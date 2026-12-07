"""Optional single-volume viewport rendering, with scene-wide native fallback."""
from contextlib import contextmanager
import hashlib
import math
import bpy
from bpy.app.handlers import persistent
import numpy as np
from mathutils import Vector
from .slice_gpu import Renderer, production_slices, layout
from . import opaque_gpu, native_fits

MARKER='_frelled_direct_original_display'
FAILURE_STATUS='Direct GPU unavailable: GPU drawing failed. Switch to "Eevee", then "Direct GPU" to retry'
_handle=None
_entries={}
_suppressed={}
_failures={}
_failure_messages={}
_statuses={}
_dirty=set()
_stamps={}
_stamp_modes={}
_paused={}
_compositors={}
_last_methods={}
_pending_fallbacks={}
_dismissed_fallbacks={}


def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type=='VIEW_3D':
                area.tag_redraw()


def restore(scene=None):
    """Markers also recover copied objects and autosaved transient display state."""
    for ob in list(bpy.data.objects if scene is None else scene.objects):
        try:
            if MARKER in ob:
                native_fits.set_hidden(ob, False)
                ob.display_type=ob[MARKER]
                del ob[MARKER]
            _suppressed.pop(ob.as_pointer(),None)
        except (ReferenceError,RuntimeError):
            pass


def release(key):
    entry=_entries.pop(key,None)
    if entry:
        entry['renderer'].close()


def clear_scene(scene):
    pointer=scene.as_pointer()
    restore(scene)
    for key in list(_entries):
        if key[0]==pointer:
            release(key)
    if not _entries:
        opaque_gpu.reset()


def changed(props,context):
    from . import geometry, volumes
    scene=props.id_data
    if props.renderer == 'GPU':
        scene.frelled['blink_mode'] = True
    if props.renderer == 'EEVEE':
        scene.pop('frelled_gpu_approximate_colour', None)
    clear_scene(scene)
    if volumes.multiple(scene):
        isolate_copy(scene)
        volumes.stash(scene)
        if volumes.exclusive(scene):
            volumes.prefer_visible(volumes.entries(scene), scene.get('frelled_active_volume'))
            volumes.write(scene, volumes.entries(scene))
            volumes.refresh_rows(scene)
        volumes.update_all(scene)
        geometry.apply_projection(scene,scene.get('frelled_projection','XY'),bool(scene.get('frelled_negative')))
    _failures.pop(scene.as_pointer(),None)
    _failure_messages.pop(scene.as_pointer(),None)
    _statuses.pop(scene.as_pointer(),None)
    _dismissed_fallbacks.pop(scene.as_pointer(),None)
    _pending_fallbacks.pop(scene.as_pointer(),None)
    redraw()


def intensity_changed(props,context):
    from . import modes
    scene=props.id_data
    reduction=modes.current(scene)=='3D' and props.intensity_shading!='ACCUMULATION'
    if any(entry.get('reduction',False)!=reduction for key,entry in _entries.items() if key[0]==scene.as_pointer()):
        clear_scene(scene)
    _failures.pop(scene.as_pointer(),None)
    _failure_messages.pop(scene.as_pointer(),None)
    _statuses.pop(scene.as_pointer(),None)
    _dismissed_fallbacks.pop(scene.as_pointer(),None)
    from . import geometry, modes
    if not modes.updating:
        geometry.set_appearance(scene)
        modes.stash(scene)
    redraw()


def isolate_copy(scene):
    token=scene.get('frelled_dataset')
    if token and any(s!=scene and s.get('frelled_dataset')==token for s in bpy.data.scenes):
        # Reuse the existing binding isolation without changing texture precision.
        # Scalars remain shared when their precision agrees, while lookup/control
        # images, objects and appearance groups become independently owned.
        from . import encoding_controls
        clear_scene(scene)
        encoding_controls.half_changed(scene.frelled_encoding,bpy.context)


def projection_objects(scene):
    token=scene.get('frelled_dataset')
    return [(coll.get('projection'),ob) for coll in scene.collection.children
            if token and coll.get('frelled_owner')==token and coll.get('frelled_mode','3D')=='3D'
            and coll.get('projection') in {'XY','XZ','ZY'} for ob in coll.objects
            if ob.type=='MESH']


def objects(scene):
    return [ob for projection,ob in projection_objects(scene) if projection==scene.get('frelled_projection')]


def scene_views(scene):
    return [(window,area) for window in bpy.context.window_manager.windows if window.scene==scene
            for area in window.screen.areas if area.type=='VIEW_3D']


def visible_item(scene):
    from . import volumes
    return next((item for item in volumes.entries(scene) if item['visible']), None)


def settings_reason(scene, items=None, views=None):
    from . import modes, volumes
    if scene.render.engine!='BLENDER_EEVEE':
        return 'Select the Eevee render engine'
    if modes.current(scene)!='3D' or scene.get('frelled_2d_preview'):
        return '2D viewing uses Eevee'
    if scene.get('frelled_components'):
        return 'Paired components use Eevee'
    if scene.frelled_encoding.half:
        return 'Half precision textures use Eevee'
    from . import vr_view
    if vr_view.running():
        return 'VR uses Eevee'
    if any(a.spaces.active.shading.type not in {'MATERIAL','RENDERED'}
           for _,a in (scene_views(scene) if views is None else views)):
        return 'Use "Material Preview" or "Rendered" in every scene viewport'
    return ''


def colour_reason(scene):
    v=scene.view_settings
    if getattr(v,'use_white_balance',False) or getattr(v,'use_curve_mapping',False):
        return 'Colour curves and white balance use Eevee'
    if (v.view_transform!='Standard' or v.look!='None' or v.exposure!=0 or v.gamma!=1
            or scene.display_settings.display_device!='sRGB'):
        return 'Use "Standard", "Look" set to "None", "Exposure" 0 and "Gamma" 1 with "sRGB"'
    return ''


def eligible(scene, *, capture=False):
    """Return one source object/group, or an astronomer-facing fallback reason."""
    from . import modes,volumes,component_visibility,jobs,gpu_preparation
    if not scene.get('frelled_viewer') or not scene.get('frelled_dataset'):
        return None,None,'Load a FITS cube'
    if _paused.get(scene.as_pointer()) and not capture:
        return None,None,'Image capture uses Eevee'
    if bpy.app.background:
        return None,None,'Background rendering uses Eevee'
    if jobs.active or modes.active_build or gpu_preparation.drawing:
        return None,None,'Preparing FITS display uses Eevee'
    items=volumes.entries(scene)
    views=scene_views(scene)
    reason=settings_reason(scene,items,views)
    if reason:
        return None,None,reason
    if not scene.frelled.show_fits or not component_visibility.group_visible(scene,'fits'):
        return None,None,'FITS display is hidden'
    item=next((v for v in items if v['visible']), None)
    if item is None:
        return None,None,'All volumes are hidden'
    if item.get('images_missing'):
        return None,None,'FITS images are unavailable'
    reason=colour_reason(scene)
    if reason and not scene.get('frelled_gpu_approximate_colour'):
        return None,None,reason
    if not views:
        return None,None,'No 3D viewport is open'
    sources=objects(scene)
    if len(sources)!=1:
        return None,None,'Cube geometry is not ready'
    ob=sources[0]
    if not any(ob.visible_get(view_layer=window.view_layer,viewport=area.spaces.active) for window,area in views):
        return None,None,'FITS geometry is hidden'
    if len(ob.users_scene)>1:
        return None,None,'Shared scene objects use Eevee'
    mat=next((m for m in ob.data.materials if m and
              (len(items)==1 or m.get('frelled_volume_id')==item['id'])),None)
    if mat is None or not mat.use_nodes:
        return None,None,'Cube appearance is not ready'
    groups={n.node_tree for n in mat.node_tree.nodes if n.type=='GROUP' and n.node_tree
            and n.node_tree.get('frelled_appearance_version')==6}
    if len(groups)!=1:
        return None,None,'Cube appearance is not ready'
    group=groups.pop()
    from . import scalar_encoding
    if (modes.current(scene)=='3D' and not (scene.frelled.velocity_enabled and len(items)<=1)
            and scalar_encoding.format_for(item['manifest']) in ('PNG8','PNG16')):
        texture=group.nodes.get('Transfer lookup')
        if (not texture or not texture.image or not group.get('frelled_lookup_signature') or
                (len(items)==1 and not group.get('frelled_lookup_active'))):
            return None,None,'Colour lookup is not ready'
    return ob,group,''


def failure_key(scene,ob):
    # Preparing all projections is one operation. A capacity failure must not be
    # retried merely because rotating selects another member of the same dataset.
    return (scene.get('frelled_dataset'),visible_item(scene)['id'],
            tuple((p,o.data.as_pointer()) for p,o in projection_objects(scene)))


def status(scene):
    if scene.frelled_encoding.renderer=='EEVEE':
        return 'Eevee'
    return _statuses.get(scene.as_pointer(),'Preparing Direct GPU')


def set_status(scene,text):
    pointer=scene.as_pointer()
    if _statuses.get(pointer)!=text:
        _statuses[pointer]=text
        redraw()


def geometry_stamp(ob):
    """Fingerprint dirty mesh data, or live BMesh coordinates while editing."""
    mesh=ob.data;pointer=mesh.as_pointer()
    if pointer not in _stamps or pointer in _dirty or _stamp_modes.get(pointer)!=ob.mode or ob.mode=='EDIT':
        if ob.mode=='EDIT':
            import bmesh
            bm=bmesh.from_edit_mesh(mesh)
            indices={vertex:index for index,vertex in enumerate(bm.verts)}
            layer=bm.loops.layers.uv['SliceUV']
            coords=np.asarray([v.co[:] for v in bm.verts],np.float32)
            uv=np.asarray([loop[layer].uv[:] for face in bm.faces for loop in face.loops],np.float32)
            vertices=np.asarray([indices[loop.vert] for face in bm.faces for loop in face.loops],np.int32)
            faces,materials=bm.faces,mesh.materials
            bindings=mesh_bindings(faces,materials)
        else:
            readable=mesh
            coords=np.empty(len(readable.vertices)*3,np.float32);readable.vertices.foreach_get('co',coords)
            uv=np.empty(len(readable.loops)*2,np.float32);readable.uv_layers['SliceUV'].data.foreach_get('uv',uv)
            vertices=np.empty(len(readable.loops),np.int32);readable.loops.foreach_get('vertex_index',vertices)
            bindings=mesh_bindings(readable.polygons,readable.materials)
        _stamps[pointer]=(hashlib.sha256(coords.tobytes()+uv.tobytes()+vertices.tobytes()).digest(),tuple(bindings))
        _stamp_modes[pointer]=ob.mode
        _dirty.discard(pointer)
    return _stamps[pointer]


def mesh_bindings(faces,materials):
    bindings=[]
    for face in faces:
        mat=materials[face.material_index]
        im=next((n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'),None)
        binding=(im.as_pointer(),tuple(im.size),im.use_half_precision) if im else (0,(),False)
        bindings.append((*binding,mat.get('frelled_volume_id')))
    return bindings


def invalidate_slice(ob):
    """Image bindings can change without altering the flat plane's vertices."""
    _dirty.add(ob.data.as_pointer())
    redraw()


def composite(texture,window):
    import gpu
    from gpu_extras.batch import batch_for_shader
    pointer=window.as_pointer()
    if pointer not in _compositors:
        info=gpu.types.GPUShaderCreateInfo()
        interface=gpu.types.GPUStageInterfaceInfo('frelled_slice_composite_uv')
        interface.smooth('VEC2','uv')
        info.vertex_in(0,'VEC2','position');info.vertex_out(interface)
        info.sampler(0,'FLOAT_2D','image');info.fragment_out(0,'VEC4','fragColor')
        info.vertex_source('void main(){uv=position*.5+.5;gl_Position=vec4(position,0,1);}')
        info.fragment_source('''void main(){
          vec4 c=texture(image,uv);
          vec3 display=mix(c.rgb*12.92,1.055*pow(max(c.rgb,vec3(0)),vec3(1.0/2.4))-.055,
                           greaterThan(c.rgb,vec3(.0031308)));
          c.rgb=pow(max(display,vec3(0)),vec3(2.2));fragColor=c;
        }''')
        shader=gpu.shader.create_from_info(info)
        quad=batch_for_shader(shader,'TRIS',dict(position=((-1,-1),(1,-1),(1,1),(-1,1))),indices=((0,1,2),(0,2,3)))
        _compositors[pointer]=(shader,quad)
    shader,quad=_compositors[pointer]
    state=gpu.state.depth_test_get(),gpu.state.depth_mask_get(),gpu.state.blend_get()
    try:
        gpu.state.depth_test_set('NONE');gpu.state.depth_mask_set(False);gpu.state.blend_set('ALPHA_PREMULT')
        shader.bind();shader.uniform_sampler('image',texture);quad.draw(shader)
    finally:
        gpu.state.depth_test_set(state[0]);gpu.state.depth_mask_set(state[1]);gpu.state.blend_set(state[2])


def entry_key(context,ob,volume_id=None):
    return (context.scene.as_pointer(),context.window.as_pointer(),context.region.as_pointer(),
            context.view_layer.as_pointer(),ob.as_pointer(),volume_id or visible_item(context.scene)['id'])


def prepare(context,ob,projection,group):
    import gpu
    from . import scalar_encoding, volumes, modes
    scene=context.scene;key=entry_key(context,ob,group.get('frelled_volume_id'))
    opaque=modes.current(scene)=='2D'
    stamp=geometry_stamp(ob)
    entry=_entries.get(key)
    if entry and entry['stamp']!=stamp:
        if (opaque and entry.get('opaque') and entry['stamp'][0]==stamp[0]
                and entry['stamp'][1][0][1]==stamp[1][0][1]):
            entry['renderer'].update_plane(production_slices(ob,world=False)[0][0])
            entry['stamp']=stamp
        else:
            release(key);entry=None
    if entry is None:
        item=visible_item(scene)
        volume_id=item['id'] if volumes.multiple(scene) else None
        velocity=scene.frelled.velocity_enabled and not volumes.multiple(scene) and not opaque
        continuous=opaque or velocity or scalar_encoding.format_for(item['manifest']) in ('TIFF32','EXR32')
        # Reject oversized planes before copying their pixels into host memory.
        material=next(m for m in ob.data.materials if volume_id is None or m.get('frelled_volume_id')==volume_id)
        image=next(n.image for n in material.node_tree.nodes if n.type=='TEX_IMAGE')
        count=1 if opaque else len(item['manifest']['projections'][projection])
        layout(*image.size,count,min(max(4096,*image.size),gpu.capabilities.max_texture_size_get()))
        reduction=not opaque and scene.frelled.intensity_shading!='ACCUMULATION'
        if reduction:
            from . import projection_data,projection_gpu
            renderer=projection_gpu.Renderer(*projection_data.slices(ob,item,projection),
                item['manifest']['settings'],scalar_encoding.format_for(item['manifest']))
        else:
            from .slice_gpu import production_spectral
            renderer=Renderer(*production_slices(ob,world=False,volume_id=volume_id),continuous=continuous,opaque=opaque,
                spectral_coords=production_spectral(ob) if velocity else None)
        entry=dict(renderer=renderer,stamp=stamp,scene=scene,token=scene.get('frelled_dataset'),
                   projection=projection,lookup=None,reduction=reduction,opaque=opaque)
        _entries[key]=entry
    if entry['renderer'].continuous:
        entry['renderer'].float_transfer(group)
        return entry
    signature=(group.as_pointer(),group.get('frelled_lookup_signature'))
    if entry['lookup']!=signature:
        image=group.nodes['Transfer lookup'].image
        rgba=np.empty(256*256*4,np.float32);image.pixels.foreach_get(rgba)
        entry['renderer'].transfer(rgba);entry['lookup']=signature
    return entry


def suppress(scene):
    for _, ob in projection_objects(scene):
        if MARKER not in ob:
            ob[MARKER]=ob.display_type
            _suppressed[ob.as_pointer()]=ob
        if ob.hide_select and ob.mode != 'EDIT':
            ob.display_type='BOUNDS'  # Retain the cheaper native path for locked meshes.
        else:
            ob.display_type=ob[MARKER]
            native_fits.set_hidden(ob, True)


def suppressed(ob, group=None):
    if MARKER not in ob:
        return False
    if ob.hide_select and ob.mode != 'EDIT':
        return ob.display_type=='BOUNDS'
    hidden = native_fits.hidden(group) if group is not None else all(native_fits.hidden(g) for g in native_fits.groups(ob))
    return ob.display_type==ob[MARKER] and hidden


def request_fallback(scene,message):
    """Ask outside the draw callback. Cancel retains the last working GPU mode."""
    from uuid import uuid4
    pointer=scene.as_pointer()
    key=(scene.get('frelled_dataset'),scene.frelled.intensity_shading,message)
    clear_scene(scene)
    suppress(scene)
    set_status(scene,'Direct GPU unavailable: '+message)
    if pointer in _pending_fallbacks or _dismissed_fallbacks.get(pointer)==(key[0],message):
        return
    previous=_last_methods.get(pointer)
    request=dict(id=uuid4().hex,key=key,scene=scene,message=message)
    _pending_fallbacks[pointer]=request
    # A rejected shading change returns to the last successfully drawn method.
    # If there is no usable predecessor, keep FITS suppressed instead of silently
    # drawing its Eevee materials under a Direct GPU selection.
    if previous and previous[0]==key[0] and previous[1]!=key[1]:
        scene.frelled.intensity_shading=previous[1]
    def prompt():
        if _pending_fallbacks.get(pointer) is not request:
            return None
        views=scene_views(scene)
        if views:
            window,area=views[0]
            region=next((r for r in area.regions if r.type=='WINDOW'),None)
            with bpy.context.temp_override(window=window,area=area,region=region):
                bpy.ops.frelled.gpu_fallback('INVOKE_DEFAULT',request_id=request['id'])
        return None
    bpy.app.timers.register(prompt,first_interval=.1)


def resolve_fallback(scene,request_id,accept):
    pointer=scene.as_pointer()
    request=_pending_fallbacks.get(pointer)
    if not request or request['id']!=request_id:
        return False
    del _pending_fallbacks[pointer]
    if scene.get('frelled_dataset')!=request['key'][0] or scene.frelled_encoding.renderer!='GPU':
        return False
    if accept:
        reason = {
            'Half precision textures use Eevee':'half',
            'Use "Material Preview" or "Rendered" in every scene viewport':'shading',
            'VR uses Eevee':'vr',
        }.get(request['message'])
        approximate = bool(scene.get('frelled_gpu_approximate_colour'))
        scene.frelled_encoding.renderer='EEVEE'
        scene.frelled.intensity_shading='ACCUMULATION'
        if reason:
            from . import renderer_return
            renderer_return.remember(scene, reason, approximate)
    else:
        _dismissed_fallbacks[pointer]=(request['key'][0],request['message'])
    redraw()
    return True


def inactive(scene,reason):
    if reason in ('All volumes are hidden','FITS display is hidden'):
        message = ('Direct GPU (all volumes hidden)' if reason == 'All volumes are hidden'
                   else 'Direct GPU (FITS hidden)')
        if status(scene) != message:
            restore(scene)
            set_status(scene,message)
    elif reason in {'Load a FITS cube','Image capture uses Eevee','Background rendering uses Eevee',
                    'Preparing FITS display uses Eevee','No 3D viewport is open',
                    'Cube geometry is not ready','Cube appearance is not ready','Colour lookup is not ready'}:
        clear_scene(scene)
        set_status(scene,'Eevee: '+reason)
    else:
        request_fallback(scene,reason)


def draw():
    context=bpy.context;scene=context.scene
    if not scene or not scene.get('frelled_viewer') or not hasattr(scene,'frelled_encoding') or not context.region_data:
        return
    if scene.frelled_encoding.renderer!='GPU':
        return
    if _paused.get(scene.as_pointer()):
        return  # Explicit export passes own the camera, suppression and GPU resources.
    ob,group,reason=eligible(scene)
    if reason:
        inactive(scene,reason);return
    if not ob.visible_get(view_layer=context.view_layer,viewport=context.space_data):
        return  # A local view may omit FITS while another view still draws it.
    pointer=scene.as_pointer();failed=_failures.get(pointer)
    if failed and failed==failure_key(scene,ob):
        suppress(scene);set_status(scene,_failure_messages.get(pointer,FAILURE_STATUS));return
    _failures.pop(pointer,None)
    _failure_messages.pop(pointer,None)
    try:
        sources=projection_objects(scene)
        volume_id=group.get('frelled_volume_id')
        current_new=entry_key(context,ob,volume_id) not in _entries
        entry=prepare(context,ob,scene.get('frelled_projection'),group)
        renderer=entry['renderer']
        # Warm one projection per redraw before first activation. Leave native
        # drawing intact during preparation, rather than uploading at each turn.
        if not current_new:
            missing=next(((p,o) for p,o in sources if entry_key(context,o,volume_id) not in _entries),None)
            if missing:
                prepare(context,missing[1],missing[0],group)
        ready=sum(entry_key(context,o,volume_id) in _entries for _,o in sources)
        warming=ready<len(sources)
        if any(not suppressed(o, group) for _,o in sources):
            if warming:
                set_status(scene,f'Preparing Direct GPU: {ready}/{len(sources)} projections')
                context.area.tag_redraw();return
            suppress(scene)
            # This native pass already drew the visible cube. Start custom on
            # the next frame, with every projection suppressed and cached.
            set_status(scene,'Preparing Direct GPU');context.area.tag_redraw();return
        from . import geometry,blender_controls
        if blender_controls.view_updates:
            direction=ob.matrix_world.to_3x3().transposed() @ (context.region_data.view_rotation @ Vector((0,0,1)))
            reverse=direction[geometry.AXES[scene['frelled_projection']]]<0
        else:
            reverse=bool(ob.data.get('reverse_order',False))
        value=scene.render.preview_pixel_size
        factor=int(value) if value.isdigit() and int(value)>0 else 1
        depth_pass=opaque_gpu.prepare(context,legacy=not entry['reduction'] and not entry['opaque'])
        from . import gpu_clipping
        texture=renderer.offscreen(max(1,math.ceil(context.region.width/factor)),
            max(1,math.ceil(context.region.height/factor)),context.region_data.perspective_matrix @ ob.matrix_world,reverse,
            depth_pass=depth_pass,clip_planes=gpu_clipping.cube(context),world=ob.matrix_world,
            **({'mode':scene.frelled.intensity_shading} if entry['reduction'] else {}))
        texture.filter_mode(False);composite(texture,context.window)
        set_status(scene,f'Preparing Direct GPU: {ready}/{len(sources)} projections' if warming else 'Direct GPU (limited occlusion)')
        _last_methods[pointer]=(scene.get('frelled_dataset'),scene.frelled.intensity_shading)
        if warming:
            context.area.tag_redraw()
    except Exception as exc:
        print('FRELLED Direct GPU fallback:',type(exc).__name__,str(exc),flush=True)
        _failures[pointer]=failure_key(scene,ob)
        message=str(exc) if isinstance(exc,ValueError) else 'GPU drawing failed ('+type(exc).__name__+': '+str(exc)+')'
        _failure_messages[pointer]='Direct GPU unavailable: '+message
        request_fallback(scene,message)
        redraw()


@persistent
def dependencies(scene,depsgraph):
    opaque_gpu.invalidate(depsgraph)
    for update in depsgraph.updates:
        data=update.id.original
        if isinstance(data,bpy.types.Object) and isinstance(data.data,bpy.types.Mesh):
            if update.is_updated_geometry and data.data.as_pointer() in _stamps:
                _dirty.add(data.data.as_pointer())
        elif isinstance(data,bpy.types.Mesh):
            if data.as_pointer() in _stamps:
                _dirty.add(data.as_pointer())
        elif isinstance(data,bpy.types.Image) and not data.get('frelled_transfer_lookup'):
            pointer=data.as_pointer()
            for key,entry in list(_entries.items()):
                if any(binding[0]==pointer for binding in entry['stamp'][1]):
                    release(key)


def poll():
    opaque_gpu.prune()
    for pointer,ob in list(_suppressed.items()):
        try:
            if not ob.as_pointer():
                _suppressed.pop(pointer,None)
        except ReferenceError:
            _suppressed.pop(pointer,None)
    if not _entries and not _suppressed and not any(s.get('frelled_viewer') and
            s.frelled_encoding.renderer=='GPU' for s in bpy.data.scenes):
        return .25
    live={(w.scene.as_pointer(),w.as_pointer(),r.as_pointer(),w.view_layer.as_pointer())
          for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type=='VIEW_3D'
          for r in a.regions if r.type=='WINDOW'}
    for key,entry in list(_entries.items()):
        if key[:4] not in live or entry['token']!=entry['scene'].get('frelled_dataset'):
            release(key)
    windows={w.as_pointer() for w in bpy.context.window_manager.windows}
    for key in list(_compositors):
        if key not in windows:
            del _compositors[key]
    claimed={key[4] for key in _entries}
    claimed.update(ob.as_pointer() for scene in bpy.data.scenes if scene.get('frelled_viewer') and
        scene.frelled_encoding.renderer=='GPU' and status(scene).startswith('Direct GPU unavailable:')
        for _,ob in projection_objects(scene))
    for ob in list(bpy.data.objects):
        if MARKER in ob and ob.as_pointer() not in claimed:
            native_fits.set_hidden(ob, False)
            ob.display_type=ob[MARKER];del ob[MARKER];_suppressed.pop(ob.as_pointer(),None)
    for scene in bpy.data.scenes:
        if not scene.get('frelled_viewer'):
            continue
        if _paused.get(scene.as_pointer()):
            continue  # Keep prepared exports between asynchronous animation frames.
        if scene.frelled_encoding.renderer!='GPU':
            if _entries or _suppressed:
                clear_scene(scene)
            continue
        isolate_copy(scene)
        ob,group,reason=eligible(scene)
        if reason:
            inactive(scene,reason)
        elif _statuses.get(scene.as_pointer(),'').startswith('Eevee:') and not _failures.get(scene.as_pointer()):
            set_status(scene,'Preparing Direct GPU')
        if status(scene).startswith('Preparing Direct GPU'):
            redraw()  # Continue preparation even while the user is not navigating.
    return .25


@contextmanager
def suspended(scene):
    pointer=scene.as_pointer()
    _paused[pointer]=_paused.get(pointer,0)+1
    restore(scene)
    try:
        yield
    finally:
        count=_paused.get(pointer,1)-1
        if count:
            _paused[pointer]=count
        else:
            _paused.pop(pointer,None)
        redraw()


def dispose_dataset(token):
    for key,entry in list(_entries.items()):
        if entry['token']==token:
            restore(entry['scene']);release(key)
    for mesh in bpy.data.meshes:
        if mesh.get('frelled_owner')==token:
            pointer=mesh.as_pointer();_stamps.pop(pointer,None);_stamp_modes.pop(pointer,None);_dirty.discard(pointer)


@persistent
def before_save(_):
    restore()


@persistent
def reset(_=None):
    opaque_gpu.reset()
    restore()
    for key in list(_entries):
        release(key)
    _suppressed.clear();_compositors.clear();_dirty.clear();_stamps.clear();_stamp_modes.clear();_failures.clear();_statuses.clear();_paused.clear()
    _failure_messages.clear()
    _last_methods.clear();_pending_fallbacks.clear();_dismissed_fallbacks.clear()


def register():
    global _handle
    reset()
    for handlers,fn in ((bpy.app.handlers.load_pre,reset),(bpy.app.handlers.load_post,reset),
                        (bpy.app.handlers.undo_pre,reset),(bpy.app.handlers.undo_post,reset),
                        (bpy.app.handlers.redo_pre,reset),(bpy.app.handlers.redo_post,reset),
                        (bpy.app.handlers.save_pre,before_save),(bpy.app.handlers.depsgraph_update_post,dependencies)):
        handlers.append(fn)
    if not bpy.app.background:
        _handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_VIEW')
        bpy.app.timers.register(poll,first_interval=.25,persistent=True)


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle,'WINDOW');_handle=None
    if bpy.app.timers.is_registered(poll):
        bpy.app.timers.unregister(poll)
    for handlers,fn in ((bpy.app.handlers.load_pre,reset),(bpy.app.handlers.load_post,reset),
                        (bpy.app.handlers.undo_pre,reset),(bpy.app.handlers.undo_post,reset),
                        (bpy.app.handlers.redo_pre,reset),(bpy.app.handlers.redo_post,reset),
                        (bpy.app.handlers.save_pre,before_save),(bpy.app.handlers.depsgraph_update_post,dependencies)):
        if fn in handlers:
            handlers.remove(fn)
    reset()
