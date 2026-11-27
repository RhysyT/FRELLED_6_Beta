"""Optional single-volume viewport rendering, with scene-wide native fallback."""
from contextlib import contextmanager
import hashlib
import math
import bpy
from bpy.app.handlers import persistent
import numpy as np
from mathutils import Vector
from .slice_gpu import Renderer, production_slices,layout
from . import opaque_gpu

MARKER='_frelled_direct_original_display'
FAILURE_STATUS='Eevee: GPU drawing failed. Switch to "Eevee", then "Direct GPU" to retry'
_handle=None
_entries={}
_suppressed={}
_failures={}
_statuses={}
_dirty=set()
_stamps={}
_paused={}
_compositors={}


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
    scene=props.id_data
    clear_scene(scene)
    _failures.pop(scene.as_pointer(),None)
    _statuses.pop(scene.as_pointer(),None)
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


def eligible(scene):
    """Return one source object/group, or an astronomer-facing fallback reason."""
    from . import modes,volumes,component_visibility,figure_preview,jobs,gpu_preparation
    if not scene.get('frelled_viewer') or not scene.get('frelled_dataset'):
        return None,None,'Load a FITS cube'
    if _paused.get(scene.as_pointer()):
        return None,None,'Image capture uses Eevee'
    if bpy.app.background:
        return None,None,'Background rendering uses Eevee'
    if jobs.active or modes.active_build or gpu_preparation.drawing:
        return None,None,'Preparing FITS display uses Eevee'
    if scene.render.engine!='BLENDER_EEVEE':
        return None,None,'Select the Eevee render engine'
    if modes.current(scene)!='3D' or scene.get('frelled_2d_preview'):
        return None,None,'2D display uses Eevee'
    if not scene.frelled.show_fits or not component_visibility.group_visible(scene,'fits'):
        return None,None,'FITS display is hidden'
    items=volumes.entries(scene)
    if len(items)!=1 or scene.get('frelled_components'):
        return None,None,'Multiple volumes and paired components use Eevee'
    if not items[0]['visible'] or items[0].get('images_missing'):
        return None,None,'FITS images are hidden or unavailable'
    if scene.frelled_encoding.half:
        return None,None,'Half precision textures use Eevee'
    if scene.frelled.velocity_enabled:
        return None,None,'Velocity colouring uses Eevee'
    v=scene.view_settings
    if getattr(v,'use_white_balance',False) or getattr(v,'use_curve_mapping',False):
        return None,None,'Colour curves and white balance use Eevee'
    if (v.view_transform!='Standard' or v.look!='None' or v.exposure!=0 or v.gamma!=1
            or scene.display_settings.display_device!='sRGB'):
        return None,None,'Use "Standard", "Look" set to "None", "Exposure" 0 and "Gamma" 1 with "sRGB"'
    views=scene_views(scene)
    if not views:
        return None,None,'No 3D viewport is open'
    if bpy.types.XrSessionState.is_running(bpy.context):
        return None,None,'VR uses Eevee'
    for window,area in views:
        space=area.spaces.active
        if space.shading.type not in {'MATERIAL','RENDERED'}:
            return None,None,'Use "Material Preview" or "Rendered" in every scene viewport'
        if (space.region_3d.use_clip_planes or figure_preview.target(scene,space,window.view_layer)):
            return None,None,'Clipped views use Eevee'
    sources=objects(scene)
    if len(sources)!=1:
        return None,None,'Cube geometry is not ready'
    ob=sources[0]
    if not any(ob.visible_get(view_layer=window.view_layer,viewport=area.spaces.active) for window,area in views):
        return None,None,'FITS geometry is hidden'
    if len(ob.users_scene)>1:
        return None,None,'Shared scene objects use Eevee'
    mat=ob.data.materials[0] if ob.data.materials else None
    if mat is None or not mat.use_nodes:
        return None,None,'Cube appearance is not ready'
    groups={n.node_tree for n in mat.node_tree.nodes if n.type=='GROUP' and n.node_tree
            and n.node_tree.get('frelled_appearance_version')==6}
    if len(groups)!=1:
        return None,None,'Cube appearance is not ready'
    group=groups.pop()
    if not group.get('frelled_lookup_active'):
        return None,None,'This encoding or appearance uses Eevee'
    texture=group.nodes.get('Transfer lookup')
    image=texture.image if texture else None
    if image is None:
        return None,None,'Colour lookup is not ready'
    return ob,group,''


def failure_key(scene,ob):
    # Preparing all projections is one operation. A capacity failure must not be
    # retried merely because rotating selects another member of the same dataset.
    return (scene.get('frelled_dataset'),tuple((p,o.data.as_pointer()) for p,o in projection_objects(scene)))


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
    """Only read geometry after a dependency update, not on ordinary navigation."""
    mesh=ob.data;pointer=mesh.as_pointer()
    if pointer not in _stamps or pointer in _dirty:
        coords=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',coords)
        uv=np.empty(len(mesh.loops)*2,np.float32);mesh.uv_layers['SliceUV'].data.foreach_get('uv',uv)
        vertices=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',vertices)
        # Native material-slot reversal preserves each physical face's image.
        bindings=[]
        for face in mesh.polygons:
            mat=mesh.materials[face.material_index]
            im=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
            bindings.append((im.as_pointer(),tuple(im.size),im.use_half_precision))
        _stamps[pointer]=(hashlib.sha256(coords.tobytes()+uv.tobytes()+vertices.tobytes()).digest(),tuple(bindings))
        _dirty.discard(pointer)
    return _stamps[pointer]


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


