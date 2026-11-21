"""User-facing image storage inspection, cleanup, packing and recovery."""
import json
from pathlib import Path
import queue
import threading
import time
import textwrap
import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from . import image_repository as repository, shared_images, operations
from .ui import ViewerPanel

_scan = None
_deletion = None
_browser_region = None
_browser_popup = None
_browser_operator = None
_opened = False
_opened_files = set()
_prompted = set()
_path_changes = {}
_moving = 0
MOVING = 'Moving files, please wait...'
RETRIEVING = 'Retrieving files...'
DELETING = 'Deleting files...'


def busy():
    return bool(_deletion or (_scan and not _scan['warning']
                             and (_scan['show_browser'] or _scan['status'] == DELETING)))


def restore_progress(scene):
    p = scene.frelled_management
    p.scanning = bool(_scan and _scan['scene'] == scene)
    if not p.scanning and not _deletion and p.status in {RETRIEVING, DELETING}:
        p.status = ''


def popup_owner(scene, context=None):
    context = context or bpy.context
    window = context.window
    if window and window.scene == scene:
        return dict(window=window.as_pointer(), area=context.area.as_pointer() if context.area else 0)
    return dict(window=0, area=0)


def show_browser(task):
    """Timers must invoke the browser in its requesting scene and window."""
    if bpy.app.background:
        return
    scene = task['scene']
    windows = [w for w in bpy.context.window_manager.windows if w.scene == scene]
    windows.sort(key=lambda w: w.as_pointer() != task['owner']['window'])
    for window in windows:
        areas = list(window.screen.areas)
        areas.sort(key=lambda a: (a.as_pointer() != task['owner']['area'], a.type != 'VIEW_3D'))
        if areas:
            area = areas[0]
            region = next((r for r in area.regions if r.type == 'WINDOW'), None)
            with bpy.context.temp_override(window=window, area=area, region=region, scene=scene):
                result = bpy.ops.frelled.inspect_images('INVOKE_DEFAULT', location=task['location'], ready=True)
                if result != {'RUNNING_MODAL'}:
                    raise ValueError('Blender did not open the inspection window. Press "Inspect" again.')
            return
    raise ValueError('The inspection viewer is no longer open. Open this viewer and press "Inspect" again.')


def defer_movement(self, context):
    """Finish closing the native popup before drawing a blocking busy frame."""
    identifier = self.bl_idname
    if '_OT_' in identifier:
        namespace, name = identifier.split('_OT_', 1)
        identifier = namespace.lower()+'.'+name
    values = {p.identifier: getattr(self, p.identifier) for p in self.properties.bl_rna.properties
              if p.identifier not in {'rna_type', 'defer'} and p.type in {'STRING', 'BOOLEAN', 'ENUM'}}
    scene_id, filename = context.scene.as_pointer(), bpy.data.filepath
    from . import jobs, project_folder
    if identifier == 'frelled.finish_reuse_location' and jobs.active and jobs.active['token'] == values['token']:
        jobs.active['answer_pending'] = True
    if identifier == 'frelled.finish_declaration' and values['token'] in project_folder._pending:
        project_folder._pending[values['token']]['owner'] = 'finishing'
    primed = False
    def clear():
        nonlocal primed
        global _moving
        if primed:
            _moving = max(0, _moving-1)
            primed = False
            redraw()
    def run():
        nonlocal primed
        global _moving
        if bpy.data.filepath != filename:
            clear()
            return None
        for window in bpy.context.window_manager.windows:
            if window.scene.as_pointer() != scene_id:
                continue
            area = next((a for a in window.screen.areas if a.type == 'VIEW_3D'), None)
            if area:
                if values.get('action') != 'KEEP' and not primed:
                    primed = True
                    _moving += 1
                    redraw()
                    # Give the normal event loop a frame to lay out and paint
                    # the status line before the blocking move starts.
                    return .15
                region = next((r for r in area.regions if r.type == 'WINDOW'), None)
                try:
                    with bpy.context.temp_override(window=window, area=area, region=region):
                        namespace, name = identifier.split('.')
                        getattr(getattr(bpy.ops, namespace), name)('EXEC_DEFAULT', **values)
                except Exception as exc:
                    window.scene.frelled_management.status = str(exc)
                    redraw()
                finally:
                    clear()
                break
        clear()
        return None
    bpy.app.timers.register(run, first_interval=.15)
    return {'FINISHED'}


def moving_when(when):
    """Give Blender's operator registration an explicit two-argument callback."""
    def decorate(function):
        def ready(self, context):
            if when(self, context) and not bpy.app.background and context.window:
                # The first busy redraw allocates space for the new panel line.
                # Paint that updated layout before starting blocking file I/O.
                from . import progress
                redraw()
                progress.draw_window()
            return function(self, context)
        blocked = operations.blocking(MOVING, when=when)(ready)
        def execute(self, context):
            if self.defer and not bpy.app.background:
                return defer_movement(self, context)
            return blocked(self, context)
        return execute
    return decorate


def size(value):
    return f'{value / 1_000:,.1f} kB' if 0 < value < 1_000_000 else f'{value / 1_000_000:,.1f} MB'


def lines(layout, message, width=90, icon=None):
    for index, line in enumerate(textwrap.wrap(message, width) or ['']):
        layout.label(text=line, icon=icon if index == 0 and icon else 'NONE')


def browser_lines(layout, context, message, icon=None):
    """Measure in the same UI units as our fixed-width native dialogs."""
    # Popup region dimensions can describe the invoking popup or remain zero
    # during layout. Using their width as pixels can overrun a nested dialog.
    scale = context.preferences.system.ui_scale or 1.
    measured_lines(layout, context, message, (450-8)*scale, icon=icon)


def panel_lines(layout, context, message, inset=0):
    scale = context.preferences.system.ui_scale or 1.
    zoom = 1.
    region = context.region
    if region and region.type == 'UI':
        a = region.view2d.region_to_view(0, 0)
        b = region.view2d.region_to_view(region.width, 0)
        if b[0] > a[0]:
            zoom = region.width/(b[0]-a[0])
    measured_lines(layout, context, message, max(80, region.width-(50+inset)*scale*zoom), zoom=zoom)


