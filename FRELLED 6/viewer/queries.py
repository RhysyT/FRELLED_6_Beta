"""Stage 9 external-database panel and saved GUI settings."""
from pathlib import Path
import webbrowser
import threading

import bpy
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty,
                       FloatProperty, FloatVectorProperty, StringProperty)

from .analysis import AnalysisPanel
from . import query_footprint, query_import, query_links, query_markers, query_types, regions, project_folder, simbad_service

_web_job = None


def cancel_web():
    global _web_job
    _web_job = None
    if bpy.app.timers.is_registered(poll_web): bpy.app.timers.unregister(poll_web)


def finish_web(job):
    scene=job['scene']
    if scene.name not in bpy.data.scenes: return None
    root = job.get('root')
    if root:
        for _, _, destinations in job['entries']:
            for link in destinations:
                if link['label']=='SIMBAD':
                    link['url']=simbad_service.route(link['url'],root)
                    other=next(r for r in simbad_service.ROOTS if r!=root)
                    link['alternate_url']=simbad_service.route(link['url'],other)
                    link['notes'].append('SIMBAD service: '+simbad_service.label(root)+'.')
    if job.get('error'):
        for _,_,destinations in job['entries']:
            for link in destinations:
                if link['label']=='SIMBAD': link['notes'].append(job['error'])
    show_index=job['show_index'] or bool(job.get('error'))
    target=query_links.index(job['target'].parent,job['entries'],import_pending=job['imports'],target=job['target'])
    urls=([target.as_uri()] if show_index else
          [link['url'] for _,_,destinations in job['entries'] for link in destinations])
    for url in urls:
        if not webbrowser.open(url): raise RuntimeError('The browser could not open a link. Link index: '+str(target))
    if not query_import.active:
        count=sum(len(links) for _,_,links in job['entries'])
        message=(f'Opened an index with {count} link(s) for {job["area"]}.' if show_index else
                 f'Opened {count} external page(s) for {job["area"]}.')
        if root: message+=' SIMBAD: '+simbad_service.label(root)+'.'
        if job.get('error'): message+=' '+job['error']+' Both SIMBAD links are available in the index.'
        scene.frelled_queries.status=message


def poll_web():
    global _web_job
    job=_web_job
    if job is None: return None
    if not job['done']: return .05
    _web_job=None
    try:
        finish_web(job)
    except (ReferenceError,RuntimeError,OSError,ValueError) as exc:
        try: job['scene'].frelled_queries.status=str(exc)
        except ReferenceError: pass
    return None


def open_web(scene,entries,target,show_index,imports=False,area='the query'):
    global _web_job
    job=dict(scene=scene,entries=entries,target=target,show_index=show_index,imports=imports,area=area,done=False)
    needs_simbad=any(link['label']=='SIMBAD' for _,_,destinations in entries for link in destinations)
    if not needs_simbad:
        finish_web(job)
        return
    if _web_job is not None: raise ValueError('Wait for the pending SIMBAD browser query first.')
    _web_job=job
    scene.frelled_queries.status='Checking SIMBAD servers...'
    def choose():
        try: job['root']=simbad_service.select()
        except Exception as exc: job['error']=str(exc)
        finally: job['done']=True
    threading.Thread(target=choose,daemon=True,name='FRELLED-browser-SIMBAD').start()
    if not bpy.app.timers.is_registered(poll_web):
        bpy.app.timers.register(poll_web,first_interval=.05)

IMAGE_SERVERS = (
    ('SDSS', 'SDSS', 'Open the SDSS finding chart'),
    ('LEGACY', 'Legacy Survey', 'Open Legacy Survey images'),
    ('GALEX', 'GALEX', 'Open GALEX images in Aladin Lite'),
    ('PANSTARRS', 'Pan-STARRS', 'Open Pan-STARRS images'),
    ('DSS2', 'DSS2', 'Open Digitized Sky Survey images'),
    ('DSS2_COLOR', 'DSS2 colour', 'Open the colour DSS2 image in Aladin Lite'),
    ('2MASS', '2MASS', 'Open Two Micron All Sky Survey images'),
    ('2MASS_COLOR', '2MASS colour', 'Open the colour 2MASS image in Aladin Lite'),
    ('CUSTOM', 'Custom HiPS', 'Open the current Custom HiPS dataset in Aladin Lite'),
)


def enable_in_range(self, context):
    if self.redshifts_only:
        self.in_range = True


def enable_redshifts(self, context):
    if self.import_objects:
        self.redshifts_only = True


def marker_size_changed(self, context):
    if context.scene == self.id_data:
        query_markers.appearance(context, marker_size=self.marker_size)