def entry_key(context,ob):
    return (context.scene.as_pointer(),context.window.as_pointer(),context.region.as_pointer(),
            context.view_layer.as_pointer(),ob.as_pointer())


def prepare(context,ob,projection,group):
    import gpu
    scene=context.scene;key=entry_key(context,ob)
    stamp=geometry_stamp(ob)
    entry=_entries.get(key)
    if entry and entry['stamp']!=stamp:
        release(key);entry=None
    if entry is None:
        image=next(n.image for n in ob.data.materials[ob.data.polygons[0].material_index].node_tree.nodes
                   if n.type=='TEX_IMAGE')
        layout(*image.size,len(ob.data.polygons),min(max(4096,*image.size),gpu.capabilities.max_texture_size_get()))
        renderer=Renderer(*production_slices(ob,world=False))
        entry=dict(renderer=renderer,stamp=stamp,scene=scene,token=scene.get('frelled_dataset'),
                   projection=projection,lookup=None)
        _entries[key]=entry
    signature=(group.as_pointer(),group.get('frelled_lookup_signature'))
    if entry['lookup']!=signature:
        image=group.nodes['Transfer lookup'].image
        rgba=np.empty(256*256*4,np.float32);image.pixels.foreach_get(rgba)
        entry['renderer'].transfer(rgba);entry['lookup']=signature
    return entry


def draw():
    context=bpy.context;scene=context.scene
    if not scene or not hasattr(scene,'frelled_encoding') or not context.region_data:
        return
    if scene.frelled_encoding.renderer!='GPU':
        return
    ob,group,reason=eligible(scene)
    if reason:
        clear_scene(scene);set_status(scene,'Eevee: '+reason);return
    if not ob.visible_get(view_layer=context.view_layer,viewport=context.space_data):
        return  # A local view may omit FITS while another view still draws it.
    pointer=scene.as_pointer();failed=_failures.get(pointer)
    if failed and failed==failure_key(scene,ob):
        restore(scene);set_status(scene,FAILURE_STATUS);return
    _failures.pop(pointer,None)
    try:
        sources=projection_objects(scene)
        current_new=entry_key(context,ob) not in _entries
        entry=prepare(context,ob,scene.get('frelled_projection'),group)
        renderer=entry['renderer']
        # Warm one projection per redraw before first activation. Leave native
        # drawing intact during preparation, rather than uploading at each turn.
        if not current_new:
            missing=next(((p,o) for p,o in sources if entry_key(context,o) not in _entries),None)
            if missing:
                prepare(context,missing[1],missing[0],group)
        ready=sum(entry_key(context,o) in _entries for _,o in sources)
        warming=ready<len(sources)
        if any(MARKER not in o for _,o in sources):
            if warming:
                set_status(scene,f'Preparing Direct GPU: {ready}/{len(sources)} projections')
                context.area.tag_redraw();return
            for _,other in sources:
                if MARKER not in other:
                    other[MARKER]=other.display_type
                    _suppressed[other.as_pointer()]=other
                other.display_type='BOUNDS'
            # This native pass already drew the visible cube. Start custom on
            # the next frame, with every projection suppressed and cached.
            set_status(scene,'Preparing Direct GPU');context.area.tag_redraw();return
        if ob.display_type!='BOUNDS':
            ob.display_type='BOUNDS';context.area.tag_redraw();return
        from . import geometry,blender_controls
        if blender_controls.view_updates:
            direction=ob.matrix_world.to_3x3().transposed() @ (context.region_data.view_rotation @ Vector((0,0,1)))
            reverse=direction[geometry.AXES[scene['frelled_projection']]]<0
        else:
            reverse=bool(ob.data.get('reverse_order',False))
        value=scene.render.preview_pixel_size
        factor=int(value) if value.isdigit() and int(value)>0 else 1
        depth_pass=opaque_gpu.prepare(context)
        texture=renderer.offscreen(max(1,math.ceil(context.region.width/factor)),
            max(1,math.ceil(context.region.height/factor)),context.region_data.perspective_matrix @ ob.matrix_world,reverse,
            depth_pass=depth_pass)
        texture.filter_mode(False);composite(texture,context.window)
        set_status(scene,f'Preparing Direct GPU: {ready}/{len(sources)} projections' if warming else 'Direct GPU (limited occlusion)')
        if warming:
            context.area.tag_redraw()
    except Exception as exc:
        print('FRELLED Direct GPU fallback:',type(exc).__name__,str(exc),flush=True)
        _failures[pointer]=failure_key(scene,ob)
        clear_scene(scene);set_status(scene,FAILURE_STATUS);redraw()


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
    for ob in list(bpy.data.objects):
        if MARKER in ob and ob.as_pointer() not in claimed:
            ob.display_type=ob[MARKER];del ob[MARKER];_suppressed.pop(ob.as_pointer(),None)
    for scene in bpy.data.scenes:
        if not scene.get('frelled_viewer'):
            continue
        if scene.frelled_encoding.renderer!='GPU':
            if _entries or _suppressed:
                clear_scene(scene)
            continue
        isolate_copy(scene)
        ob,group,reason=eligible(scene)
        if reason:
            clear_scene(scene);set_status(scene,'Eevee: '+reason)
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
            pointer=mesh.as_pointer();_stamps.pop(pointer,None);_dirty.discard(pointer)


@persistent
def before_save(_):
    restore()


@persistent
def reset(_=None):
    opaque_gpu.reset()
    restore()
    for key in list(_entries):
        release(key)
    _suppressed.clear();_compositors.clear();_dirty.clear();_stamps.clear();_failures.clear();_statuses.clear();_paused.clear()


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