def measured_lines(layout, context, message, width, icon=None, zoom=1.):
    """Wrap proportional labels and long path components within available space."""
    import blf
    scale = (context.preferences.system.ui_scale or 1.)*zoom
    if icon:
        width -= 20 * scale
    blf.size(0, context.preferences.ui_styles[0].widget.points * scale)
    column = layout.column(align=True)
    def label(text):
        nonlocal icon
        column.label(text=text, icon=icon or 'NONE')
        icon = None
    for paragraph in message.splitlines():
        line = ''
        for word in paragraph.split():
            candidate = f'{line} {word}' if line else word
            if line and blf.dimensions(0, candidate)[0] > width:
                label(line)
                line = ''
            # Paths can contain a single component wider than the whole popup.
            while blf.dimensions(0, word)[0] > width:
                end = len(word) - 1
                while end > 1 and blf.dimensions(0, word[:end])[0] > width:
                    end -= 1
                label(word[:end])
                word = word[end:]
            line = f'{line} {word}' if line else word
        if line:
            label(line)


def redraw():
    redraw_browser()
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def storage(scene, location):
    from . import project_folder
    return repository.root() if location == 'CENTRAL' else project_folder.directory(scene)/'Assets/Cubes'


def idle():
    from . import jobs, modes, image_recovery, camera_animation, display_animation
    if _deletion or jobs.active or modes.active_build or image_recovery.active or camera_animation._recording or display_animation.active:
        raise ValueError('Finish or cancel active export, recovery and animation jobs first.')


def stale():
    for scene in bpy.data.scenes:
        p = scene.frelled_management
        if p.central_size != 'Not checked':
            p.central_size = 'Stale (inspect again)'
        if p.project_size != 'Not checked':
            p.project_size = 'Stale (inspect again)'
    redraw()


def refresh_availability(scene):
    missing = shared_images.resolve(scene)
    from . import volumes, geometry
    items = volumes.entries(scene)
    for item in items:
        item['images_missing'] = any(not shared_images.available(path)
                                     for paths in item['manifest']['projections'].values() for path in paths)
    if items:
        volumes.write(scene, items)
        volumes.update_all(scene)
    geometry.clear_image_lookup()
    scene.frelled_management.packing = '%s / %s slices packed' % shared_images.packing_state(scene)
    if missing:
        scene.frelled_management.status = 'Required images are missing. Use "Recover missing images".'
    stale()
    return missing


def setting_enabled(self):
    return repository.settings()['enabled']


def set_enabled(self, value):
    repository.settings(enabled=bool(value))


def setting_limit(self):
    return repository.settings()['limit_mb']


def set_limit(self, value):
    repository.settings(limit_mb=int(value))


def queue_path_change(kind, value, token=''):
    """Run filesystem/save operators after the native path edit has completed."""
    scene = bpy.context.scene
    if not value.strip():
        scene.frelled_management.status = 'Choose a folder.'
        return
    value = bpy.path.abspath(value)
    _path_changes[kind] = (scene, value, token)
    if not bpy.app.timers.is_registered(apply_path_changes):
        bpy.app.timers.register(apply_path_changes, first_interval=.1)


def apply_path_changes():
    # Native folder selection may still be closing its window. Saving at that
    # point can re-enter Blender's browser cleanup.
    if any(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas):
        return .1
    from . import project_folder
    pending = dict(_path_changes)
    _path_changes.clear()
    for kind, (scene, value, token) in pending.items():
        try:
            idle()
            stop_scan()
            scene.frelled_management.scanning = False
            if kind == 'CENTRAL':
                repository.set_root(value)
                scene.frelled_management.rows.clear()
                scene.frelled_management.known.clear()
                scene.frelled_management.central_size = 'Not checked'
                scene.frelled_management.status = 'Central image repository selected. Existing images remain at their current locations.'
            else:
                with bpy.context.temp_override(scene=scene):
                    if bpy.app.background:
                        bpy.ops.frelled.finish_declaration(directory=value, token=token, action='KEEP')
                    else:
                        bpy.ops.frelled.declare_project('INVOKE_DEFAULT', directory=value, token=token)
            stale()
        except Exception as exc:
            scene.frelled_management.status = str(exc)
        finally:
            redraw()
    return None


def project_path(self):
    from . import project_folder
    scene = bpy.context.scene
    if not scene.frelled_project.directory:
        return ''
    try:
        return str(project_folder.directory(scene))
    except ValueError:
        return scene.frelled_project.directory


class FRELLED_ManagementPaths(bpy.types.PropertyGroup):
    # Window-manager fields are editable views of global/scene state. They are
    # never saved or rewritten as part of project asset relocation.
    central: StringProperty(name='Central image repository', subtype='DIR_PATH',
        get=lambda self: str(repository.root()), set=lambda self, value: queue_path_change('CENTRAL', value),
        description='Choose the central image repository for new exports. Existing images stay at their current locations')
    project: StringProperty(name='Define project folder', subtype='DIR_PATH',
        get=project_path, set=lambda self, value: queue_path_change('PROJECT', value),
        description='Choose or create a project folder and save the Blender viewer there')


def declaration_storage(scene, directory):
    central = repository.root()
    target = Path(bpy.path.abspath(directory)).resolve()/'Assets/Cubes'
    paths = {Path(bpy.path.abspath(ref['directory'])).resolve()
             for ref in shared_images.references(scene).values()}
    paths = {path for path in paths if path.is_dir() and path.parent != target}
    return sorted(str(path) for path in paths if path.parent != central), any(path.parent == central for path in paths)


def placement_description(action, keep_central=False):
    if action == 'CENTRAL':
        return 'Move the converted FITS images to a common central repository.'
    if action in {'MOVE', 'PROJECT'}:
        return "Move the converted FITS images to the current project's Assets/Cubes folder."
    if keep_central:
        return 'Keep the files in the centralise repository.'
    return 'Keep using the files from the above directory without moving them.'


