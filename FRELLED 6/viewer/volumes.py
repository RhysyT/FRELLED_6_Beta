"""Independent sources and appearances, with a staged interleaved assembly."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace
import uuid
from array import array
import bpy
from . import geometry, modes, sampling, cache, spectral, progress, components
from . import image_variants

_cached = {}
updating = False


def entries(scene):
    raw = scene.get('frelled_volumes', '[]')
    key = scene.as_pointer()
    if key not in _cached or _cached[key][0] != raw:
        _cached[key] = (raw, json.loads(raw))
    return _cached[key][1]


def write(scene, values):
    raw = json.dumps(values)
    scene['frelled_volumes'] = raw
    scene['frelled_volumes_version'] = 1
    _cached[scene.as_pointer()] = (raw, values)
    if values and scene.get('frelled_main_volume') not in {v['id'] for v in values}:
        scene['frelled_main_volume'] = values[0]['id']


def multiple(scene):
    return len(entries(scene)) > 1


def active(scene):
    items = entries(scene)
    return next((v for v in items if v['id'] == scene.get('frelled_active_volume')), items[0] if items else None)


def ensure(scene):
    """Adopt old single viewers in place; scalar ownership survives mesh replacement."""
    if entries(scene) or not scene.get('frelled_dataset'):
        return
    manifest = modes.manifest(scene)
    banks = json.loads(scene.get('frelled_display_banks', '{}'))
    banks[modes.current(scene)] = modes.snapshot(scene)
    defaults = modes.snapshot(scene)
    for prefix in ('live','colour'):
        for suffix in ('low','high'):
            defaults.setdefault(prefix+'_'+suffix,manifest['settings'][suffix])
    for mode in ('3D', '2D'):
        banks[mode] = dict(defaults, **banks.get(mode,{}))
    item = dict(id=uuid.uuid4().hex, source_token=uuid.uuid4().hex,
                name=Path(manifest['source']).name, manifest=manifest, banks=banks, visible=True,
                source_identity=cache.identity(manifest['source']) if Path(manifest['source']).is_file() else None)
    token = scene['frelled_dataset']
    for image in bpy.data.images:
        if (image.get('frelled_owner') == token and image.filepath
                and not image.get('frelled_palette') and not image.get('frelled_controls')
                and not image.get('frelled_velocity_palette')):
            image['frelled_owner'] = item['source_token']
    for group in bpy.data.node_groups:
        if group.get('frelled_owner') == token:
            group['frelled_volume_id'] = item['id']
    geometry.clear_image_lookup(token)
    write(scene, [item])
    scene['frelled_active_volume'] = item['id']
    refresh_rows(scene)


def stash(scene):
    item = active(scene)
    if item:
        item['banks'][modes.current(scene)] = modes.snapshot(scene)
        write(scene, entries(scene))


def colour_modes(scene, item):
    """Older viewers infer first use from their retained mode geometry."""
    return item.setdefault('colour_modes', [m for m in ('3D', '2D') if modes.ready(scene, m)])


def prepare_mode_colour(scene, target):
    """Seed only a never-used mode's scheme from the current live choice."""
    stash(scene)
    for item in entries(scene):
        if target not in colour_modes(scene, item):
            item['banks'][target]['scheme'] = item['banks'][modes.current(scene)]['scheme']
    if entries(scene):
        write(scene, entries(scene))
        scene['frelled_display_banks'] = json.dumps(active(scene)['banks'])


def mark_mode_colour(scene):
    for item in entries(scene):
        used = colour_modes(scene, item)
        if modes.current(scene) not in used:
            used.append(modes.current(scene))
    if entries(scene):
        write(scene, entries(scene))


def refresh_rows(scene):
    global updating
    updating = True
    try:
        props = scene.frelled
        items = entries(scene)
        ids = [item['id'] for item in items]
        # Blender can select a list row during the same click as its eye button.
        # Keep its RNA item alive until the click has finished.
        if [row.volume_id for row in props.volume_items] != ids:
            props.volume_items.clear()
            for volume_id in ids:
                props.volume_items.add().volume_id = volume_id
        for row, item in zip(props.volume_items, items):
            if row.name != item['name']:
                row.name = item['name']
            if row.visible != item['visible']:
                row.visible = item['visible']
        selected = scene.get('frelled_active_volume')
        index = ids.index(selected) if selected in ids else 0
        if props.volume_index != index:
            props.volume_index = index
    finally:
        updating = False


