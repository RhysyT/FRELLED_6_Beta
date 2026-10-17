"""Transactional, scene-scoped Analysis FITS header editor in a native window."""
import json
from pathlib import Path

import bpy
from bpy.props import CollectionProperty, IntProperty, StringProperty, EnumProperty, BoolProperty
from bpy_extras.io_utils import ExportHelper
from astropy.io import fits

from . import fits_headers as science, help_window_geometry as geometry

_handles = {}


def records(scene):
    return json.loads(scene.get('frelled_header_overrides', '{}'))


def record_for(scene, path):
    return records(scene).get(str(Path(path).resolve()))


def provide(path):
    scene = bpy.context.scene
    return record_for(scene, path) if scene else None


def store(scene, path, record):
    data = records(scene)
    previous = data.get(path)
    from . import navigation, analysis, coordinates
    # An unrelated BUNIT/comment edit must not reset a manually chosen rest
    # frequency. Only a change to header rest-frequency keywords synchronises it.
    try:
        disk = None if previous and record else science.original(path)
        old_header = fits.Header.fromstring((previous or disk)['header'])
        new_header = fits.Header.fromstring((record or disk)['header'])
        update_rest = coordinates.header_rest(old_header) != coordinates.header_rest(new_header)
    except (OSError, ValueError):
        update_rest = False
    if record: data[path] = record
    else: data.pop(path, None)
    scene['frelled_header_overrides'] = json.dumps(data)
    # The header is an independent cache identity: file stat is unchanged.
    navigation._sources.pop(scene.as_pointer(), None)
    active_path = scene.frelled_analysis.filepath
    if active_path and str(Path(bpy.path.abspath(active_path)).resolve()) == path:
        analysis.refresh_source(scene.frelled_analysis, bpy.context, update_rest=update_rest)
        if scene.frelled_analysis.source_shape:
            scene.frelled_analysis.status = ('Header modifications accepted.' if record else 'File header restored.')+' Press "Redraw" to update existing axes.'
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas: area.tag_redraw()


def is_editor(context):
    return bool(context.window and context.window.screen.get('frelled_header_window') and
                context.area and context.area.type == 'PROPERTIES')


def idle(context):
    from . import operations
    return bool(context.scene and not operations.busy())


def state(context):
    return context.window.screen.frelled_header_editor


class FRELLED_HeaderCard(bpy.types.PropertyGroup):
    keyword: StringProperty(name='Keyword', description='Edit the FITS keyword name')
    value: StringProperty(name='Value', description='Edit the value. Use quoted text, a number, T or F. Two apostrophes represent an apostrophe inside quoted text')
    comment: StringProperty(name='Comment', description='Edit the explanation or units attached to this keyword')
    original: StringProperty(options={'HIDDEN'})


class FRELLED_HeaderEditor(bpy.types.PropertyGroup):
    rows: CollectionProperty(type=FRELLED_HeaderCard)
    index: IntProperty(default=0)
    base: StringProperty()
    status: StringProperty()


def populate(p, record):
    p.rows.clear()
    for card in fits.Header.fromstring(record['header']).cards:
        row = p.rows.add()
        row.keyword, row.value, row.comment = card.keyword, science.value_text(card), card.comment
        row.original = card.image
    p.index = 0


def draft(p):
    header = fits.Header()
    for i, row in enumerate(p.rows, 1):
        try:
            original = fits.Card.fromstring(row.original) if row.original else None
            if original and (row.keyword, row.value, row.comment) == (original.keyword, science.value_text(original), original.comment):
                card = original
            else:
                card = science.make_card(row.keyword, row.value, row.comment)
            header.append(card, end=True)
        except Exception as exc:
            raise ValueError(f'Row {i} ({row.keyword}): {exc}') from exc
    header.tostring().encode('ascii')
    return header


def check(p, scene):
    base = json.loads(p.base)
    if science.identity(base['identity'][0]) != base['identity']:
        raise ValueError('The FITS file changed on disk. Use "Revert" to read it again.')
    if str(Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve()) != base['identity'][0]:
        raise ValueError('The Analysis FITS selection changed. Close this editor and open the selected file.')
    return base


