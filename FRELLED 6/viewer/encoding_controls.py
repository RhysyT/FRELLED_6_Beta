"""Saved encoding preferences and scene-local FITS scalar texture precision."""
from pathlib import Path
import json
import uuid
import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty, StringProperty
from . import panel_help
from .renderer_transition import Transition, FRELLED_OT_renderer_guard


def configure_image(scene, image):
    half = scene.frelled_encoding.half
    # Packed data may be shared by independently configured scenes.
    if image.use_half_precision != half:
        from . import shared_images
        key = str(Path(bpy.path.abspath(image.filepath)).resolve())
        others = [s for s in bpy.data.scenes if s != scene and hasattr(s, 'frelled_encoding')
                  and s.frelled_encoding.half != half]
        if any(any(key == str(Path(bpy.path.abspath(p)).resolve())
                   for m in shared_images.manifests(s) for paths in m['projections'].values() for p in paths)
               for s in others):
            matching = next((im for im in bpy.data.images if im.filepath
                             and im.use_half_precision == half
                             and str(Path(bpy.path.abspath(im.filepath)).resolve()) == key
                             and bool(im.packed_file) == bool(image.packed_file)), None)
            image = matching if matching is not None else image.copy()
        image.use_half_precision = half
    return image


def half_changed(props, context):
    scene = props.id_data
    from . import shared_images, geometry
    paths = {str(Path(bpy.path.abspath(p)).resolve()) for m in shared_images.manifests(scene)
             for files in m['projections'].values() for p in files}
    replacements = {}
    for image in list(bpy.data.images):
        if image.filepath and str(Path(bpy.path.abspath(image.filepath)).resolve()) in paths:
            replacements[image.as_pointer()] = configure_image(scene, image)
    # Isolate generated collection/object/mesh/material bindings when a copied
    # scene still shares them. Only FITS scalar materials are affected.
    other_objects = {o.as_pointer() for s in bpy.data.scenes if s != scene for o in s.objects}
    other_materials = {mat.as_pointer() for s in bpy.data.scenes if s != scene for ob in s.objects
                       if hasattr(ob.data, 'materials') for mat in ob.data.materials if mat}
    material_copies = {}
    def material(old):
        if not old or not old.node_tree:
            return old
        nodes = [n for n in old.node_tree.nodes if getattr(n, 'image', None)
                 and n.image.as_pointer() in replacements]
        if not nodes:
            return old
        if old.as_pointer() not in material_copies:
            new = old.copy() if old.as_pointer() in other_materials else old
            for node in new.node_tree.nodes:
                im = getattr(node, 'image', None)
                if im and im.as_pointer() in replacements:
                    node.image = replacements[im.as_pointer()]
            material_copies[old.as_pointer()] = new
        return material_copies[old.as_pointer()]
    token = scene.get('frelled_dataset')
    duplicated_token = token and any(s != scene and s.get('frelled_dataset') == token for s in bpy.data.scenes)
    shared_geometry = token and any(
        coll.get('frelled_owner') == token and any(o.as_pointer() in other_objects for o in coll.objects)
        for coll in scene.collection.children)
    local_token = uuid.uuid4().hex if duplicated_token or shared_geometry else token
    groups = {}
    def local_group(group):
        if not group or group.get('frelled_owner') != token or local_token == token:
            return group
        if group.as_pointer() not in groups:
            new = group.copy()
            new['frelled_owner'] = local_token
            groups[group.as_pointer()] = new
            for node in new.nodes:
                if node.type == 'GROUP':
                    node.node_tree = local_group(node.node_tree)
                im = getattr(node, 'image', None)
                if im and im.get('frelled_owner') == token:
                    node.image = im.copy()
                    node.image['frelled_owner'] = local_token
        return groups[group.as_pointer()]
    for coll in list(scene.collection.children):
        if coll.get('frelled_owner') != token or not token:
            continue
        shared = any(o.as_pointer() in other_objects for o in coll.objects)
        if shared:
            local = coll.copy()
            scene.collection.children.unlink(coll)
            scene.collection.children.link(local)
            for old in list(local.objects):
                new = old.copy()
                local.objects.unlink(old)
                local.objects.link(new)
                if old.data:
                    new.data = old.data.copy()
        else:
            local = coll
        for ob in local.objects:
            if local_token != token:
                for block in (local, ob, ob.data):
                    if block and block.get('frelled_owner') == token:
                        block['frelled_owner'] = local_token
            if hasattr(ob.data, 'materials'):
                if ob.data.users > 1:
                    ob.data = ob.data.copy()
                for index, old in enumerate(ob.data.materials):
                    new = material(old)
                    ob.data.materials[index] = new
                    if new and local_token != token:
                        new['frelled_owner'] = local_token
                        for node in new.node_tree.nodes:
                            if node.type == 'GROUP':
                                node.node_tree = local_group(node.node_tree)
    if local_token != token:
        scene['frelled_dataset'] = local_token
    geometry.clear_image_lookup()
    shared_images.invalidate()
    geometry.set_appearance(scene)
    from . import volumes
    volumes.stash(scene)
    volumes.update_all(scene)
    for screen in bpy.data.screens:
        for area in screen.areas:
            area.tag_redraw()