def select(scene, index):
    if updating or modes.updating:
        return
    from . import jobs
    if jobs.active or modes.active_build:
        refresh_rows(scene)
        return
    items = entries(scene)
    if not 0 <= index < len(items):
        return
    geometry.set_appearance(scene)
    stash(scene)
    scene['frelled_active_volume'] = items[index]['id']
    activate(scene)


def activate(scene):
    item = active(scene)
    if not item:
        return
    modes.restore(scene, item['banks'][modes.current(scene)])
    scene['frelled_display_banks'] = json.dumps(item['banks'])
    p = scene.frelled
    file_item = components.main(scene, entries(scene)) if components.enabled(scene) else item
    from .analysis import set_display_path
    set_display_path(scene, file_item['manifest']['source'])
    p.data_min = file_item['manifest']['settings']['low']; p.data_max = file_item['manifest']['settings']['high']
    p.sparse_factor = item['manifest'].get('sparse_factor', 0)
    for axis in sampling.AXIS:
        setattr(p, 'import_' + axis.lower(), axis in item['manifest']['projections'])
    geometry.set_appearance(scene)
    refresh_rows(scene)


def exclusive(scene):
    return ((scene.frelled_encoding.renderer == 'GPU' or scene.frelled.blink_mode) and modes.current(scene) == '3D'
            and not components.enabled(scene))


def enforce_blink(scene):
    items = entries(scene)
    if not exclusive(scene) or sum(bool(v['visible']) for v in items) <= 1:
        return
    prefer_visible(items, scene.get('frelled_active_volume'))
    write(scene, items)
    update_all(scene)
    refresh_rows(scene)
    geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative')))


def blink_changed(props, context):
    scene = props.id_data
    if scene.frelled_encoding.renderer == 'GPU':
        props['blink_mode'] = True
    if not modes.updating:
        stash(scene)
        enforce_blink(scene)


def prefer_visible(items, preferred):
    """Keep the preferred visible volume, or the first visible one in list order."""
    shown = [item for item in items if item['visible']]
    if len(shown) > 1:
        keep = next((item for item in shown if item['id'] == preferred), shown[0])
        for item in shown:
            item['visible'] = item is keep


def visibility(scene, volume_id, visible):
    if updating:
        return
    item = next((v for v in entries(scene) if v['id'] == volume_id), None)
    if item:
        item['visible'] = bool(visible)
        if visible and exclusive(scene):
            prefer_visible(entries(scene), volume_id)
        write(scene, entries(scene))
        # Preserve pending active edits before refreshing the other groups.
        stash(scene)
        update_all(scene)
        refresh_rows(scene)
        geometry.apply_projection(scene, scene.get('frelled_projection', 'XY'), bool(scene.get('frelled_negative', False)))


def update_group(group, item, mode, count, companion_visible=False, *, scene):
    from . import shader_transfer, display_parameters, velocity
    from .transfer import coordinates, display_parameters as log_parameters
    values = item['banks'][mode]
    settings = image_variants.effective(item, mode)['settings']
    p = SimpleNamespace(**values)
    if group.get('frelled_appearance_version')!=6:
        geometry.appearance_group(group['frelled_owner'],p,group,opaque=bool(group.get('frelled_opaque')))
    low, high = coordinates(settings, values['live_low'], values['live_high'], p.log_scale)
    clog = p.colour_log if p.independent_colours else p.log_scale
    prefix = 'colour' if p.independent_colours else 'live'
    clow, chigh = coordinates(settings, values[prefix+'_low'], values[prefix+'_high'], clog)
    shader_transfer.configure(group, settings, p.log_scale, clog)
    token = group['frelled_owner']
    geometry.set_palette(group, token, p.scheme)
    velocity.palette(group, token, p.velocity_scheme)
    display_parameters.update(group, [low,high,clow,chigh,p.opacity*float(item['visible'] and not item.get('images_missing', False)),
        p.clip_alpha,p.contrast,.5+p.brightness,*p.base_colour,float(p.affect_transparency),
        float(p.scheme!='GREY'),float(p.velocity_enabled and count==1),item['manifest']['shape'][0],float(companion_visible)]
        + log_parameters(values['live_low'],values['live_high'],p.log_scale)
        + log_parameters(values[prefix+'_low'],values[prefix+'_high'],clog))
    from . import lookup_transfer
    lookup_transfer.update(scene, group, image_variants.effective(item, mode), p, count=count,
                           visible=item['visible'] and not item.get('images_missing', False))