def foreign_message(layout, context, locations):
    browser_lines(layout, context, 'The FITS volume(s) shown here are stored in another project folder :')
    for directory in locations:
        browser_lines(layout, context, directory)
    browser_lines(layout, context, "Please choose whether to move them to a common central repository, move them to the current project folder, or keep using them from the other folder. This is only for file management purposes and won't affect existing projects.")


class FRELLED_OT_declare_project(bpy.types.Operator):
    bl_idname = 'frelled.declare_project'
    bl_label = 'Define project folder'
    directory: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    foreign: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})
    locations: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        from . import project_folder
        if self.token in project_folder._pending:
            project_folder._pending[self.token]['owner'] = 'declaration'
        shared_images.resolve(context.scene)
        locations, central = declaration_storage(context.scene, self.directory)
        self.foreign, self.locations = bool(locations), json.dumps(locations)
        if (locations or central) and not bpy.app.background:
            return context.window_manager.invoke_props_dialog(self, width=450)
        return bpy.ops.frelled.finish_declaration(directory=self.directory, token=self.token, action='KEEP')

    def draw(self, context):
        if self.foreign:
            foreign_message(self.layout, context, json.loads(self.locations))
            choices = [('CENTRAL', 'Centralise data'), ('MOVE', 'Move to project'), ('KEEP', "Don't move")]
        else:
            browser_lines(self.layout, context, 'The FITS volume(s) shown here are stored in the central image repository. Please choose whether to move them to this project folder or keep using them from the central repository.')
            choices = [('KEEP', 'Keep central'), ('MOVE', 'Move to project')]
        row = self.layout.row()
        for action, text in choices:
            op = row.template_popup_confirm('frelled.finish_declaration', text=text, cancel_text='')
            op.directory, op.token, op.action = self.directory, self.token, action
            op.foreign = self.foreign
            op.defer = True

    def execute(self, context):
        return {'FINISHED'}

    def cancel(self, context):
        from . import project_folder
        if project_folder._pending.get(self.token, {}).get('owner') == 'declaration':
            project_folder.discard(self.token)


class FRELLED_OT_finish_declaration(bpy.types.Operator):
    bl_idname = 'frelled.finish_declaration'
    bl_label = 'Define project folder'
    directory: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    foreign: BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})
    defer: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    action: EnumProperty(items=[('MOVE', 'Move to project', ''), ('KEEP', "Don't move", ''), ('CENTRAL', 'Centralise data', '')])

    @classmethod
    def description(cls, context, properties):
        return placement_description(properties.action, keep_central=not properties.foreign)

    def invoke(self, context, event):
        from . import project_folder
        if self.token in project_folder._pending:
            project_folder._pending[self.token]['owner'] = 'finishing'
        return self.execute(context)

    @moving_when(lambda self, context: self.action != 'KEEP')
    def execute(self, context):
        from . import project_folder
        try:
            idle()
            target = project_folder.define_and_save(context.scene, self.directory, image_action=self.action)
            context.scene.frelled_management.status = 'Viewer saved: ' + target.name
            project_folder.resume(self.token)
            redraw()
            return {'FINISHED'}
        except Exception as exc:
            project_folder.discard(self.token)
            self.report({'ERROR'}, str(exc))
            redraw()
            return {'CANCELLED'}


class FRELLED_OT_reuse_location(bpy.types.Operator):
    bl_idname = 'frelled.reuse_location'
    bl_label = 'Images stored in another project'
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=450)

    def draw(self, context):
        from . import jobs
        job = jobs.active
        if not job or job['token'] != self.token:
            browser_lines(self.layout, context, 'This loading operation is no longer active.')
            return
        foreign_message(self.layout, context, [item['directory'] for item in job['foreign_sets']])
        row = self.layout.row()
        for action, text in [('CENTRAL', 'Centralise data'), ('PROJECT', 'Move to project'), ('KEEP', "Don't move")]:
            button = row.row()
            button.enabled = action != 'PROJECT' or bool(job['scene'].frelled_project.directory)
            op = button.template_popup_confirm('frelled.finish_reuse_location', text=text, cancel_text='')
            op.token, op.action = self.token, action
            op.defer = True

    def execute(self, context):
        return {'FINISHED'}

    def cancel(self, context):
        from . import jobs
        if jobs.active and jobs.active['token'] == self.token and jobs.active.get('waiting_location') and not jobs.active.get('answer_pending'):
            jobs.cancel_job()


class FRELLED_OT_finish_reuse_location(bpy.types.Operator):
    bl_idname = 'frelled.finish_reuse_location'
    bl_label = 'Choose image location'
    token: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    defer: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    action: EnumProperty(items=[('CENTRAL', 'Centralise data', ''), ('PROJECT', 'Move to project', ''), ('KEEP', "Don't move", '')])

    @classmethod
    def description(cls, context, properties):
        return placement_description(properties.action)

    def invoke(self, context, event):
        return self.execute(context)

    @moving_when(lambda self, context: self.action != 'KEEP')
    def execute(self, context):
        from . import jobs
        job = jobs.active
        if not job or job['token'] != self.token:
            self.report({'ERROR'}, 'This loading operation is no longer active.')
            return {'CANCELLED'}
        try:
            jobs.finish_reuse_location(job, self.action)
            return {'FINISHED'}
        except Exception as exc:
            jobs.cancel_job()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class FRELLED_ImageSetRow(bpy.types.PropertyGroup):
    selected: BoolProperty(default=False)
    identifier: StringProperty()
    directory: StringProperty()
    source: StringProperty(name='Original FITS file', description='Original FITS file identifying this exported image set')
    detail: StringProperty()
    bytes_text: StringProperty()
    users: StringProperty()


class FRELLED_KnownViewer(bpy.types.PropertyGroup):
    identifier: StringProperty()
    path: StringProperty(name='Saved viewer')
    protected: BoolProperty()