def renderer_changed(props,context):
    from . import direct_gpu
    direct_gpu.changed(props,context)


def request_half(props, value):
    if value and not props.half and props.renderer == 'GPU':
        bpy.ops.frelled.gpu_setting('INVOKE_DEFAULT', setting='half')
    else:
        was_half = props.half
        props.half = value
        if was_half and not value:
            from . import renderer_return
            renderer_return.request(props.id_data)


RENDERERS = [
    ('EEVEE', 'Eevee', 'Use the existing FITS display'),
    ('GPU', 'Direct GPU', 'Use a custom, FITS-optimised rendering engine. Gives substantially improved performance, '
     'but only one FITS volume can be shown at any time, and may have occlusion artifacts.'),
]


class FRELLED_EncodingSettings(bpy.types.PropertyGroup):
    renderer: EnumProperty(name='Renderer',default='GPU',items=RENDERERS,
        update=renderer_changed)
    report: StringProperty(options={'SKIP_SAVE'})
    storage: EnumProperty(name='Image format', default='PNG16', items=[
        ('PNG8', '8-bit PNG', 'Export scalar images with 256 levels'),
        ('PNG16', '16-bit PNG', 'Export scalar images with 65,536 levels'),
        ('TIFF32', '32-bit float TIFF', 'Export floating-point scalar TIFF images'),
        ('EXR32', '32-bit float EXR', 'Export floating-point scalar EXR images')],
        description='Format and precision used by the next load or export')
    half: BoolProperty(name='Half precision textures', default=False, update=half_changed,
        description='Use half precision for this scene’s FITS textures, including images loaded later')
    half_toggle: BoolProperty(name='Half precision textures', options={'SKIP_SAVE'},
        get=lambda props: props.half, set=request_half,
        description='Use half precision for this scene’s FITS textures, including images loaded later')
    separate: BoolProperty(name='Separate 2D/3D images', default=False,
        description='When data is exported, make a different image set for 2D and 3D modes, allowing for different export ranges.')
    encoding: EnumProperty(name='Encoding', default='LOG', items=[
        ('LINEAR', 'Linear', 'Encode the next manual export linearly'),
        ('LOG', 'Logarithmic', 'Encode the next manual export logarithmically')])


def scalar_images(scene):
    """Inspect this scene's bound FITS images, including an already built mode."""
    from . import shared_images
    paths = {str(Path(bpy.path.abspath(p)).resolve()) for manifest in shared_images.manifests(scene)
             for files in manifest['projections'].values() for p in files}
    images = {}
    for coll in scene.collection.children:
        if coll.get('frelled_owner') != scene.get('frelled_dataset'):
            continue
        for ob in coll.objects:
            for mat in getattr(ob.data, 'materials', ()):
                if not mat or not mat.node_tree:
                    continue
                for node in mat.node_tree.nodes:
                    image = getattr(node, 'image', None)
                    if image and image.filepath and str(Path(bpy.path.abspath(image.filepath)).resolve()) in paths:
                        images[image.as_pointer()] = image
    return list(images.values())