def update_all(scene):
    items = {v['id']:v for v in entries(scene)}
    for group in bpy.data.node_groups:
        if group.get('frelled_owner') == scene.get('frelled_dataset') and group.get('frelled_volume_id') in items:
            companion = items.get(group.get('frelled_colour_component'))
            update_group(group, items[group['frelled_volume_id']], group.get('frelled_mode','3D'), len(items),
                         companion is not None and companion['visible'], scene=scene)


def validate(item):
    """Retained sources must still identify the data being assembled."""
    manifest = item['manifest']
    if item.get('source_identity') != cache.identity(manifest['source']):
        raise ValueError('Source changed; reload this volume first: ' + item['name'])
    for axis, paths in manifest['projections'].items():
        # A resolved projection always comes from one cache directory.
        cache.validate_projection(Path(paths[0]).parent, manifest, axis)


def prepare(job):
    """Resolve a common grid without generating images for other entries."""
    from . import jobs
    scene = job['scene']
    ensure(scene)
    stash(scene)
    items = copy.deepcopy(entries(scene))
    incoming = job['manifest']
    old = active(scene)
    if components.enabled(scene):
        if job.get('volume_action') == 'component_reload':
            old = next(v for v in items if v['id'] != components.main(scene, items)['id'])
        elif job.get('volume_action') != 'add':
            old = components.main(scene, items)
    adding = job.get('volume_action') == 'add'
    replacing = None if adding else old
    if items and (adding or len(items)>1) and set(incoming['projections']) != set(job['imports']):
        raise ValueError('Every requested projection must be available for each volume.')
    if replacing:
        items = [v for v in items if v['id'] != replacing['id']]
    for item in items:
        previous = item['manifest']
        validate(item)
        if previous['shape'] != incoming['shape']:
            raise ValueError('Volumes must be aligned on identical pixel/channel dimensions.')
        if previous['indices'] != incoming['indices']:
            request = dict(source=previous['source'], source_identity=item['source_identity'],
                exporter=cache.exporter_id(), settings=previous['settings'], sparse_factor=incoming.get('sparse_factor',0),
                storage=cache.scalar_encoding.format_for(previous))
            if job.get('workflow') == 'preview' and job['mode'] == '2D':
                request['indices'] = incoming['indices']
            from . import asset_store, project_assets
            found = asset_store.resolve(project_assets.cubes(scene), request, job['imports'], exact_log=True)
            if not found or found['indices'] != incoming['indices']:
                raise ValueError('Matching cached slices are unavailable for ' + item['name'] + '. Keep the current common sampling or export those slices first.')
            previous_item = copy.deepcopy(item)
            item['manifest'] = found
            image_variants.assign(item, found, job['mode'], job.get('separate', False), previous_item)
    banks = copy.deepcopy(replacing['banks']) if replacing else {m:modes.snapshot(scene) for m in ('3D','2D')}
    banks[job['mode']] = modes.snapshot(scene)
    for mode, values in banks.items():
        for prefix in ('live', 'colour'):
            for suffix in ('low', 'high'):
                values.setdefault(prefix+'_'+suffix, incoming['settings'][suffix])
        if adding and job.get('workflow')!='preview':
            values.update(velocity_enabled=False, colours_initialized=False)
            if mode=='2D':values['opacity']=.75
    # Reuse scalar images for the same cache, including duplicate source entries.
    source_token = next((v['source_token'] for v in entries(scene)
                         if v['manifest']['source']==incoming['source'] and v['manifest']['settings']==incoming['settings']
                         and v['manifest'].get('encoding') == incoming.get('encoding')
                         and v.get('source_identity')==job['request']['source_identity']), uuid.uuid4().hex)
    item = dict(id=replacing['id'] if replacing else uuid.uuid4().hex, source_token=source_token,
        source_identity=job['request']['source_identity'],
        name=replacing['name'] if replacing and replacing['manifest']['source']==incoming['source'] else Path(incoming['source']).name,
        manifest=incoming,banks=banks,visible=replacing['visible'] if replacing else True)
    item['colour_modes'] = (list(colour_modes(scene, replacing))
        if replacing and replacing['manifest']['source'] == incoming['source'] else [job['mode']])
    image_variants.assign(item, incoming, job['mode'], job.get('separate', False), replacing)
    if replacing and replacing.get('overlay_initialized'):
        item['overlay_initialized']=True
    if replacing:
        index = next(i for i,v in enumerate(entries(scene)) if v['id']==replacing['id'])
        items.insert(index,item)
    else:
        items.append(item)
    if len(items)>1:
        for v in items:
            if not v.get('overlay_initialized'):
                v['banks']['2D']['opacity']=.75
                v['overlay_initialized']=True
    job['entries']=items
    job['active_volume']=item['id']
    if job.get('workflow')=='preview' and active(scene):job['active_volume']=active(scene)['id']
    job['manifest']=items[0]['manifest']  # Common geometry/timeline descriptor.