def text_size_changed(self, context):
    if context.scene == self.id_data:
        query_markers.appearance(context, text_size=self.text_size)


def label_position_changed(self, context):
    if context.scene == self.id_data:
        query_markers.appearance(context, label_position=self.label_position)


def colour_changed(self, context):
    if context.scene == self.id_data:
        query_markers.appearance(context, colour=list(self.colour))


class FRELLED_QueryType(bpy.types.PropertyGroup):
    key: StringProperty()
    label: StringProperty()


class FRELLED_QuerySettings(bpy.types.PropertyGroup):
    ned: BoolProperty(name='NED', default=True, description='Include NED in external database searches')
    simbad: BoolProperty(name='SIMBAD', default=True, description='Include SIMBAD in external database searches')
    images: BoolProperty(name='Images', default=False,
        description='Open the selected external image server for each region')
    ned_mode: EnumProperty(name='NED interface', default='MODERN', items=[
        ('CLASSIC', 'Classic', 'This is unreliable (slow or HTTP 503) and stopped updating in January 2026. Open the legacy NED web interface'),
        ('MODERN', 'Modern', 'Open the current NED web interface')],
        description='Choose the NED web interface opened by "Basic query". "Objects" uses the NED table for either choice')
    redshifts_only: BoolProperty(name='Redshifts only', default=False,
        update=enable_in_range,
        description='Only return catalogue objects with measured redshifts or radial velocities. This does not filter survey images')
    in_range: BoolProperty(name='In range', default=True,
        description='Only return objects in the same redshift range as the regions')
    types: CollectionProperty(type=FRELLED_QueryType)
    type_tab: EnumProperty(name='', default='GROUPS', items=[
        ('GROUPS', 'Basic categories', 'Choose from broad astronomical object categories'),
        ('NED', 'NED types', 'Choose from specific classifications available in NED'),
        ('SIMBAD', 'SIMBAD types', 'Choose from specific classifications available in SIMBAD')])
    type_search: StringProperty(name='Search', description='Find an object type by name or code')
    fov: FloatProperty(name='Query FOV', default=0, min=0, precision=3,
        description='Field size. Set 0 to use each selected region’s sky footprint, or 3.5 arcminutes at the 3D cursor when no region is selected')
    fov_units: EnumProperty(name='', default='ARCMIN', items=[
        ('ARCSEC', '″', 'Arcseconds'), ('ARCMIN', '′', 'Arcminutes'),
        ('DEGREES', '°', 'Degrees')], description='Angular units for "FOV": arcseconds, arcminutes or degrees')
    image_server: EnumProperty(name='Image server', default='SDSS', items=IMAGE_SERVERS,
        description='Choose which external survey image page to open')
    marker: EnumProperty(name='Marker', default='CIRCLE', items=[
        ('SPHERE', 'Sphere', 'Mark each catalogue position with a sphere'),
        ('CUBE', 'Cube', 'Mark each catalogue position with a cube'),
        ('BOX', 'Open box', 'Mark each catalogue position with a box outline'),
        ('CIRCLE', 'Open circle', 'Mark each catalogue position with a circle outline')],
        description='Shape for the next catalogue import')
    colour: FloatVectorProperty(name='Colour', subtype='COLOR', size=3, min=0, max=1,
        default=(1, .8, .15), update=colour_changed,
        description='Colour of markers and names in every batch for the selected regions, and the next import')
    marker_size: FloatProperty(name='Marker size', default=3, min=.01, soft_max=20,
        update=marker_size_changed,
        description='Marker diameter in viewer units for the next import and selected regions')
    text_size: FloatProperty(name='Text size', default=2, min=.01, soft_max=20,
        update=text_size_changed,
        description='Height of catalogue name labels in viewer units for the next import and selected regions')
    label_position: EnumProperty(name='Label position', default='RIGHT', items=[
        ('ABOVE', 'Above centre', 'Centre the label above its marker'),
        ('RIGHT', 'Right', 'Place the label beside the marker with their vertical centres aligned'),
        ('BELOW', 'Below centre', 'Centre the label below its marker'),
        ('LEFT', 'Left', 'Place the label beside the marker with their vertical centres aligned')],
        update=label_position_changed,
        description='Position of names around the markers for the next import and selected regions')
    import_objects: BoolProperty(name='Objects', default=False, update=enable_redshifts,
        description='Import catalogue objects into FRELLED without requiring a browser query')
    object_provider: EnumProperty(name='Objects catalogue', default='BOTH', items=[
        ('BOTH', 'NED and SIMBAD', 'Import from both catalogues'),
        ('NED', 'NED', 'Import from NED only'),
        ('SIMBAD', 'SIMBAD', 'Import from SIMBAD only')],
        description='Choose the catalogue tables for "Objects" independently of web pages')
    exclude_sdss: BoolProperty(name='SDSS', default=False,
        description='Exclude objects whose preferred name starts with SDSS. This can include studied objects that retain a survey name')
    exclude_wise: BoolProperty(name='WISE', default=False,
        description='Exclude preferred names from WISE, AllWISE, CatWISE and unWISE. This can include studied objects that retain a survey name')
    status: StringProperty(default='')