class FRELLED_UL_known_viewers(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row()
        field = row.row()
        field.enabled = False
        field.prop(item, 'path', text='', emboss=False)
        state = 'Packed copy saved' if item.protected else 'External images needed'
        if not Path(item.path).is_file():
            state += ' (unverified file)'
        row.label(text=state)

    def filter_items(self, context, data, propname):
        if not hasattr(data, 'rows') or not data.rows:
            return [], []
        identifier = data.rows[min(data.index, len(data.rows)-1)].identifier
        return [self.bitflag_filter_item if row.identifier == identifier else 0
                for row in getattr(data, propname)], []


class FRELLED_ManagementSettings(bpy.types.PropertyGroup):
    rows: CollectionProperty(type=FRELLED_ImageSetRow)
    known: CollectionProperty(type=FRELLED_KnownViewer)
    known_index: IntProperty()
    index: IntProperty()
    location: EnumProperty(items=[('CENTRAL', 'Central images', ''), ('PROJECT', 'Project images', '')])
    status: StringProperty()
    scanning: BoolProperty(default=False)
    central_size: StringProperty(default='Not checked')
    project_size: StringProperty(default='Not checked')
    packing: StringProperty(default='Packing not checked')
    warning_enabled: BoolProperty(name='Show storage warnings', get=setting_enabled, set=set_enabled,
                                 description='Show a central image storage warning every tenth opening when the limit is exceeded')
    warning_mb: IntProperty(name='Central images (MB)', min=1, soft_max=10_000,
                           get=setting_limit, set=set_limit,
                           description='Central FITS image storage size above which a periodic warning is shown. One MB is one million bytes')


def stop_scan():
    global _scan
    if _scan:
        _scan['stop'].set()
        try:
            _scan['scene'].frelled_management.scanning = False
        except ReferenceError:
            pass
        _scan = None


def begin_scan(scene, location, warning=False, show_browser=True, *, context=None, status=RETRIEVING):
    global _scan
    stop_scan()
    p = scene.frelled_management
    parent = storage(scene, location)
    p.rows.clear()
    p.known.clear()
    p.index = p.known_index = 0
    p.location, p.scanning = location, True
    p.status = status
    messages, stop = queue.Queue(maxsize=200), threading.Event()
    def send(value):
        while not stop.is_set():
            try:
                messages.put(value, timeout=.1)
                return
            except queue.Full:
                pass
    def run():
        try:
            for row in repository.inspect(parent):
                if stop.is_set():
                    return
                if row:
                    send(row)
        except Exception as exc:
            send({'error': str(exc)})
        finally:
            send({'done': True})
    _scan = dict(scene=scene, owner=popup_owner(scene, context), location=location,
                 queue=messages, stop=stop, total=0, warning=warning, show_browser=show_browser,
                 status=status, errors=0, error_messages=[])
    try:
        threading.Thread(target=run, daemon=True, name='FRELLED image inspection').start()
    except Exception as exc:
        _scan = None
        p.scanning = False
        p.status = 'Could not start image retrieval: ' + str(exc)
        redraw()
        raise
    if not bpy.app.timers.is_registered(scan_tick):
        bpy.app.timers.register(scan_tick, first_interval=.1)
    redraw()


def redraw_browser():
    global _browser_popup
    if _browser_region is not None:
        try:
            _browser_region.tag_redraw()
        except ReferenceError:
            pass
    if _browser_popup is not None:
        try:
            _browser_popup.tag_refresh_ui()
        except ReferenceError:
            _browser_popup = None


def close_browser(identifier=None):
    global _browser_popup, _browser_operator, _browser_region
    if identifier is None or identifier == _browser_operator:
        _browser_popup = _browser_operator = _browser_region = None


def scan_tick():
    global _scan
    task = _scan
    if not task:
        return None
    scene, p = task['scene'], task['scene'].frelled_management
    deadline = time.monotonic() + .015
    while time.monotonic() < deadline:
        try:
            row = task['queue'].get_nowait()
        except queue.Empty:
            break
        if row.get('done'):
            measured = size(task['total']) + (' (incomplete)' if task['errors'] else '')
            setattr(p, 'central_size' if task['location'] == 'CENTRAL' else 'project_size', measured)
            p.scanning = False
            p.status = '\n'.join(task['error_messages'])
            _scan = None
            try:
                if task['warning'] and repository.settings()['enabled'] and task['total'] > repository.settings()['limit_mb'] * 1_000_000:
                    bpy.ops.frelled.storage_warning('INVOKE_DEFAULT', measured=measured)
                elif task['show_browser'] and not task['warning']:
                    show_browser(task)
            except Exception as exc:
                task['error_messages'].append('Could not open inspection: ' + str(exc))
            finally:
                p.status = '\n'.join(task['error_messages'])
                redraw_browser()
                redraw()
            return None
        if 'error' in row:
            task['errors'] += 1
            detail = (row['directory'] + ': ' if row.get('directory') else '') + row['error']
            task['error_messages'].append(detail)
            # Keep the progress indicator until retrieval has finished.
            continue
        task['total'] += row['size']
        item = p.rows.add()
        item.identifier, item.directory, item.source = row['id'], row['directory'], row['source']
        item.bytes_text, item.users = str(row['size']), json.dumps(row['users'])
        for user in row['users']:
            known = p.known.add()
            known.identifier, known.path, known.protected = row['id'], user['path'], bool(user['packed'])
        item.detail = f'{row["settings"]["low"]:g} to {row["settings"]["high"]:g} | {", ".join(row["projections"])} | {row["count"]:,} slices'
    redraw_browser()
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            area.tag_redraw()
    return .1


class FRELLED_UL_image_sets(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, 'selected', text='')
        row.label(text=Path(item.source).name)
        row.label(text=size(int(item.bytes_text)))
        row.label(text=f'{len(json.loads(item.users))} known viewers')


class FRELLED_OT_inspect_images(bpy.types.Operator):
    bl_idname = 'frelled.inspect_images'
    bl_label = 'Inspect exported image sets'
    location: EnumProperty(items=[('CENTRAL', 'Central images', ''), ('PROJECT', 'Project images', '')])

    ready: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        place = 'central image repository' if properties.location == 'CENTRAL' else 'project image folder'
        return 'Manage the contents of the ' + place + '.'

    def invoke(self, context, event):
        if not self.ready:
            try:
                idle()
                if _scan and not _scan['warning']:
                    return {'FINISHED'}  # A queued second click must not replace the first request.
                begin_scan(context.scene, self.location, context=context)
            except Exception as exc:
                context.scene.frelled_management.status = str(exc)
                self.report({'ERROR'}, str(exc))
                return {'CANCELLED'}
            return {'FINISHED'}
        return context.window_manager.invoke_props_dialog(self, width=450, confirm_text='Close')

    def draw(self, context):
        global _browser_region, _browser_popup, _browser_operator
        # The popup binding is scoped to this operator, not a retained global
        # region after dismissal. Every close/cancel/load path clears it.
        _browser_region = context.region
        _browser_popup = context.region_popup
        _browser_operator = self.as_pointer()
        p = context.scene.frelled_management
        layout = self.layout.column()
        layout.enabled = not busy()
        browser_lines(layout, context, 'Select exported FITS image sets. Original FITS files are shown for identification.')
        layout.template_list('FRELLED_UL_image_sets', '', p, 'rows', p, 'index', rows=8)
        if p.rows:
            row = p.rows[min(p.index, len(p.rows)-1)]
            browser_lines(layout, context, row.source)
            browser_lines(layout, context, row.detail)
            layout.label(text='Known projects using this data:')
            layout.template_list('FRELLED_UL_known_viewers', '', p, 'known', p, 'known_index', rows=4)
        layout.label(text='Selected: ' + size(sum(int(row.bytes_text) for row in p.rows if row.selected)))
        actions = layout.row()
        actions.enabled = not p.scanning and any(row.selected for row in p.rows)
        actions.operator('frelled.delete_images', text='Delete selected image sets', icon='TRASH')
        move = actions.row()
        move.enabled = bool(context.scene.frelled_project.directory)
        if p.location == 'CENTRAL':
            op = move.operator('frelled.manage_images', text='Move to project')
            op.action, op.selection = 'ADOPT', True
        else:
            op = move.operator('frelled.manage_images', text='Centralise data')
            op.action, op.selection = 'MOVE', True
        if p.scanning:
            layout.operator('frelled.cancel_inspection')
        browser_lines(self.layout, context, p.status)
        layout.template_popup_confirm('frelled.close_image_browser', text='Close', cancel_text='')

    def execute(self, context):
        close_browser(self.as_pointer())
        return {'FINISHED'}

    def cancel(self, context):
        close_browser(self.as_pointer())


class FRELLED_OT_close_image_browser(bpy.types.Operator):
    bl_idname = 'frelled.close_image_browser'
    bl_label = 'Close'

    def execute(self, context):
        close_browser()
        return {'FINISHED'}


class FRELLED_OT_cancel_inspection(bpy.types.Operator):
    bl_idname = 'frelled.cancel_inspection'
    bl_label = 'Cancel inspection'
    def execute(self, context):
        stop_scan()
        context.scene.frelled_management.scanning = False
        context.scene.frelled_management.status = 'Inspection cancelled. Measurements are incomplete.'
        return {'FINISHED'}


def grouped_users(rows):
    result = {}
    for row in rows:
        for user in row['users']:
            previous = result.get(user['path'])
            result[user['path']] = dict(user, packed=bool(user['packed']) and (previous is None or previous['packed']))
    if bpy.data.filepath:
        result = {path: user for path, user in result.items()
                  if Path(path).resolve() != Path(bpy.data.filepath).resolve()}
    return result


def begin_delete(scene, rows, parent, *, context=None):
    """Only confirmed immutable row snapshots cross into the filesystem worker."""
    global _deletion
    if busy():
        raise ValueError('Finish or cancel the current image management operation first.')
    if not rows:
        raise ValueError('Select at least one image set.')
    _deletion = dict(scene=scene, rows=json.loads(json.dumps(rows)), parent=str(parent),
                     location=scene.frelled_management.location, owner=popup_owner(scene, context),
                     queue=queue.Queue(), thread=None, primed=False)
    scene.frelled_management.status = DELETING
    redraw()
    if not bpy.app.timers.is_registered(delete_tick):
        bpy.app.timers.register(delete_tick, first_interval=.15)


def delete_tick():
    global _deletion
    task = _deletion
    if not task:
        return None
    if not task['primed']:
        task['primed'] = True
        redraw_browser()
        redraw()
        if not bpy.app.background:
            return .1  # Paint the disabled browser before filesystem work starts.
    if task['thread'] is None:
        rows, parent, messages = task['rows'], task['parent'], task['queue']
        def run():
            failures = []
            for row in rows:
                try:
                    repository.delete(row['directory'], parent, row['users'], row['id'])
                except Exception as exc:
                    failures.append(str(exc))
            messages.put(failures)
        task['thread'] = threading.Thread(target=run, daemon=True, name='FRELLED image deletion')
        try:
            task['thread'].start()
        except Exception as exc:
            _deletion = None
            task['scene'].frelled_management.status = 'Could not start image deletion: ' + str(exc)
            redraw_browser()
            redraw()
            return None
    try:
        failures = task['queue'].get_nowait()
    except queue.Empty:
        return .1
    try:
        scene = task['scene']
        refresh_availability(scene)
        _deletion = None
        begin_scan(scene, task['location'], show_browser=False, status=DELETING)
        if failures:
            _scan['error_messages'].append('Some sets could not be deleted: ' + '; '.join(failures))
    except Exception as exc:
        _deletion = None
        try:
            task['scene'].frelled_management.status = 'Could not refresh image inspection: ' + str(exc)
        except ReferenceError:
            pass
        redraw()
    return None


class FRELLED_OT_delete_images(bpy.types.Operator):
    bl_idname = 'frelled.delete_images'
    bl_label = 'Confirm deletion of image sets'
    bl_description = 'Delete the exported image sets created from FITS data. Any other projects using these will require the images to be regenerated.'
    payload: StringProperty(options={'HIDDEN'})
    parent: StringProperty(options={'HIDDEN'})
    known: CollectionProperty(type=FRELLED_KnownViewer)
    known_index: IntProperty()

    def invoke(self, context, event):
        try:
            idle()
            p = context.scene.frelled_management
            if p.scanning:
                raise ValueError('Finish or cancel inspection first.')
            self.parent = str(storage(context.scene, p.location))
            selected = []
            for row in p.rows:
                if row.selected:
                    repository.checked_files(row.directory, self.parent)
                    selected.append(dict(id=row.identifier, directory=row.directory, size=int(row.bytes_text), users=repository.users(row.identifier)))
            if not selected:
                raise ValueError('Select at least one image set.')
            self.payload = json.dumps(selected)
            self.known.clear()
            for user in grouped_users(selected).values():
                item = self.known.add()
                item.path, item.protected = user['path'], bool(user['packed'])
            return context.window_manager.invoke_props_dialog(self, width=450, confirm_text='Delete image sets')
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}

    def draw(self, context):
        rows = json.loads(self.payload)
        users = grouped_users(rows)
        browser_lines(self.layout, context, 'WARNING ! These images are shared with the following known projects:' if users else 'Are you sure you want to delete these image sets?', icon='ERROR' if users else 'QUESTION')
        if users:
            self.layout.template_list('FRELLED_UL_known_viewers', '', self, 'known', self, 'known_index', rows=5)
        if any(row['id'] in shared_images.references(context.scene) for row in rows):
            browser_lines(self.layout, context, 'The current viewer also uses these images. Use "Pack FITS images" to include the images directly in the .blend file, otherwise they will need to be regenerated if you delete them.')
        self.layout.label(text=f'{len(rows)} image sets, ' + size(sum(row['size'] for row in rows)))
        browser_lines(self.layout, context, 'This deletes image sets created from FITS data (PNG, TIFF or EXR files). It does not delete your FITS files.')

    def execute(self, context):
        try:
            idle()
            begin_delete(context.scene, json.loads(self.payload), self.parent, context=context)
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def main_move_action(scene):
    if not scene.frelled_project.directory:
        return 'MOVE'
    central = repository.root()
    return 'ADOPT' if any(Path(bpy.path.abspath(ref['directory'])).resolve().parent == central
                          for ref in shared_images.references(scene).values()) else 'MOVE'