def revert(context):
    p = state(context)
    old = json.loads(p.base)
    path = old['identity'][0]
    base = science.original(path)
    store(context.scene, path, None)
    p.base = json.dumps(base)
    populate(p, base)
    p.status = 'Original file header restored.'


def close(context):
    _handles.pop(context.window.as_pointer(), None)
    bpy.ops.wm.window_close()


def open_editor(context):
    if bpy.app.background: raise ValueError('Open the header editor in an interactive Blender window.')
    scene = context.scene
    path = str(Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve())
    for window in context.window_manager.windows:
        if window.scene == scene and window.screen.get('frelled_header_window'):
            handle = _handles.get(window.as_pointer())
            if handle: geometry.show(handle)
            return window
    base = science.original(path)
    accepted = record_for(scene, path)
    # Still allow reopening a stale override so "Revert" can resolve it.
    stale = bool(accepted and accepted['identity'] != base['identity'])
    before = {w.as_pointer() for w in context.window_manager.windows}
    native_before = geometry.handles()
    bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
    window = next(w for w in context.window_manager.windows if w.as_pointer() not in before)
    window.scene = scene
    screen = window.screen
    screen['frelled_header_window'] = True
    screen.name = 'FRELLED — Edit FITS header'
    p = screen.frelled_header_editor
    p.base = json.dumps(accepted if stale else base)
    populate(p, accepted or base)
    p.status = 'File changed on disk. Use "Revert" before accepting.' if stale else 'Edit values, then choose "Accept". Text values use apostrophes.'
    area = screen.areas[0]
    area.type = 'PROPERTIES'
    area.spaces.active.context = 'SCENE'
    area.spaces.active.show_region_header = False
    new_handles = geometry.handles()-native_before
    if len(new_handles) == 1:
        handle = new_handles.pop()
        _handles[window.as_pointer()] = handle
        geometry.size_new(handle, screen.name)
        user, _ = geometry.api()
        monitor, rect = geometry.dimensions(handle)
        width = min(1050, monitor.work.right-monitor.work.left)
        height = min(720, monitor.work.bottom-monitor.work.top)
        user.SetWindowPos(handle, None, monitor.work.left+(monitor.work.right-monitor.work.left-width)//2,
                          monitor.work.top+(monitor.work.bottom-monitor.work.top-height)//2, width, height, 0x0044)
    return window


class FRELLED_OT_header_open(bpy.types.Operator):
    bl_idname = 'frelled.header_open'
    bl_label = 'Edit FITS header'
    bl_description = 'Edit the Analysis FITS file header in memory, without altering the file itself'

    @classmethod
    def poll(cls, context): return idle(context) and bool(context.scene.frelled_analysis.filepath.strip())

    def execute(self, context):
        try: open_editor(context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_header_add(bpy.types.Operator):
    bl_idname = 'frelled.header_add'
    bl_label = 'Add new'
    bl_description = 'Add a new keyword row and enter its name, value and optional comment'

    def execute(self, context):
        p = state(context)
        p.rows.add()
        p.index = len(p.rows)-1
        return {'FINISHED'}


class FRELLED_OT_header_revert(bpy.types.Operator):
    bl_idname = 'frelled.header_revert'
    bl_label = 'Revert'
    bl_description = 'Undo all modifications and restore the header to its original values.'

    def execute(self, context):
        try: revert(context)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_header_cancel(bpy.types.Operator):
    bl_idname = 'frelled.header_cancel'
    bl_label = 'Cancel'
    bl_description = 'Discard all modifications and close the window.'

    def execute(self, context):
        p = state(context)
        store(context.scene, json.loads(p.base)['identity'][0], None)
        close(context)
        return {'FINISHED'}


class FRELLED_OT_header_accept(bpy.types.Operator):
    bl_idname = 'frelled.header_accept'
    bl_label = 'Accept'
    bl_description = 'Use the edited header for subsequent Analysis FITS operations and close the editor'
    confirmed: BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context): return is_editor(context) and idle(context)

    def invoke(self, context, event):
        try:
            p = state(context); base = check(p, context.scene)
            changed = science.protected_changes(fits.Header.fromstring(base['header']), draft(p))
            if changed:
                self.confirmed = True
                return context.window_manager.invoke_confirm(self, event, title='Edit protected FITS keywords?',
                    message='Changing '+', '.join(changed)+' can misinterpret data or make the file unreadable. Apply anyway?',
                    confirm_text='Apply anyway', icon='ERROR')
            return self.execute(context)
        except Exception as exc:
            state(context).status = str(exc)
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}

    def execute(self, context):
        try:
            p = state(context); base = check(p, context.scene); header = draft(p)
            if science.protected_changes(fits.Header.fromstring(base['header']), header) and not self.confirmed:
                raise ValueError('Protected keyword edits require confirmation with "Accept".')
            record = science.edited_record(base, header)
            store(context.scene, base['identity'][0], record if record['header'] != base['header'] else None)
            close(context)
        except Exception as exc:
            state(context).status = str(exc)
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