class FRELLED_OT_query_type(bpy.types.Operator):
    bl_idname = 'frelled.query_type'
    bl_label = 'Choose object type'
    bl_description = 'Add or remove an object type from the query'
    bl_options = {'REGISTER', 'UNDO'}
    key: StringProperty(default='')

    def execute(self, context):
        p = context.scene.frelled_queries
        existing = next((i for i, item in enumerate(p.types) if item.key == self.key), None)
        if not self.key:
            p.types.clear()
        elif existing is not None:
            p.types.remove(existing)
        else:
            if self.key == 'GROUPS:ALL':
                p.types.clear()
            else:
                all_index = next((i for i, item in enumerate(p.types) if item.key == 'GROUPS:ALL'), None)
                if all_index is not None: p.types.remove(all_index)
            item = p.types.add(); item.key = self.key; item.label = query_types.label(self.key)
        p.status = ''
        return {'FINISHED'}


class FRELLED_OT_query_action(bpy.types.Operator):
    bl_idname = 'frelled.query_placeholder'
    bl_label = 'External query'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(key, key.title(), '') for key in
        ('RUN', 'DELETE', 'MARKERS', 'LABELS', 'CANCEL')])

    @classmethod
    def description(cls, context, properties):
        if properties.action == 'RUN':
            return 'Run the query with the settings from this panel'
        return {'DELETE': 'Delete loaded catalogue objects for selected regions, or the cursor query when none are selected',
                'MARKERS': 'Show or hide markers for selected regions, or the cursor query when none are selected',
                'LABELS': 'Show or hide names for selected regions, or the cursor query when none are selected',
                'CANCEL': 'Cancel the current catalogue import'}[properties.action]

    @project_folder.output_operation(when=lambda self, context: self.action == 'RUN')
    def execute(self, context):
        p = context.scene.frelled_queries
        if self.action == 'RUN':
            try:
                from . import catalogue_queries
                if catalogue_queries.active: raise ValueError('Wait for the advanced catalogue job or cancel it first.')
                self.run(context)
            except (OSError, ValueError, RuntimeError) as exc:
                p.status = str(exc)
                self.report({'ERROR'}, p.status)
                return {'CANCELLED'}
            self.report({'INFO'}, p.status)
            return {'FINISHED'}
        if self.action == 'CANCEL':
            query_import.cancel()
            return {'FINISHED'}
        count = query_markers.action(context, self.action)
        p.status = f'{self.action.title()}: {count} catalogue field(s).'
        self.report({'INFO'}, p.status)
        return {'FINISHED'}

    def run(self, context):
        from . import navigation, navigation_coordinates, region_axes, survey_science

        scene = context.scene; p = scene.frelled_queries
        owners = regions.selected(context)
        if p.import_objects and not owners:
            raise ValueError('Select a region to import catalogue markers. Cursor queries cannot create markers.')
        web_selected = p.ned or p.simbad or p.images
        if not (web_selected or p.import_objects):
            raise ValueError('Select NED, SIMBAD, Images or Objects first.')
        source = scene.frelled_analysis.filepath.strip()
        if not source: raise ValueError('Set an Analysis FITS file first.')
        context.view_layer.update()
        wcs, _ = survey_science.celestial(Path(bpy.path.abspath(source)).resolve())
        from . import survey_sources
        settings = dict(ned=p.ned, simbad=p.simbad, images=p.images,
                        ned_mode=p.ned_mode, redshifts_only=p.redshifts_only,
                        in_range=p.in_range,
                        image_server=p.image_server,
                        sdss_release=survey_sources.sdss_release(),
                        object_provider=p.object_provider,
                        exclude_sdss=p.exclude_sdss, exclude_wise=p.exclude_wise,
                        types=[item.key for item in p.types])
        hips = scene.frelled_mapping.survey.dataset if p.images and p.image_server == 'CUSTOM' else ''
        entries = []
        import_entries = []
        if owners:
            spectral_source = navigation.source(scene) if p.redshifts_only and p.in_range else None
            for owner in owners:
                box = region_axes.bounds(scene, owner)
                field = query_links.footprint(wcs, box, p.fov, p.fov_units)
                if spectral_source is not None:
                    mid = [(box[0][i]+box[1][i])/2-.5 for i in (0, 1)]
                    points = [[*mid, z-.5] for z in (box[0][2], box[1][2])]
                    values = spectral_source.evaluate(points)[:, 2]
                    field['redshift_range'] = sorted(navigation_coordinates.to_redshift(spectral_source, v) for v in values)
                if web_selected:
                    entries.append((owner.name, field, query_links.links(field, settings, hips)))
                import_entries.append((owner, box, query_footprint.prepare(wcs, box, field, p.fov == 0)
                                       if p.import_objects else field))
        else:
            field = query_links.cursor_field(wcs, navigation.cursor_pixels(scene), p.fov, p.fov_units)
            if web_selected:
                entries.append(('3D cursor', field, query_links.links(field, settings, hips)))
            import_entries.append((None, None, query_footprint.prepare(wcs, None, field, False)
                                   if p.import_objects else field))
        if web_selected:
            if not all(destinations for _, _, destinations in entries):
                raise ValueError('No external destinations were selected.')
            from . import project_assets
            target = query_links.index(project_assets.ensure_project(context.scene) / 'Assets/Query links', entries,
                                       import_pending=p.import_objects)
            unsupported_filter = any(('not applied' in note or 'cannot express' in note or
                                      'No NED-compatible' in note)
                                     for _, _, destinations in entries for link in destinations for note in link['notes'])
            show_index = len(entries) > 1 or p.import_objects or unsupported_filter
            area=f'{len(entries)} region(s)' if owners else 'the 3D cursor'
            open_web(scene,entries,target,show_index,p.import_objects,area)
        if p.import_objects:
            query_import.start(context, import_entries, settings,
                history_links={name:destinations for name,field,destinations in entries})
        elif owners:
            from . import region_history
            region_history.basic_query(scene,[owner.name for owner in owners],settings,
                links={name:destinations for name,field,destinations in entries})


