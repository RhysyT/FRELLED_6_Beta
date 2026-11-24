"""Editable Markdown help templates for the FRELLED panels."""
import hashlib

import bpy
from bpy.props import EnumProperty
from .catalogue_help import read_section, wrapped_label
from . import help_window_geometry as geometry

# Advanced-query help remains independent.
PAGES = {
    'recreation': ('I Should Be Working', 'management-recreation.md'),
    'encoding': ('Encoding and performance controls', 'management-encoding.md'),
    'components': ('Visibility and selection', 'management-components.md'),
    'project_management': ('Project management', 'management-projects.md'),
    'blender_controls': ('Blender controls', 'management-blender.md'),
    'safety_limits': ('Safety limits', 'management-safety-limits.md'),
    'survey_mirrors': ('Survey mirrors', 'management-survey-mirrors.md'),
    'main': ('Main data controls', 'display-main.md'),
    'particles': ('Particle display', 'display-particles.md'),
    'volumes': ('Multi-volume display', 'display-volumes.md'),
    'loading': ('Display controls', 'display-controls.md'),
    'advanced': ('Advanced import options', 'display-import.md'),
    'display_advanced': ('Advanced display controls', 'display-advanced.md'),
    'velocity': ('Velocity colour map', 'display-velocity.md'),
    'heightfields': ('Heightfield display', 'display-heightfields.md'),
    'analysis_files': ('Files', 'analysis-files.md'),
    'analysis_coordinates': ('Coordinate configuration', 'analysis-coordinates.md'),
    'navigation': ('Navigation', 'analysis-navigation.md'),
    'regions': ('Region setup', 'analysis-regions.md'),
    'queries': ('Query external databases', 'analysis-queries.md'),
    'fits_operations': ('FITS operations', 'analysis-fits.md'),
    'spectra': ('Spectral analysis', 'analysis-spectra.md'),
    'mapping': ('Region mapping', 'analysis-mapping.md'),
    'figures_main': ('Main display options', 'figures-main.md'),
    'figures_annotations': ('Region annotations', 'figures-annotations.md'),
    'figures_regions': ('Region/figure management', 'figures-regions.md'),
    'figures_image': ('Figure setup', 'figures-image.md'),
    'figures_animation': ('Advanced camera/animation control', 'figures-animation.md'),
    'figures_display_animation': ('Animate ALL THE THINGS!', 'figures-display-animation.md'),
}
_panel_polls = []
_native_handles = {}
_keymaps = []


def button(layout, page):
    layout.operator('frelled.panel_help_open', text='', icon='QUESTION').page = page


def heading(layout, text, page):
    row = layout.row()
    row.label(text=text)
    button(row, page)


def draw_content(layout, context, blocks, page):
    """Keep main/group headings visible and collapse each fourth-level section."""
    body = layout
    main_heading = subheading = ''
    occurrences = {}
    for kind, text in blocks:
        if kind == 'heading':
            main_heading, subheading = text, ''
            body = layout
            layout.separator()
            wrapped_label(layout.box(), context, text)
        elif kind == 'subheading':
            subheading = text
            body = layout
            layout.separator()
            group = layout.column()
            group.scale_y = 1.1
            wrapped_label(group, context, text)
        elif kind == 'detail_heading':
            # Stable across paragraph edits, distinct for repeated titles/groups
            # and independent between help pages. Blender keeps state per area.
            identity = (main_heading, subheading, text)
            occurrence = occurrences.get(identity, 0)
            occurrences[identity] = occurrence + 1
            digest = hashlib.sha1('\0'.join(identity).encode('utf-8')).hexdigest()[:16]
            header, body = layout.panel(f'frelled_help_{page}_{digest}_{occurrence}', default_closed=True)
            wrapped_label(header, context, text)
        elif body is not None:
            wrapped_label(body, context, text)
            body.separator(factor=.5)


def is_help_area(context):
    return bool(context.window and context.window.screen.get('frelled_panel_help') and
                context.area and context.area.type == 'PROPERTIES')


def help_window(context, page):
    for window in context.window_manager.windows:
        if window.screen.get('frelled_panel_help') and window.screen.get('frelled_panel_help_page') == page:
            for area in window.screen.areas:
                if area.type == 'PROPERTIES': return window, area
    return None


def window_title(page):
    return 'FRELLED — '+PAGES[page][0]+' help'


def maintain_windows():
    valid = geometry.handles() if _native_handles else set()
    for window in bpy.context.window_manager.windows:
        if not window.screen.get('frelled_panel_help'): continue
        page = window.screen.get('frelled_panel_help_page')
        handle = _native_handles.get(window.as_pointer())
        if handle in valid and page in PAGES: geometry.set_title(handle, window_title(page))
        for area in window.screen.areas:
            if area.type != 'PROPERTIES': continue
            navigation = next((r for r in area.regions if r.type == 'NAVIGATION_BAR'), None)
            if navigation and navigation.width > 1:
                with bpy.context.temp_override(window=window, area=area,
                        region=next(r for r in area.regions if r.type == 'WINDOW')):
                    bpy.ops.screen.region_toggle(region_type='NAVIGATION_BAR')
    return .5