def selected_image_rows(scene, location):
    p = scene.frelled_management
    if p.scanning or p.location != location:
        raise ValueError('Finish inspecting the selected image folder first.')
    rows = [dict(id=row.identifier, directory=row.directory, source=row.source,
                 size=int(row.bytes_text), users=repository.users(row.identifier))
            for row in p.rows if row.selected]
    if not rows:
        raise ValueError('Select at least one image set.')
    return rows


def project_move_rows(scene, selection=False):
    if selection:
        return selected_image_rows(scene, 'CENTRAL')
    else:
        refs = shared_images.references(scene)
        central = repository.root()
        rows = [dict(id=key, directory=str(Path(bpy.path.abspath(ref['directory'])).resolve()),
                     source=ref['record']['request']['source'])
                for key, ref in refs.items()
                if Path(bpy.path.abspath(ref['directory'])).resolve().parent == central]
    if not rows:
        raise ValueError('No required image sets are stored in the central repository.')
    return rows


class FRELLED_OT_manage_images(bpy.types.Operator):
    bl_idname = 'frelled.manage_images'
    bl_label = 'Manage exported FITS images'
    action: EnumProperty(items=[('PACK', 'Pack FITS images', ''), ('MOVE', 'Centralise data', ''),
                                ('ADOPT', 'Move to project', '')])
    selection: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    defer: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    summary: StringProperty(options={'HIDDEN'})
    payload: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    project: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    central: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    unrelated: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        if properties.action == 'PACK':
            return 'Pack the volumetric FITS images (image files) directly into this .blend file. Save the file afterwards for this to take effect !'
        if properties.action == 'ADOPT':
            if properties.selection:
                return "Move the selected image sets into the current project's Assets/Cubes folder."
            return "Move all FITS volumetric image sets (image files) used by this viewer from the central repository into the current project's Assets/Cubes folder."
        if properties.selection:
            return 'Move the selected FITS volumetric image sets (image files) to the centralised repository.'
        return "Move all FITS volumetric image sets (image files) in this project's Assets/Cubes folder to the centralised repository."

    def invoke(self, context, event):
        try:
            idle()
            if self.action == 'PACK':
                self.summary = 'Pack all referenced FITS slices (' + size(shared_images.estimate(context.scene)) + ' of external PNGs). Save afterwards to retain the packed images. Original FITS files remain external.'
            elif self.action == 'ADOPT':
                from . import project_folder
                self.project = str(project_folder.directory(context.scene))
                self.central = str(repository.root())
                shared_images.resolve(context.scene)
                rows = project_move_rows(context.scene, self.selection)
                self.payload = json.dumps(rows)
                refs = shared_images.references(context.scene)
                self.unrelated = ', '.join(Path(row['source']).name for row in rows if row['id'] not in refs)
                self.summary = f'Move {len(rows)} image sets into this project\'s "Assets/Cubes" folder.'
            else:
                from . import project_folder
                self.project = str(project_folder.directory(context.scene))
                self.central = str(repository.root())
                rows = (selected_image_rows(context.scene, 'PROJECT') if self.selection else
                        [r for r in repository.inspect(storage(context.scene, 'PROJECT')) if r and 'id' in r])
                self.payload = json.dumps(rows)
                self.summary = f'Move {len(rows)} image sets ({size(sum(r["size"] for r in rows))}) centrally. Known viewers: ' + ', '.join(sorted({u['path'] for r in rows for u in r['users']}))
            self.defer = self.action != 'PACK'
            return context.window_manager.invoke_props_dialog(self, width=450, confirm_text='Pack' if self.action == 'PACK' else 'Move images')
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}

    def draw(self, context):
        browser_lines(self.layout, context, self.summary)
        if self.unrelated:
            browser_lines(self.layout, context, 'WARNING ! These selected image sets are not currently required by this project: ' + self.unrelated, icon='ERROR')
            browser_lines(self.layout, context, 'Move them into this project anyway?')

    @moving_when(lambda self, context: self.action in {'MOVE', 'ADOPT'})
    def execute(self, context):
        try:
            idle()
            if self.action == 'PACK':
                shared_images.pack(context.scene)
            elif self.action == 'ADOPT':
                from . import project_folder
                if self.project and (str(project_folder.directory(context.scene)) != self.project
                                     or str(repository.root()) != self.central):
                    raise ValueError('The project folder or central repository changed. Inspect and confirm the move again.')
                rows = json.loads(self.payload) if self.payload else project_move_rows(context.scene, self.selection)
                shared_images.move_to_project(context.scene, rows)
            else:
                from . import project_folder
                if self.project and (str(project_folder.directory(context.scene)) != self.project
                                     or str(repository.root()) != self.central):
                    raise ValueError('The project folder or central repository changed. Inspect and confirm the move again.')
                rows = (json.loads(self.payload) if self.payload else selected_image_rows(context.scene, 'PROJECT')) if self.selection else None
                shared_images.move_to_central(context.scene, rows)
            refresh_availability(context.scene)
            context.scene.frelled_management.status = {
                'PACK': 'Images packed. Save the viewer to retain them.',
                'MOVE': 'Project images moved centrally.',
                'ADOPT': 'Images moved into the project.'}[self.action]
            if self.action != 'PACK' and context.scene.frelled_management.rows:
                begin_scan(context.scene, context.scene.frelled_management.location, show_browser=False)
            return {'FINISHED'}
        except Exception as exc:
            refresh_availability(context.scene)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