class FRELLED_OT_query_types(bpy.types.Operator):
    bl_idname = 'frelled.query_types'
    bl_label = 'Object types'
    bl_description = 'Specify object types for SIMBAD web results and NED/SIMBAD marker imports. Modern NED web results are not type-filtered'

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def invoke(self, context, event):
        # Use the dialog's own confirmation lifecycle. template_popup_confirm
        # inside the former popover crashes Blender 5.2.1's menu handler.
        return context.window_manager.invoke_props_dialog(self, width=440, confirm_text='Accept')

    def execute(self, context):
        # Choices are saved as they are clicked, including when dismissed.
        return {'FINISHED'}

    def draw(self, context):
        p = context.scene.frelled_queries; layout = self.layout
        layout.label(text='Add object types for the query')
        row = layout.row(align=True)
        for tab, label in (('GROUPS', 'Basic categories'), ('NED', 'NED types'), ('SIMBAD', 'SIMBAD types')):
            row.prop_enum(p, 'type_tab', tab, text=label)
        layout.prop(p, 'type_search', text='', icon='VIEWZOOM', placeholder='Search by name or code')
        found = query_types.choices(p.type_tab, p.type_search)
        selected = {item.key for item in p.types}
        columns = {'GROUPS': 1, 'NED': 3, 'SIMBAD': 2}[p.type_tab]
        grid = layout.grid_flow(columns=columns, row_major=False,
                                even_columns=True, even_rows=True, align=True)
        for key, label, description in found:
            op = grid.operator('frelled.query_type', text=label, icon='CHECKBOX_HLT' if key in selected else 'CHECKBOX_DEHLT', depress=key in selected)
            op.key = key
        if not found: layout.label(text='No matching types.', icon='INFO')
        layout.separator()
        layout.label(text=f'{len(selected)} selected')
        for item in p.types[:5]:
            op = layout.operator('frelled.query_type', text=item.label, icon='X')
            op.key = item.key
        if len(selected) > 5: layout.label(text=f'{len(selected)-5} more selected.', icon='INFO')
        row = layout.row(align=True)
        if selected: row.operator('frelled.query_type', text='Clear all').key = ''