def inspect_textures(scene):
    import gpu
    from . import progress
    images = scalar_images(scene)
    groups = {}
    for image in images:
        fmt = gpu.texture.from_image(image).format
        key = (Path(image.filepath).suffix, fmt, image.use_half_precision, image.depth, image.channels)
        entry = groups.setdefault(key, dict(format=fmt, images=0, texels=0,
            channels=image.channels, image_depth=image.depth))
        entry['images'] += 1
        entry['texels'] += image.size[0] * image.size[1]
    sizes = {'R8': 1, 'R16': 2, 'R16F': 2, 'R32F': 4,
             'RGBA8': 4, 'RGBA16': 8, 'RGBA16F': 8, 'RGBA32F': 16}
    rows = list(groups.values())
    estimate = (sum(row['texels'] * sizes[row['format']] for row in rows)
                if all(row['format'] in sizes for row in rows) else None)
    files = {Path(bpy.path.abspath(image.filepath)).resolve() for image in images}
    disk = sum(path.stat().st_size for path in files if path.is_file())
    text = ', '.join(sorted({row['format'] for row in rows})) or 'No scalar textures loaded'
    if estimate is not None:
        text += f' | base estimate {estimate / 2**20:.2f} MiB'
    text += f' | files {disk / 2**20:.2f} MiB'
    scene.frelled_encoding.report = 'Last inspection: ' + text
    progress.console('Textures: ' + text)
    return dict(groups=rows, base_gpu_bytes_estimate=estimate, files_bytes=disk)


class FRELLED_OT_inspect_textures(bpy.types.Operator):
    bl_idname = 'frelled.inspect_textures'
    bl_label = 'Inspect textures'
    bl_description = 'Show the loaded FITS texture formats and estimate their base GPU memory and file sizes. Excludes mipmaps and other allocations'

    @classmethod
    def poll(cls, context):
        from . import operations
        return bool(context.scene and context.scene.get('frelled_dataset') and not operations.busy())

    def execute(self, context):
        try:
            inspect_textures(context.scene)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def renderer_dialog_buttons(operator, confirm_text, cancel_text='Cancel'):
    """Custom native footer with the recommended renderer action on the right."""
    from .ui_style import unwrap
    # Keep both entry and return footers in the native green action style.
    row = unwrap(operator.layout).row()
    row.operator_context = 'INVOKE_DEFAULT'
    arguments = json.dumps({name:getattr(operator, name) for name in operator.properties.keys()})
    for accept, label in ((False, cancel_text), (True, confirm_text)):
        action = row.template_popup_confirm('frelled.renderer_dialog_choice', text=label, cancel_text='',
            cancel_default=not accept)
        action.target = operator.bl_idname.replace('_OT_', '.').lower()
        action.arguments = arguments
        action.accept = accept


class FRELLED_OT_renderer_dialog_choice(bpy.types.Operator):
    """Hand off a native dialog choice before its original operator is cancelled."""
    bl_idname = 'frelled.renderer_dialog_choice'
    bl_label = 'Choose renderer action'
    bl_options = {'INTERNAL'}
    target: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    arguments: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    accept: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        if properties.target == 'frelled.intensity_shading':
            return ('Disable velocity shading and use the selected intensity shading.' if properties.accept else
                    'Keep velocity shading and cancel the intensity change.')
        if properties.target == 'frelled.restore_gpu':
            return ('Resume using the Direct GPU renderer.' if properties.accept else
                    'Continue using the currently-selected Eevee renderer.')
        return ("Switch to Blender's native Eevee renderer." if properties.accept else
                'Continue using Direct GPU and abort the current operation.')

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        from . import direct_gpu, renderer_return
        target, arguments, accept = self.target, json.loads(self.arguments), self.accept
        if target not in {'frelled.gpu_setting', 'frelled.shading', 'frelled.volume_list',
                          'frelled.vr_session', 'frelled.gpu_fallback', 'frelled.restore_gpu',
                          'frelled.intensity_shading'}:
            return {'CANCELLED'}
        scene, window, area = context.scene, context.window, context.area
        region = next(r for r in area.regions if r.type == 'WINDOW')
        request_id = arguments.get('request_id', '')
        if target == 'frelled.restore_gpu' and renderer_return.matches(scene, request_id):
            scene[renderer_return.KEY]['dialog_handoff'] = True
        if target == 'frelled.gpu_fallback':
            request = direct_gpu._pending_fallbacks.get(scene.as_pointer())
            if request and request['id'] == request_id:
                request['dialog_handoff'] = True
        def finish():
            try:
                if window.scene != scene:
                    return None
                if target == 'frelled.restore_gpu' and renderer_return.matches(scene, request_id):
                    scene[renderer_return.KEY].pop('dialog_handoff', None)
                if target == 'frelled.gpu_fallback':
                    request = direct_gpu._pending_fallbacks.get(scene.as_pointer())
                    if request and request['id'] == request_id:
                        request.pop('dialog_handoff', None)
                with bpy.context.temp_override(window=window, area=area, region=region):
                    if accept:
                        namespace, name = target.split('.')
                        getattr(getattr(bpy.ops, namespace), name)('EXEC_DEFAULT', **arguments)
                    elif target == 'frelled.restore_gpu' and renderer_return.matches(scene, request_id):
                        renderer_return.clear(scene)
                    elif target == 'frelled.gpu_fallback':
                        direct_gpu.resolve_fallback(scene, request_id, False)
            except ReferenceError:
                pass
            return None
        renderer_return.schedule(finish, interval=.01)
        return {'FINISHED'}