def columns(layout):
    split = layout.split(factor=.20, align=True)
    keyword = split.row(align=True)
    rest = split.split(factor=.48, align=True)
    return keyword, rest.row(align=True), rest.row(align=True)


class FRELLED_UL_header_cards(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        key, value, comment = columns(layout)
        key.prop(item, 'keyword', text='', emboss=True)
        value.prop(item, 'value', text='', emboss=True)
        comment.prop(item, 'comment', text='', emboss=True)


class FRELLED_PT_header_editor(bpy.types.Panel):
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'scene'
    bl_label = 'Edit FITS header'
    bl_options = {'HIDE_HEADER'}

    @classmethod
    def poll(cls, context): return is_editor(context)

    def draw(self, context):
        p = state(context); layout = self.layout
        layout.enabled = idle(context)
        base = json.loads(p.base) if p.base else None
        if not base:
            layout.label(text='Reopen "Edit FITS header" from "Coordinate configuration".')
            return
        from .catalogue_help import wrapped_label
        wrapped_label(layout, context, 'Displays the FITS header for the Analysis file. Click on a keyword, its value, or comment field to edit it. Protected values can be edited but will raise a warning.')
        wrapped_label(layout, context, 'NOTE 1 : You MUST press "Accept" before the changes have any effect !')
        wrapped_label(layout, context, 'NOTE 2 : Changes here apply only to the data loaded internally into FRELLED. The actual FITS file itself is not altered. For that, use "Save modifications" in the "Coordinate configuration" panel.')
        layout.separator()
        layout.label(text=Path(base['identity'][0]).name+' — HDU '+str(base['hdu']))
        if base.get('compressed'):
            layout.label(text='Tiled image: ZNAXIS keywords describe the image. NAXIS keywords describe its table.')
        key, value, comment = columns(layout)
        key.label(text='Keyword'); value.label(text='Value'); comment.label(text='Comment')
        rows = max(4, min(18, int(context.region.height/(20*context.preferences.system.ui_scale))-17))
        layout.template_list('FRELLED_UL_header_cards', '', p, 'rows', p, 'index', rows=rows)
        layout.operator('frelled.header_add')
        wrapped_label(layout, context, p.status)
        row = layout.row(align=True)
        row.operator('frelled.header_cancel')
        row.operator('frelled.header_revert')
        row.operator('frelled.header_accept', depress=True)


class FRELLED_OT_header_save_as(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.header_save_as'
    bl_label = 'Save modified FITS'
    bl_description = 'Save the accepted header modifications and original data bytes to the selected FITS file'
    filename_ext = '.fits'
    check_extension = False
    filter_glob: StringProperty(default='*.fits;*.fit;*.fts;*.fz;*.fits.gz', options={'HIDDEN'})
    source: StringProperty(options={'HIDDEN'})
    snapshot: StringProperty(options={'HIDDEN'})
    check_existing: BoolProperty(default=True, options={'HIDDEN'})

    def execute(self, context):
        try:
            record = json.loads(self.snapshot)
            science.save(self.source, bpy.path.abspath(self.filepath), record, overwrite=True)
            if Path(bpy.path.abspath(self.filepath)).resolve() == Path(self.source).resolve():
                store(context.scene, self.source, None)
            self.report({'INFO'}, 'Saved modified FITS: '+self.filepath)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_header_save(bpy.types.Operator):
    bl_idname = 'frelled.header_save'
    bl_label = 'Save modifications'
    bl_description = 'Save the modified FITS header either as a new file or by overwriting the existing file (opens a choice confirmation window).'
    mode: EnumProperty(name='Destination', default='NEW', items=[
        ('NEW', 'New filename', 'Choose a destination filename'),
        ('OVERWRITE', 'Overwrite Analysis FITS', 'Replace the Analysis FITS file with the accepted header edits')])
    source: StringProperty(options={'HIDDEN'})
    snapshot: StringProperty(options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return idle(context) and bool(context.scene.frelled_analysis.filepath.strip())

    def invoke(self, context, event):
        try:
            self.source = str(Path(bpy.path.abspath(context.scene.frelled_analysis.filepath)).resolve())
            record = science.current(self.source)
            if not record: raise ValueError('No accepted header modifications to save.')
            self.snapshot = json.dumps(record)
            return context.window_manager.invoke_props_dialog(self, width=530, confirm_text='Continue')
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}

    def draw(self, context):
        self.layout.prop(self, 'mode', expand=True)
        self.layout.label(text=Path(self.source).name)
        if self.mode == 'OVERWRITE': self.layout.label(text='This replaces the original file on disk.', icon='ERROR')
        self.layout.label(text='Protected edits are written exactly, even if the resulting file is invalid.')

    def execute(self, context):
        try:
            if self.mode == 'NEW':
                path = Path(self.source)
                name = path.name[:-8]+'_modified.fits.gz' if path.name.lower().endswith('.fits.gz') else path.stem+'_modified.fits'
                bpy.ops.frelled.header_save_as('INVOKE_DEFAULT', source=self.source, snapshot=self.snapshot,
                                             filepath=str(path.with_name(name)))
            else:
                science.save(self.source, self.source, json.loads(self.snapshot), overwrite=True)
                store(context.scene, self.source, None)
                self.report({'INFO'}, 'Saved modifications to '+self.source)
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}
        return {'FINISHED'}


def maintain():
    windows = {w.as_pointer(): w for w in bpy.context.window_manager.windows}
    for pointer in list(_handles):
        if pointer not in windows: _handles.pop(pointer)
    valid = geometry.handles() if _handles else set()
    for pointer, window in windows.items():
        if not window.screen.get('frelled_header_window'): continue
        handle = _handles.get(pointer)
        if handle in valid: geometry.set_title(handle, 'FRELLED — Edit FITS header')
        for area in window.screen.areas:
            if area.type != 'PROPERTIES': continue
            area.spaces.active.context = 'SCENE'
            nav = next((r for r in area.regions if r.type == 'NAVIGATION_BAR'), None)
            if nav and nav.width > 1:
                with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == 'WINDOW')):
                    bpy.ops.screen.region_toggle(region_type='NAVIGATION_BAR')
    return .5


CLASSES = (FRELLED_HeaderCard, FRELLED_HeaderEditor, FRELLED_OT_header_open,
           FRELLED_OT_header_add, FRELLED_OT_header_revert, FRELLED_OT_header_cancel,
           FRELLED_OT_header_accept, FRELLED_UL_header_cards, FRELLED_PT_header_editor,
           FRELLED_OT_header_save_as, FRELLED_OT_header_save)


def register():
    for cls in CLASSES: bpy.utils.register_class(cls)
    bpy.types.Screen.frelled_header_editor = bpy.props.PointerProperty(type=FRELLED_HeaderEditor, options={'SKIP_SAVE'})
    science.provider = provide
    if not bpy.app.background: bpy.app.timers.register(maintain, first_interval=.5)


def unregister():
    if bpy.app.timers.is_registered(maintain): bpy.app.timers.unregister(maintain)
    science.provider = None
    _handles.clear()
    del bpy.types.Screen.frelled_header_editor
    for cls in reversed(CLASSES): bpy.utils.unregister_class(cls)