def clean_sources(scene, candidates):
    keep = {v['source_token'] for other in bpy.data.scenes for v in entries(other)}
    for token in set(candidates)-keep:
        geometry.dispose_dataset(token)


def build(scene, items, token, mode, component=None):
    """One mesh per projection, physical-depth ordering with stable list ties."""
    created=[]
    def track(kind, block):
        geometry.owned(block,token);block['frelled_mode']=mode;created.append((kind,block));return block
    manifest=items[0]['manifest'];count=len(items)
    paired = (components.enabled(scene, mode) if component is None else component) and mode == '3D' and count == 2
    primary = items.index(components.main(scene, items))
    secondary = 1-primary if paired else None
    try:
        groups=[]
        for item in items:
            before={im.as_pointer() for im in bpy.data.images}
            group=track('node_groups',geometry.appearance_group(token,SimpleNamespace(**item['banks'][mode]),opaque=mode=='2D' and count==1))
            group['frelled_volume_id']=item['id'];groups.append(group)
            if paired and len(groups)-1 == primary:
                group['frelled_colour_component'] = items[secondary]['id']
            update_group(group,item,mode,count,paired and items[secondary]['visible'],scene=scene)
            created.extend(('images',im) for im in bpy.data.images if im.as_pointer() not in before)
        for axis, paths in manifest['projections'].items():
            coll=track('collections',bpy.data.collections.new('FRELLED '+mode+' '+axis));coll['projection']=axis
            scene.collection.children.link(coll);coll.hide_viewport=coll.hide_render=True
            mesh=track('meshes',bpy.data.meshes.new('FRELLED '+mode+' '+axis));mesh['frelled_coordinates']=3
            ob=track('objects',bpy.data.objects.new('FRELLED '+mode+' '+axis,mesh));coll.objects.link(ob)
            frame=modes.frame_for(scene,axis) if scene.get('frelled_dataset') and axis in modes.manifest(scene)['projections'] else max(1,(len(paths)+1)//2)
            frame=min(frame,len(paths));ob['frelled_frame']=frame
            sequence=range(len(paths)) if mode=='3D' else [frame-1]
            records=[(i,v) for i in sequence for v in ([primary] if paired else reversed(range(count)))]
            points=[p for i,v in records for p in geometry.vertices(axis,manifest['indices'][axis][i] if mode=='3D' else 0,manifest['shape'])]
            mesh.from_pydata(points,[],[(4*i,4*i+1,4*i+2,4*i+3) for i in range(len(records))])
            uv=mesh.uv_layers.new(name='SliceUV');uv.data.foreach_set('uv',array('f',[c for _ in records for pair in geometry.UVS for c in pair]))
            for face,(i,v) in enumerate(records):
                item=items[v];im=geometry.dataset_image(item['source_token'],item['manifest']['projections'][axis][i],created,scene=scene)
                mat=track('materials',geometry.material(None,token,groups[v],manifest['indices'][axis][i],image=im))
                if paired:
                    other=items[secondary]
                    colour_image=geometry.dataset_image(other['source_token'],other['manifest']['projections'][axis][i],created,scene=scene)
                    components.material(mat,groups[primary],groups[secondary],colour_image)
                mat['frelled_volume_id']=item['id'];mat['frelled_volume_order']=v
                mesh.materials.append(mat);mesh.polygons[face].material_index=face
                if face%16==15 or face+1==len(records):yield f'Preparing {axis}: {face+1}/{len(records)}'
            mesh['frelled_interleaved']=True
            spectral.coordinates(ob,axis,mode,manifest)
            spectral.transform(ob,axis,mode,manifest,scene.frelled.spectral_stretch)
            yield 'Preparing '+mode+' '+axis
        from . import gpu_preparation
        yield from gpu_preparation.textures(scene,token,[b for k,b in created if k=='images'])
    except BaseException:
        # Only resources created by this generator; never dispose its shared source token.
        for kind in ('objects','collections','meshes','materials','node_groups','images'):
            blocks=[b for k,b in created if k==kind and (kind!='images' or b.users<=int(b.use_fake_user))]
            if blocks:bpy.data.batch_remove(ids=blocks)
        for item in items:geometry.clear_image_lookup(item['source_token'])
        raise


def structural(scene, action, component=None):
    """Stage structural changes, retaining paired 3D displays on list reorder."""
    from . import jobs
    if jobs.active or modes.active_build or bpy.app.is_job_running('RENDER'):
        raise ValueError('Wait for the current operation to finish.')
    ensure(scene);stash(scene);items=copy.deepcopy(entries(scene));item=active(scene)
    if action == 'component':
        if modes.current(scene) != '3D':
            raise ValueError('Multi component is available only in 3D.')
        if component and len(items)>2:
            raise ValueError('Remove additional files until only one remains before enabling Multi component.')
        if not items:
            scene['frelled_components']=bool(component)
            return
    if not item:return
    index=next(i for i,v in enumerate(items) if v['id']==item['id'])
    if action=='remove':
        if len(items)==1:
            modes.pause(scene)
            if modes.current(scene)=='2D':modes.leave_timeline(scene)
            token=scene.get('frelled_dataset')
            write(scene,[])
            for key in ('frelled_dataset','frelled_manifest','frelled_active_volume','frelled_slice_frames','frelled_slice_error'):
                scene.pop(key,None)
            geometry.dispose_dataset(token)
            clean_sources(scene,[item['source_token']])
            refresh_rows(scene)
            progress.status(scene,'No volumes loaded')
            return
        items.pop(index);selected=items[min(index,len(items)-1)]['id']
    elif action == 'component':
        selected=components.main(scene,items)['id']
    else:
        other=index+(-1 if action=='up' else 1)
        if not 0<=other<len(items):return
        items[index],items[other]=items[other],items[index];selected=item['id']
        if components.enabled(scene):
            # Opacity/colour roles are keyed by ID, independent of list order.
            write(scene, items)
            # A cached 2D view still uses list order for coincident overlays.
            order = {v['id']: i for i, v in enumerate(items)}
            for coll in scene.collection.children:
                if coll.get('frelled_owner') != scene.get('frelled_dataset') or coll.get('frelled_mode') != '2D':
                    continue
                for ob in coll.objects:
                    mesh = ob.data
                    materials = sorted(mesh.materials, key=lambda mat: -order[mat['frelled_volume_id']])
                    mesh.materials.clear()
                    for mat in materials:
                        mat['frelled_volume_order'] = order[mat['frelled_volume_id']]
                        mesh.materials.append(mat)
                    for face in mesh.polygons:
                        face.material_index = face.index
                    mesh.update()
            refresh_rows(scene)
            return
    for v in items:validate(v)
    modes.pause(scene)
    job=dict(scene=scene,token=uuid.uuid4().hex,entries=items,active_volume=selected,
        volume_action=action,mode=modes.current(scene),manifest=items[0]['manifest'],
        exports=[],imports=list(items[0]['manifest']['projections']),coverage=None,
        process=None,tree=None,log=None,operation='assembly')
    if action == 'component':job['component']=bool(component)
    job['builder']=build(scene,items,job['token'],job['mode'],component=component);jobs.active=job
    progress.status(scene,'Preparing volume list...')


def commit(job):
    for item in job['entries']:
        if job.get('volume_action') == 'mode_switch':
            continue
        if job.get('volume_action') == 'preview_3d' and not Path(item['manifest']['source']).is_file():
            continue  # Mode switching can use validated images without the FITS source.
        if item.get('source_identity') != cache.identity(item['manifest']['source']):
            raise ValueError('Source changed during construction: ' + item['name'])
    scene=job['scene'];old_entries=copy.deepcopy(entries(scene));old_token=scene.get('frelled_dataset')
    state={k:scene[k] for k in scene.keys() if k.startswith('frelled_')}
    appearance=modes.snapshot(scene);timeline={k:getattr(scene,k) for k in modes.TIMELINE_FIELDS}
    previous_mode, previous_renderer = modes.current(scene), scene.frelled_encoding.renderer
    stretch=scene.frelled.spectral_stretch
    file_fields=('filepath','data_min','data_max','sparse_factor','import_xy','import_xz','import_zy')
    draft={k:getattr(scene.frelled,k) for k in file_fields}
    from . import loading_shortcuts
    shortcut_settings=loading_shortcuts.settings(scene.frelled) if job.get('workflow') else None
    lock=scene.render.use_lock_interface
    try:
        if job.get('workflow')=='auto':loading_shortcuts.apply_auto(job)
        if 'target_mode' in job:
            if modes.current(scene) == '2D':
                modes.leave_timeline(scene)
            scene['frelled_mode'] = job['target_mode']
            scene['frelled_slice_frames'] = json.dumps(job['slice_frames'])
        if job.get('operation') != 'assembly' or job.get('volume_action') == 'preview_3d':
            scene['frelled_2d_preview'] = False
        scene['frelled_dataset']=job['token'];scene['frelled_manifest']=json.dumps(job['manifest'])
        scene['frelled_transfer_controls'] = 1
        if 'component' in job:scene['frelled_components']=job['component']
        if exclusive(scene):
            prefer_visible(job['entries'], job['active_volume'])
        write(scene,job['entries']);scene['frelled_active_volume']=job['active_volume']
        if len(old_entries)<=1 and len(job['entries'])==1 and job.get('volume_action')=='reload':
            scene.frelled.spectral_stretch=spectral.cube_factor(job['manifest']['shape'])
            scene['frelled_slice_frames']='{}'
        available=job['manifest']['projections']
        if scene.get('frelled_projection') not in available:scene['frelled_projection']=next(iter(available))
        scene.pop('frelled_slice_error',None)
        activate(scene)
        if 'texture_rebuild_restore' in job:
            saved_appearance, saved_stretch = job['texture_rebuild_restore']
            modes.restore(scene, saved_appearance)
            scene.frelled.spectral_stretch = saved_stretch
        stash(scene)  # Keep banks consistent with any live limits clamped to the new export range.
        mark_mode_colour(scene)
        if job.get('workflow')=='preview':loading_shortcuts.apply_preview(job)
        update_all(scene);spectral.apply(scene)
        if modes.current(scene)=='2D':
            modes.enter_timeline(scene);scene.frame_set(modes.frame_for(scene,scene['frelled_projection']));modes.sync_slice(scene)
            if scene.get('frelled_slice_error'):raise ValueError('A staged 2D slice could not be activated.')
        geometry.apply_projection(scene,scene['frelled_projection'],bool(scene.get('frelled_negative',False)))
        from . import gpu_preparation
        gpu_preparation.views(scene)
        from . import shared_images
        shared_images.capture(scene)
        if 'target_mode' in job:
            job['mode_status'] = modes.finish_mode_change(scene, previous_mode, previous_renderer,
                job.get('status_before', scene.frelled.status))
    except Exception:
        for k in list(scene.keys()):
            if k.startswith('frelled_') and k not in state:del scene[k]
        for k,v in state.items():scene[k]=v
        scene.frelled_encoding.renderer = previous_renderer
        _cached.pop(scene.as_pointer(),None)
        if shortcut_settings is not None:loading_shortcuts.restore(scene.frelled,shortcut_settings)
        modes.restore(scene,appearance);scene.frelled.spectral_stretch=stretch
        for key in ('live_low','live_high','colour_low','colour_high'):
            if key not in appearance and key in scene.frelled:del scene.frelled[key]
        for k,v in draft.items():
            if k == 'filepath':
                from .analysis import set_display_path
                set_display_path(scene, v)
            else:setattr(scene.frelled,k,v)
        scene.render.use_lock_interface=lock
        for k,v in timeline.items():setattr(scene,k,v)
        refresh_rows(scene);geometry.set_appearance(scene)
        geometry.apply_projection(scene,scene.get('frelled_projection','XY'),bool(scene.get('frelled_negative',False)))
        raise
    geometry.dispose_dataset(old_token)
    clean_sources(scene,[v['source_token'] for v in old_entries])
    if job.get('volume_action') != 'mode_switch':
        from . import recreation
        recreation.loaded(scene)
    if job.get('workflow')=='auto' or not old_entries:
        from .runtime import frame_cube
        frame_cube(scene,job['manifest']['shape'],first_import=job.get('workflow')!='preview')
    if len(old_entries)==len(job['entries'])==1 and job.get('volume_action')=='reload':
        from .runtime import frame_cube
        frame_cube(scene,job['manifest']['shape'])