class EeveeConfirmation:
    """Ask before a FRELLED control applies an incompatible viewport setting."""
    switch_renderer: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        self.switch_renderer = False
        if context.scene.frelled_encoding.renderer == 'GPU':
            reason = self.eevee_reason(context)
            if reason:
                self.switch_renderer = True
                self._renderer_message = reason
                return context.window_manager.invoke_props_dialog(self, width=560, title='Switch to Eevee?',
                    confirm_text='Switch to Eevee')
        return self.execute(context)

    def draw(self, context):
        from textwrap import wrap
        for line in wrap(self._renderer_message, width=76):
            self.layout.label(text=line)
        renderer_dialog_buttons(self, 'Switch to Eevee')

    def execute(self, context):
        encoding = context.scene.frelled_encoding
        switch = self.switch_renderer and encoding.renderer == 'GPU'
        approximate = bool(context.scene.get('frelled_gpu_approximate_colour'))
        if switch:
            encoding.renderer = 'EEVEE'
        try:
            result = self.apply(context)
        except Exception:
            if switch:
                if approximate:
                    context.scene['frelled_gpu_approximate_colour'] = True
                encoding.renderer = 'GPU'
            raise
        if switch and 'CANCELLED' in result:
            if approximate:
                context.scene['frelled_gpu_approximate_colour'] = True
            encoding.renderer = 'GPU'
        elif switch:
            reason = getattr(self, 'gpu_return_reason', lambda context: None)(context)
            if reason:
                from . import renderer_return
                renderer_return.remember(context.scene, reason, approximate)
        if switch:
            from .renderer_transition import guard
            guard(context)
        return result


class FRELLED_OT_gpu_setting(EeveeConfirmation, bpy.types.Operator):
    bl_idname = 'frelled.gpu_setting'
    bl_label = 'Enable display setting'
    setting: EnumProperty(items=[('half','Half precision textures',''),
                                 ('velocity_enabled','Velocity colouring',''),
                                 ('height_enabled','Heightfields','')])

    def eevee_reason(self, context):
        return ('Half precision textures require Eevee.' if self.setting == 'half'
                else 'Heightfields require Eevee.' if self.setting == 'height_enabled'
                else '')

    def gpu_return_reason(self, context):
        return 'half' if self.setting == 'half' else None

    @classmethod
    def description(cls, context, properties):
        owner = context.scene.frelled_encoding if properties.setting == 'half' else context.scene.frelled
        return owner.bl_rna.properties[properties.setting].description

    def apply(self, context):
        owner = context.scene.frelled_encoding if self.setting == 'half' else context.scene.frelled
        setattr(owner, self.setting, True)
        return {'FINISHED'}


class FRELLED_OT_gpu_fallback(bpy.types.Operator):
    bl_idname = 'frelled.gpu_fallback'
    bl_label = 'Direct GPU unavailable'
    request_id: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        from . import direct_gpu
        request = direct_gpu._pending_fallbacks.get(context.scene.as_pointer())
        if not request or request['id'] != self.request_id:
            return {'CANCELLED'}
        self._renderer_message = request['message'].rstrip('. ')+'. Eevee uses "Standard accumulation".'
        return context.window_manager.invoke_props_dialog(self, width=560, title='Switch to Eevee?',
            confirm_text='Switch to Eevee')

    def draw(self, context):
        from textwrap import wrap
        for line in wrap(self._renderer_message, width=76):
            self.layout.label(text=line)
        renderer_dialog_buttons(self, 'Switch to Eevee')

    def execute(self, context):
        from . import direct_gpu
        if not direct_gpu.resolve_fallback(context.scene, self.request_id, True):
            return {'CANCELLED'}
        from .renderer_transition import guard
        guard(context)
        return {'FINISHED'}

    def cancel(self, context):
        from . import direct_gpu
        request = direct_gpu._pending_fallbacks.get(context.scene.as_pointer())
        if request and not request.get('dialog_handoff'):
            direct_gpu.resolve_fallback(context.scene, self.request_id, False)