def missing_items(self, context):
    refs = shared_images.references(context.scene)
    missing = json.loads(context.scene.get('frelled_missing_image_sets', '[]'))
    return [(key, Path(refs[key]['record']['request']['source']).name + ' [' + key[:8] + ']', '') for key in missing if key in refs]


class FRELLED_OT_recover_images(bpy.types.Operator):
    bl_idname = 'frelled.recover_images'
    bl_label = 'Recover missing image sets'
    bl_description = 'Open a panel to find missing FITS images for the FITS volume, or regenerate them if they cannot be found.'
    identifier: EnumProperty(name='Missing image set', items=missing_items)
    action: EnumProperty(name='Action', items=[('LOCATE', 'Locate images', ''), ('REGENERATE', 'Regenerate', '')])
    directory: StringProperty(name='Images directory', subtype='DIR_PATH',
        description='Directory containing the FITS images converted from the FITS file.')
    source: StringProperty(name='FITS source (optional replacement)', subtype='FILE_PATH',
        description='Optionally, locate the FITS file to use for regeneration, otherwise FRELLED will try to use the original FITS file.')
    destination: EnumProperty(name='Regenerate in', items=[
        ('CENTRAL', 'Central repository', 'Regenerate the images in the central repository.'),
        ('PROJECT', 'Project folder', 'Regenerate the images in the current project folder.')])

    def invoke(self, context, event):
        shared_images.resolve(context.scene)
        self.destination = 'PROJECT' if context.scene.frelled_project.directory else 'CENTRAL'
        if not missing_items(self, context):
            self.report({'INFO'}, 'No required image sets are missing.')
            return {'CANCELLED'}
        self.identifier = missing_items(self, context)[0][0]
        return context.window_manager.invoke_props_dialog(self, width=450, confirm_text='Apply')

    def draw(self, context):
        layout = self.layout
        browser_lines(layout, context, 'Required exported images could not be found. Select a missing set to locate or regenerate using their previous settings.')
        layout.label(text='Missing image set')
        layout.prop(self, 'identifier', text='')
        layout.prop(self, 'action')
        if self.action == 'LOCATE':
            layout.label(text='Images directory')
            layout.prop(self, 'directory', text='')
        elif self.action == 'REGENERATE':
            ref = shared_images.references(context.scene).get(self.identifier)
            if ref:
                layout.label(text='Recorded FITS source:')
                browser_lines(layout, context, ref['record']['request']['source'])
            layout.label(text='FITS source (optional replacement)')
            layout.prop(self, 'source', text='')
            row = layout.row(align=True)
            row.prop_enum(self, 'destination', 'CENTRAL')
            project = row.row(align=True)
            project.enabled = bool(context.scene.frelled_project.directory)
            project.prop_enum(self, 'destination', 'PROJECT')

    def execute(self, context):
        try:
            idle()
            if self.action == 'LOCATE':
                shared_images.locate(context.scene, self.identifier, bpy.path.abspath(self.directory))
                if not refresh_availability(context.scene):
                    context.scene.frelled_management.status = 'Images located. Save the viewer to retain updated references.'
            else:
                from . import image_recovery
                if self.destination == 'PROJECT':
                    from . import project_folder
                    project_folder.directory(context.scene)
                image_recovery.start(context.scene, self.identifier, self.source,
                                     central=self.destination == 'CENTRAL', accept_changed=True)
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}