class FRELLED_PT_queries(AnalysisPanel, bpy.types.Panel):
    bl_label = 'Query external databases'
    bl_options = {'DEFAULT_CLOSED'}
    bl_order = 5

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_queries; layout = self.layout
        narrow = context.region.width < 390 * context.preferences.system.ui_scale
        from . import panel_help
        panel_help.heading(layout, 'Query external databases and images', 'queries')
        row = layout.row(align=True)
        row.prop(p, 'ned', text='NED')
        row.prop(p, 'simbad', text='SIMBAD')
        row.prop(p, 'images', text='Images')
        row.prop(p, 'import_objects', text='Objects')
        if p.import_objects:
            split = layout.split(factor=.5, align=True)
            split.label(text='Objects catalogue')
            split.prop(p, 'object_provider', text='')
            split = layout.split(factor=.5, align=True)
            split.label(text='Exclude survey names')
            row = split.row(align=True)
            row.prop(p, 'exclude_sdss'); row.prop(p, 'exclude_wise')
        if p.images:
            split = layout.split(factor=.5, align=True)
            split.label(text='Choose images')
            split.prop(p, 'image_server', text='')
        split = layout.split(factor=.5, align=True)
        split.label(text='NED interface')
        modes = split.row(align=True); modes.enabled = p.ned
        modes.prop_enum(p, 'ned_mode', 'CLASSIC'); modes.prop_enum(p, 'ned_mode', 'MODERN')
        split = layout.split(factor=.5, align=True)
        split.label(text='Specify objects')
        cell = split.row(align=True)
        cell.operator_context = 'INVOKE_DEFAULT'
        cell.operator('frelled.query_types', text=f'Types ({len(p.types)})', icon='OUTLINER_OB_GROUP_INSTANCE')
        split = layout.row(align=True) if narrow else layout.split(factor=.5, align=True)
        row = split.row(align=True)
        row.prop(p, 'redshifts_only', text='Redshifts')
        cell = row.row(align=True); cell.enabled = p.redshifts_only
        cell.prop(p, 'in_range', text='Range')
        if narrow:
            row = layout.split(factor=.18, align=True)
            row.label(text='FOV')
            fields = row.row(align=True)
            fields.prop(p, 'fov', text='')
            fields.prop(p, 'fov_units', text='')
        else:
            label = row.row(align=True); label.alignment = 'RIGHT'
            label.label(text='FOV')
            fields = split.row(align=True)
            fields.prop(p, 'fov', text='')
            fields.prop(p, 'fov_units', text='')
        run = layout.row(align=True)
        run.operator_context = 'INVOKE_DEFAULT'
        run.operator('frelled.catalogue_dialog', text='Advanced query')
        basic = run.row(align=True)
        basic.enabled = bool(p.ned or p.simbad or p.images or p.import_objects) and not query_import.active
        basic.operator('frelled.query_placeholder', text='Basic query').action = 'RUN'
        loaded = query_markers.targets(context.scene,regions.selected(context))
        if p.import_objects or loaded or query_import.active:
            layout.separator()
            layout.label(text='Marker shape and colour')
            row = layout.row(align=True); row.prop(p, 'marker', text=''); row.prop(p, 'colour', text='')
            row = layout.row(align=True)
            row.prop(p, 'marker_size', text='Marker size' if not narrow else 'Marker')
            row.prop(p, 'text_size', text='Text size' if not narrow else 'Text')
            layout.prop(p, 'label_position')
            row = layout.row(align=True)
            cell = row.row(align=True); cell.enabled = bool(loaded)
            cell.operator('frelled.query_placeholder', text='Delete objects').action = 'DELETE'
            row = layout.row(align=True)
            for action, noun, key in (('MARKERS', 'markers', 'frelled_query_hidden'),
                                      ('LABELS', 'labels', 'frelled_query_labels_hidden')):
                label = ('Hide ' if loaded and all(not coll.get(key) for coll in loaded) else 'Show ') + noun
                cell = row.row(align=True); cell.enabled = bool(loaded)
                cell.operator('frelled.query_placeholder', text=label).action = action
            if query_import.active:
                layout.operator('frelled.query_placeholder', text='Cancel import').action = 'CANCEL'
        if p.status: wrapped_label(layout, context, p.status, margin=70)
        from . import catalogue_queries
        advanced = context.scene.frelled_catalogues
        if catalogue_queries.active:
            cancel = layout.row(align=True)
            op = cancel.operator('frelled.catalogue_action', text='Cancel catalogue job')
            op.action = 'CANCEL'
        if advanced.status: wrapped_label(layout, context, advanced.status, margin=70)


CLASSES = (FRELLED_QueryType, FRELLED_QuerySettings, FRELLED_OT_query_type,
           FRELLED_OT_query_action, FRELLED_OT_query_types, FRELLED_PT_queries)