def setting_toggle(layout, scene, owner, name, text):
    if scene.frelled_encoding.renderer == 'GPU' and not getattr(owner, name):
        layout.operator('frelled.gpu_setting', text=text, icon='CHECKBOX_DEHLT', emboss=False).setting = name
    else:
        layout.prop(owner, name, text=text)


class FRELLED_OT_viewport_renderer(Transition, bpy.types.Operator):
    bl_idname = 'frelled.viewport_renderer'
    bl_label = 'Renderer'
    bl_description = 'Select which rendering method to use in the real time viewport'
    bl_options = {'BLOCKING'}
    renderer: EnumProperty(items=RENDERERS,
        description='Select which rendering method to use in the real time viewport')
    approximate_colour: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        return next(item[2] for item in RENDERERS if item[0] == properties.renderer)

    def invoke(self, context, event):
        from . import direct_gpu
        if self.renderer == 'GPU':
            reason = direct_gpu.settings_reason(context.scene)
            if reason:
                self.renderer = 'EEVEE'
                return context.window_manager.invoke_confirm(self, event, title='Direct GPU unavailable',
                    message=reason, confirm_text='Use Eevee')
            if direct_gpu.colour_reason(context.scene):
                self.approximate_colour = True
                return context.window_manager.invoke_confirm(self, event, title='Use Direct GPU anyway?',
                    message='FITS colours may differ from Eevee with the current Blender colour settings.',
                    confirm_text='Use Direct GPU anyway')
        return self.execute(context)

    def execute(self, context):
        from . import renderer_return
        renderer_return.clear(context.scene)
        return self.start_transition(context, renderer=self.renderer, approximate_colour=self.approximate_colour)


class FRELLED_OT_restore_gpu(Transition, bpy.types.Operator):
    bl_idname = 'frelled.restore_gpu'
    bl_label = 'Restore Direct GPU'
    bl_options = {'BLOCKING'}
    request_id: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        from . import renderer_return
        if not renderer_return.valid(context.scene, self.request_id):
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self, width=560, title='Restore Direct GPU?',
            confirm_text='Restore Direct GPU')

    def draw(self, context):
        self.layout.label(text='Eevee is currently in use.')
        self.layout.label(text='Restore the previously used Direct GPU renderer?')
        renderer_dialog_buttons(self, 'Restore Direct GPU', 'Continue with Eevee')

    def execute(self, context):
        from . import renderer_return
        if not renderer_return.valid(context.scene, self.request_id):
            if renderer_return.matches(context.scene, self.request_id):
                renderer_return._requests.pop(context.scene.as_pointer(), None)
            return {'CANCELLED'}
        approximate = bool(context.scene[renderer_return.KEY].get('approximate'))
        renderer_return.clear(context.scene)
        return self.start_transition(context, renderer='GPU', approximate_colour=approximate)

    def cancel(self, context):
        from . import renderer_return
        if renderer_return.matches(context.scene, self.request_id) and not context.scene[renderer_return.KEY].get('dialog_handoff'):
            # Native outside-click/Escape dismissal is not a renderer decision.
            # Keep the offer until one of its explicit footer actions is chosen.
            renderer_return._requests.pop(context.scene.as_pointer(), None)
            renderer_return.request(context.scene, interval=.01)