class FRELLED_OT_cancel_recovery(bpy.types.Operator):
    bl_idname = 'frelled.cancel_image_recovery'
    bl_label = 'Cancel image recovery'
    def execute(self, context):
        from . import image_recovery
        image_recovery.cancel()
        context.scene.frelled_management.status = 'Recovery cancelled. Existing images retained.'
        return {'FINISHED'}


class FRELLED_OT_storage_warning(bpy.types.Operator):
    bl_idname = 'frelled.storage_warning'
    bl_label = 'Central image storage – file size notification'
    bl_description = 'Close this file size notification'
    measured: StringProperty()
    suppress: BoolProperty(name="Don't show this message again")
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=300, confirm_text='Close')
    def draw(self, context):
        measured_lines(self.layout, context,
            f'Central FITS images occupy {self.measured}. Use "Project management" in "FITS Management" to inspect or remove exported images.',
            (300-8) * (context.preferences.system.ui_scale or 1.))
        self.layout.prop(self, 'suppress')
        op = self.layout.template_popup_confirm('frelled.open_management', text='Open project management', cancel_text='')
        op.suppress = self.suppress
        self.layout.template_popup_confirm('', cancel_text='Close')
    def execute(self, context):
        if self.suppress:
            repository.settings(enabled=False)
        return {'FINISHED'}
    def cancel(self, context):
        if self.suppress:
            repository.settings(enabled=False)