def open_help(context, page):
    if bpy.app.background: raise RuntimeError('Open help in an interactive Blender window.')
    if page not in PAGES: raise ValueError('Unknown help page: '+page)
    existing = help_window(context, page)
    if existing:
        window, area = existing
        handle = _native_handles.get(window.as_pointer())
        if handle in geometry.handles(): geometry.show(handle)
    else:
        source = context.area or max(context.window.screen.areas, key=lambda a:a.width*a.height)
        region = next(r for r in source.regions if r.type == 'WINDOW')
        before = {w.as_pointer() for w in context.window_manager.windows}
        native_before = geometry.handles()
        with bpy.context.temp_override(window=context.window, area=source, region=region):
            bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
        window = next(w for w in context.window_manager.windows if w.as_pointer() not in before)
        area = window.screen.areas[0]
        window.screen['frelled_panel_help'] = True
        window.screen['frelled_panel_help_page'] = page
        area.type = 'PROPERTIES'
        window.screen.name = window_title(page)
        with bpy.context.temp_override(window=window, area=area):
            area.spaces.active.context = 'SCENE'
            area.spaces.active.show_region_header = False
        new_handles = geometry.handles()-native_before
        if native_before or new_handles:
            if len(new_handles) != 1: raise RuntimeError('The new help window could not be uniquely identified.')
            handle = new_handles.pop()
            _native_handles[window.as_pointer()] = handle
            geometry.size_new(handle, window_title(page), max(320, context.window.width//3),
                              max(240, context.window.height//2))
    with bpy.context.temp_override(window=window, area=area,
            region=next(r for r in area.regions if r.type == 'WINDOW')):
        # The operator scrolls one increment regardless of a large deltay.
        # Use its public page-scroll mode until the View2D reaches its top.
        view = bpy.context.region.view2d
        previous = view.region_to_view(0, 0)[1]
        for _ in range(1000):
            bpy.ops.view2d.scroll_up(page=True)
            current = view.region_to_view(0, 0)[1]
            if abs(current-previous)<.01: break
            previous = current
    area.tag_redraw()
    # Installed startup can register the viewer before loading its template.
    # File loading removes nonpersistent timers, so restore this on demand.
    if not bpy.app.timers.is_registered(maintain_windows):
        bpy.app.timers.register(maintain_windows, first_interval=.05)
    return window, area


class FRELLED_OT_panel_help_open(bpy.types.Operator):
    bl_idname = 'frelled.panel_help_open'
    bl_label = 'Open help'
    page: EnumProperty(items=[(key,title,'Open '+title+' help') for key,(title,filename) in PAGES.items()])

    @classmethod
    def description(cls, context, properties):
        return 'Open '+PAGES[properties.page][0]+' help'

    def execute(self, context):
        try: open_help(context, self.page)
        except Exception as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_OT_panel_help_close(bpy.types.Operator):
    bl_idname = 'frelled.panel_help_close'
    bl_label = 'Close help'
    bl_description = 'Close this help window'

    @classmethod
    def poll(cls, context): return is_help_area(context)

    def execute(self, context):
        _native_handles.pop(context.window.as_pointer(), None)
        bpy.ops.wm.window_close()
        return {'FINISHED'}


class FRELLED_OT_panel_help_keep_page(bpy.types.Operator):
    bl_idname = 'frelled.panel_help_keep_page'
    bl_label = 'Keep help page'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context): return is_help_area(context)

    def execute(self, context): return {'FINISHED'}


class FRELLED_PT_panel_help(bpy.types.Panel):
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'scene'
    bl_label = ''

    @classmethod
    def poll(cls, context): return is_help_area(context)

    def draw_header(self, context):
        page = context.window.screen.get('frelled_panel_help_page', 'main')
        self.layout.label(text=PAGES[page][0]+' help')

    def draw(self, context):
        page = context.window.screen.get('frelled_panel_help_page', 'main')
        title, filename = PAGES.get(page, PAGES['main'])
        draw_content(self.layout, context, read_section(filename, detail_headings=True), page)
        self.layout.separator()
        self.layout.operator('frelled.panel_help_close')


CLASSES = (FRELLED_OT_panel_help_open, FRELLED_OT_panel_help_close,
           FRELLED_OT_panel_help_keep_page, FRELLED_PT_panel_help)


def register():
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        keymap = config.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        for event in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE'):
            item = keymap.keymap_items.new('frelled.panel_help_keep_page', event, 'PRESS', ctrl=True, head=True)
            _keymaps.append((keymap, item))
    bpy.app.timers.register(maintain_windows, first_interval=.5)
    # Apply after catalogue help's filter and restore before it, preserving its poll.
    from bl_ui import properties_scene
    panels = [cls for cls in properties_scene.classes if issubclass(cls,bpy.types.Panel) and cls.is_registered]
    for cls in reversed(panels): bpy.utils.unregister_class(cls)
    for cls in panels:
        original = cls.__dict__.get('poll')
        bound = getattr(cls, 'poll', None)
        def make_poll(previous):
            def scoped(klass, context):
                if is_help_area(context): return False
                from . import header_editor
                if header_editor.is_editor(context): return False
                return previous(context) if previous else True
            return scoped
        _panel_polls.append((cls, original))
        cls.poll = classmethod(make_poll(bound))
        bpy.utils.register_class(cls)


def unregister():
    if bpy.app.timers.is_registered(maintain_windows): bpy.app.timers.unregister(maintain_windows)
    for keymap, item in _keymaps: keymap.keymap_items.remove(item)
    _keymaps.clear()
    for cls, original in reversed(_panel_polls): bpy.utils.unregister_class(cls)
    for cls, original in _panel_polls:
        if original is None: del cls.poll
        else: cls.poll = original
        bpy.utils.register_class(cls)
    _panel_polls.clear()
    _native_handles.clear()