class FRELLED_OT_rebuild_textures(bpy.types.Operator):
    bl_idname = 'frelled.rebuild_textures'
    bl_label = 'Rebuild textures'
    bl_description = 'Reload using the manual data range and encoding settings, retaining the current display stretch and appearance'

    @classmethod
    def poll(cls, context):
        from . import volumes, components, operations
        return bool(context.scene and not operations.busy() and
                    len(volumes.entries(context.scene)) == 1 and not components.enabled(context.scene))

    def execute(self, context):
        from . import jobs, modes
        scene = context.scene
        appearance = modes.snapshot(scene), scene.frelled.spectral_stretch
        try:
            jobs.start_job(scene, 'export')
            if jobs.active:
                jobs.active['texture_rebuild_restore'] = appearance
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_precision_warning(bpy.types.Operator):
    bl_idname = 'frelled.precision_warning'
    bl_label = 'Image precision warning'
    token: StringProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=520, confirm_text='Proceed')

    def draw(self, context):
        from . import jobs
        from .project_management import browser_lines
        browser_lines(self.layout, context, 'The proposed image encoding loses distinct values in these ranges:')
        if jobs.active and jobs.active['token'] == self.token:
            for message in jobs.active.get('precision_warnings', []):
                browser_lines(self.layout, context, message)
        browser_lines(self.layout, context, 'Proceed with these settings, or cancel to adjust the export range or precision.')

    def execute(self, context):
        from . import jobs
        try:
            jobs.confirm_precision(self.token)
        except Exception as exc:
            jobs.cancel_job()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    def cancel(self, context):
        from . import jobs
        if jobs.active and jobs.active['token'] == self.token:
            jobs.cancel_job()


class FRELLED_PT_encoding(bpy.types.Panel):
    bl_label = 'Encoding and performance controls'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Management'
    bl_order = 14
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_encoding
        row = self.layout.row()
        wrapped_label(row, context, 'Set the encoding type and precision of the exported FITS image files.', margin=90)
        panel_help.button(row, 'encoding')
        narrow = context.region.width / max(context.preferences.system.ui_scale, .1) < 340
        if narrow:
            self.layout.label(text='Image format')
            self.layout.prop(p, 'storage', text='')
        else:
            self.layout.prop(p, 'storage')
        row = self.layout.row()
        if narrow:
            half = row.column(align=True)
            half.prop(p, 'half_toggle', text='Half')
            half.label(text='precision')
            half.label(text='textures')
            separate = row.column(align=True)
            separate.prop(p, 'separate', text='Separate')
            separate.label(text='2D/3D')
            separate.label(text='images')
        else:
            row.prop(p, 'half_toggle', text='Half precision textures')
            row.prop(p, 'separate')
        self.layout.prop(p, 'encoding', expand=True)
        buttons = self.layout.column(align=True) if narrow else self.layout.row(align=True)
        buttons.operator('frelled.rebuild_textures')
        buttons.operator('frelled.inspect_textures')
        row=self.layout.row()
        renderer=row.column();renderer.label(text='Renderer')
        pixels=row.column();pixels.label(text='Viewport' if narrow else 'Viewport pixel size')
        if narrow:
            renderer.label(text='');pixels.label(text='pixel size')
        renderer.operator_context = 'INVOKE_DEFAULT'
        from . import direct_gpu, modes, components
        renderer.enabled = modes.current(context.scene)=='3D' and not components.enabled(context.scene)
        gpu_status = direct_gpu.status(context.scene) if p.renderer == 'GPU' else ''
        renderer.operator_menu_enum('frelled.viewport_renderer','renderer',
                                    text=('GPU unavailable' if gpu_status.startswith('Direct GPU unavailable:') else 'Direct GPU') if p.renderer=='GPU' else 'Eevee')
        pixels.prop(context.scene.render,'preview_pixel_size',text='')
        if gpu_status.startswith(('Eevee:', 'Direct GPU unavailable:')):
            wrapped_label(self.layout, context, gpu_status)
        if p.report:
            wrapped_label(self.layout, context, p.report)


CLASSES = (FRELLED_EncodingSettings, FRELLED_OT_renderer_guard, FRELLED_OT_renderer_dialog_choice, FRELLED_OT_viewport_renderer, FRELLED_OT_restore_gpu, FRELLED_OT_gpu_setting, FRELLED_OT_gpu_fallback, FRELLED_OT_rebuild_textures,
           FRELLED_OT_inspect_textures, FRELLED_OT_precision_warning, FRELLED_PT_encoding)


def register():
    from . import renderer_transition, renderer_return
    renderer_transition.register()
    renderer_return.register()
    bpy.types.Scene.frelled_encoding = PointerProperty(type=FRELLED_EncodingSettings)


def unregister():
    from . import renderer_transition, renderer_return
    renderer_return.unregister()
    renderer_transition.unregister()
    del bpy.types.Scene.frelled_encoding