class FRELLED_OT_open_management(bpy.types.Operator):
    bl_idname = 'frelled.open_management'
    bl_label = 'Open Project management'
    bl_description = 'Open the project management tab to check where the image data sets are stored and, if necessary, remove them.'
    suppress: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    def execute(self, context):
        if self.suppress:
            repository.settings(enabled=False)
        # The native popup confirmation closes before its sidebar is changed.
        window = context.window
        def open_panel():
            if window in bpy.context.window_manager.windows.values():
                for area in window.screen.areas:
                    if area.type == 'VIEW_3D':
                        area.spaces.active.show_region_ui = True
                        region = next((r for r in area.regions if r.type == 'UI'), None)
                        if region:
                            region.active_panel_category = 'FITS Management'
                        area.tag_redraw()
            return None
        if bpy.app.background:
            open_panel()
        else:
            bpy.app.timers.register(open_panel, first_interval=.05)
        return {'FINISHED'}


class FRELLED_PT_project_management(ViewerPanel, bpy.types.Panel):
    bl_category = 'FITS Management'
    bl_label = 'Project management'
    bl_order = 10
    def draw(self, context):
        from . import panel_help, image_recovery
        p, layout = context.scene.frelled_management, self.layout
        panel_help.heading(layout, 'Manage exported FITS images', 'project_management')
        paths = context.window_manager.frelled_management_paths
        layout.label(text='Central image repository')
        layout.prop(paths, 'central', text='')
        layout.label(text='Define project folder')
        layout.prop(paths, 'project', text='')
        for location, title, value in [('CENTRAL', 'Central images', p.central_size), ('PROJECT', 'Project images', p.project_size)]:
            row = layout.row()
            row.enabled = location == 'CENTRAL' or bool(context.scene.frelled_project.directory)
            split = row.split(factor=.72)
            split.label(text=title + ': ' + value)
            split.operator('frelled.inspect_images', text='Inspect').location = location
        row = layout.row()
        move = row.row()
        move.enabled = bool(context.scene.frelled_project.directory)
        action = main_move_action(context.scene)
        op = move.operator('frelled.manage_images', text='Move to project' if action == 'ADOPT' else 'Centralise data')
        op.action, op.selection = action, False
        row.operator('frelled.manage_images', text='Pack FITS images').action = 'PACK'
        layout.label(text=p.packing)
        layout.prop(p, 'warning_enabled')
        if json.loads(context.scene.get('frelled_missing_image_sets', '[]')):
            layout.operator('frelled.recover_images')
        if p.scanning:
            layout.operator('frelled.cancel_inspection')
        if image_recovery.active:
            layout.operator('frelled.cancel_image_recovery')
        if p.status and not image_recovery.active:
            panel_lines(layout, context, p.status)
        if context.scene.frelled_project.status:
            panel_lines(layout, context, context.scene.frelled_project.status)
        if _moving or operations.message == MOVING:
            layout.label(text=MOVING)
        if image_recovery.active:
            layout.label(text='Regenerating images, please wait...')


def startup():
    global _opened
    if bpy.app.background:
        return
    scene = bpy.context.scene
    if not scene.get('frelled_viewer'):
        return
    restore_progress(scene)
    file = bpy.data.filepath
    if file and file not in _opened_files:
        shared_images.saved(file)
        _opened_files.add(file)
    missing = refresh_availability(scene)
    if missing and file not in _prompted:
        _prompted.add(file)
        bpy.ops.frelled.recover_images('INVOKE_DEFAULT')
    if not _opened:
        _opened = True
        if repository.record_opening() and not _scan:
            begin_scan(scene, 'CENTRAL', warning=True)


@bpy.app.handlers.persistent
def before_load(_):
    global _browser_region, _moving, _deletion
    if _deletion and _deletion['thread'] is not None:
        # Do not let a new file/settings change redirect an in-flight registry mutation.
        _deletion['thread'].join()
    _deletion = None
    _moving = 0
    _browser_region = None
    close_browser()
    stop_scan()
    shared_images.invalidate()
    from . import image_recovery
    image_recovery.cancel()
    _opened_files.clear()
    _prompted.clear()
    _path_changes.clear()


CLASSES = (FRELLED_ImageSetRow, FRELLED_KnownViewer, FRELLED_ManagementPaths, FRELLED_ManagementSettings, FRELLED_UL_image_sets, FRELLED_UL_known_viewers,
           FRELLED_OT_declare_project, FRELLED_OT_finish_declaration, FRELLED_OT_reuse_location, FRELLED_OT_finish_reuse_location,
           FRELLED_OT_inspect_images, FRELLED_OT_close_image_browser, FRELLED_OT_cancel_inspection, FRELLED_OT_delete_images,
           FRELLED_OT_manage_images, FRELLED_OT_recover_images, FRELLED_OT_cancel_recovery,
           FRELLED_OT_storage_warning, FRELLED_OT_open_management, FRELLED_PT_project_management)


def register():
    bpy.types.Scene.frelled_management = PointerProperty(type=FRELLED_ManagementSettings)
    bpy.types.WindowManager.frelled_management_paths = PointerProperty(type=FRELLED_ManagementPaths)
    bpy.app.handlers.load_pre.append(before_load)


def unregister():
    before_load(None)
    if bpy.app.timers.is_registered(apply_path_changes):
        bpy.app.timers.unregister(apply_path_changes)
    if bpy.app.timers.is_registered(scan_tick):
        bpy.app.timers.unregister(scan_tick)
    if bpy.app.timers.is_registered(delete_tick):
        bpy.app.timers.unregister(delete_tick)
    bpy.app.handlers.load_pre.remove(before_load)
    del bpy.types.Scene.frelled_management
    del bpy.types.WindowManager.frelled_management_paths
