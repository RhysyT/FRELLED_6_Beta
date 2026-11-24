"""Read-only catalogue help in a dedicated native Blender Properties window."""
from pathlib import Path

import blf
import bpy
from bpy.props import BoolProperty, PointerProperty
from . import help_window_geometry as geometry

from .runtime_locations import resource

HELP_ROOT = resource('docs', 'help')
PAGES = {
    'GLOBAL': ('Overview', 'advanced-query-getting-started.md'),
    'CATALOGUE': ('Catalogue', 'advanced-query-catalogue.md'),
    'CONDITIONS': ('Conditions', 'advanced-query-conditions.md'),
    'RESULTS': ('Results', 'advanced-query-results.md'),
}
OVERVIEW_SECTIONS = {'Catalogue': 'catalogue', 'Conditions': 'conditions', 'Results': 'results'}
_panel_polls = []
_native_handles = {}
_keymaps = []
WINDOW_TITLES = {'GLOBAL': 'Advanced query : overview',
                 'CATALOGUE': 'Advanced query : catalogue',
                 'CONDITIONS': 'Advanced query : conditions and filters'}


def window_title(page):
    return WINDOW_TITLES.get(page, 'FRELLED — ' + PAGES[page][0] + ' help')


def maintain_titles():
    # Blender can restore its own native titles following editor/window updates.
    valid = geometry.handles() if _native_handles else set()
    for window in bpy.context.window_manager.windows:
        handle = _native_handles.get(window.as_pointer())
        page = window.screen.get('frelled_help_page')
        if handle in valid and page in WINDOW_TITLES:
            geometry.set_title(handle, window_title(page))
        if not window.screen.get('frelled_catalogue_help'):
            continue
        for area in window.screen.areas:
            if area.type != 'PROPERTIES':
                continue
            navigation = next((r for r in area.regions if r.type == 'NAVIGATION_BAR'), None)
            # Inspect the laid-out region. Blind toggling could reveal a sidebar
            # already hidden by Blender when another help window was opened.
            if navigation and navigation.width > 1:
                with bpy.context.temp_override(window=window, area=area,
                        region=next(r for r in area.regions if r.type == 'WINDOW')):
                    bpy.ops.screen.region_toggle(region_type='NAVIGATION_BAR')
    return .5


def help_window(context, page=None):
    """Resolve the live area each time, including after the user closes it."""
    for window in context.window_manager.windows:
        for area in window.screen.areas:
            if (window.screen.get('frelled_catalogue_help') and area.type == 'PROPERTIES'
                    and (page is None or window.screen.get('frelled_help_page', 'GLOBAL') == page)):
                return window, area
    return None


def is_help_area(context):
    return bool(context.window and context.window.screen.get('frelled_catalogue_help') and context.area
                and context.area.type == 'PROPERTIES')


def native_handle(window):
    handle = _native_handles.get(window.as_pointer())
    return handle if handle in geometry.handles() else None


def read_section(filename, *, detail_headings=False):
    # These small files are read on redraw so documentation edits need no restart.
    try:
        text = (HELP_ROOT / filename).read_text(encoding='utf-8')
    except OSError:
        return [('paragraph', 'PLACEHOLDER: Help text is not available.')]
    blocks = []
    for paragraph in text.strip().split('\n\n'):
        paragraph = paragraph.strip()
        if not paragraph or paragraph.startswith('# '):
            continue  # The enclosing native panel supplies the section title.
        if detail_headings and paragraph.startswith('#### '):
            blocks.append(('detail_heading', paragraph[5:]))
        elif paragraph.startswith('### '):
            blocks.append(('subheading', paragraph[4:]))
        elif paragraph.startswith('## '):
            blocks.append(('heading', paragraph[3:]))
        else:
            blocks.append(('paragraph', ' '.join(paragraph.split())))
    return blocks


def wrapped_label(layout, context, text):
    scale = context.preferences.system.ui_scale
    blf.size(0, context.preferences.ui_styles[0].widget.points * scale)
    # Properties panels use a zoomable View2D. Measure in its layout coordinates.
    view = context.region.view2d
    left = view.region_to_view(0, 0)[0]
    right = view.region_to_view(context.region.width, 0)[0]
    width = max(80 * scale, abs(right - left) - 70 * scale)
    column = layout.column(align=True)
    line = ''
    for word in text.split():
        candidate = f'{line} {word}' if line else word
        if line and blf.dimensions(0, candidate)[0] > width:
            column.label(text=line)
            line = word
        else:
            line = candidate
    if line:
        column.label(text=line)


class FRELLED_CatalogueHelpSettings(bpy.types.PropertyGroup):
    catalogue: BoolProperty(default=False, options={'SKIP_SAVE'})
    conditions: BoolProperty(default=False, options={'SKIP_SAVE'})
    results: BoolProperty(default=False, options={'SKIP_SAVE'})


class FRELLED_OT_catalogue_help_close(bpy.types.Operator):
    bl_idname = 'frelled.catalogue_help_close'
    bl_label = 'Close help'
    bl_description = 'Close this help window'

    @classmethod
    def poll(cls, context):
        return is_help_area(context)

    def execute(self, context):
        _native_handles.pop(context.window.as_pointer(), None)
        bpy.ops.wm.window_close()
        return {'FINISHED'}


class FRELLED_PT_catalogue_help(bpy.types.Panel):
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = 'scene'
    bl_label = ''

    @classmethod
    def poll(cls, context):
        return is_help_area(context)

    def draw_header(self, context):
        page = context.window.screen.get('frelled_help_page', 'GLOBAL')
        self.layout.label(text={'GLOBAL': 'Overview', 'CATALOGUE': 'Using the "Catalogue" tab',
                                'CONDITIONS': 'Fantastic filters and how to apply them'}
                          .get(page, 'Advanced external query — Help'))

    def draw(self, context):
        layout = self.layout
        page = context.window.screen.get('frelled_help_page', 'GLOBAL')
        title, filename = PAGES.get(page, PAGES['GLOBAL'])
        if page not in ('GLOBAL', 'CATALOGUE', 'CONDITIONS'):
            wrapped_label(layout, context, title + ' help')
            layout.separator()
        settings = context.window_manager.frelled_catalogue_help
        body = layout
        for kind, text in read_section(filename):
            if kind == 'heading' and page == 'GLOBAL' and text in OVERVIEW_SECTIONS:
                layout.separator()
                header, body = layout.panel_prop(settings, OVERVIEW_SECTIONS[text])
                header.label(text=text)
            elif kind in ('heading', 'subheading'):
                if kind == 'heading':
                    body = layout
                if body is not None:
                    body.separator()
                    wrapped_label(body.box(), context, text)
            elif body is not None:
                wrapped_label(body, context, text)
                body.separator(factor=.5)
        layout.separator()
        layout.operator('frelled.catalogue_help_close')


def open_help(context, page='CATALOGUE'):
    if bpy.app.background:
        raise RuntimeError('Open catalogue help in an interactive Blender window.')
    if page not in PAGES:
        raise ValueError('Unknown query help page: ' + page)
    native_title = window_title(page)
    existing = help_window(context, page)
    if existing:
        window, area = existing
        handle = native_handle(window)
        if handle is not None:
            geometry.show(handle)
            geometry.set_title(handle, native_title)
    else:
        source = context.area or max(context.window.screen.areas, key=lambda a: a.width * a.height)
        region = next(r for r in source.regions if r.type == 'WINDOW')
        before = {w.as_pointer() for w in context.window_manager.windows}
        native_before = geometry.handles()
        with bpy.context.temp_override(window=context.window, area=source, region=region):
            bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
        window = next(w for w in context.window_manager.windows if w.as_pointer() not in before)
        area = window.screen.areas[0]
        # A screen tag also recognises this window if Blender saves/reopens its layout.
        window.screen['frelled_catalogue_help'] = True
        window.screen['frelled_help_page'] = page
        area.type = 'PROPERTIES'
        window.screen.name = native_title
        with bpy.context.temp_override(window=window, area=area):
            area.spaces.active.context = 'SCENE'
            area.spaces.active.show_region_header = False
        new_handles = geometry.handles() - native_before
        if native_before or new_handles:
            if len(new_handles) != 1:
                raise RuntimeError('The new Blender help window could not be uniquely identified.')
            handle = new_handles.pop()
            _native_handles[window.as_pointer()] = handle
            geometry.size_new(handle, native_title)
    # Reopening help brings the selected section back into view, including after scroll.
    with bpy.context.temp_override(window=window, area=area,
                                   region=next(r for r in area.regions if r.type == 'WINDOW')):
        bpy.ops.view2d.scroll_up(deltay=10000)
    area.tag_redraw()
    if not bpy.app.timers.is_registered(maintain_titles):
        bpy.app.timers.register(maintain_titles, first_interval=.05)
    return window, area


class FRELLED_OT_catalogue_help_keep_page(bpy.types.Operator):
    bl_idname = 'frelled.catalogue_help_keep_page'
    bl_label = 'Keep query help page'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return is_help_area(context)

    def execute(self, context):
        return {'FINISHED'}


def register():
    bpy.types.WindowManager.frelled_catalogue_help = PointerProperty(type=FRELLED_CatalogueHelpSettings,
                                                                   options={'SKIP_SAVE'})
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        keymap = config.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        for event in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE'):
            item = keymap.keymap_items.new('frelled.catalogue_help_keep_page', event,
                                          'PRESS', ctrl=True, head=True)
            _keymaps.append((keymap, item))
    bpy.app.timers.register(maintain_titles, first_interval=.5)
    # Use the built-in Scene panels' registration order (including their children).
    # Panels originally lacking a poll need re-registration to enable its RNA callback.
    from bl_ui import properties_scene
    panels = [cls for cls in properties_scene.classes
              if issubclass(cls, bpy.types.Panel) and cls.is_registered]
    for cls in reversed(panels):
        bpy.utils.unregister_class(cls)
    for cls in panels:
        original = cls.__dict__.get('poll')
        bound = getattr(cls, 'poll', None)

        def make_poll(previous):
            def scoped(klass, context):
                if is_help_area(context):
                    return False
                return previous(context) if previous else True
            return scoped

        _panel_polls.append((cls, original))
        cls.poll = classmethod(make_poll(bound))
        bpy.utils.register_class(cls)


def unregister():
    if bpy.app.timers.is_registered(maintain_titles):
        bpy.app.timers.unregister(maintain_titles)
    for keymap, item in _keymaps:
        keymap.keymap_items.remove(item)
    _keymaps.clear()
    for cls, _ in reversed(_panel_polls):
        bpy.utils.unregister_class(cls)
    for cls, original in _panel_polls:
        if original is None:
            del cls.poll
        else:
            cls.poll = original
        bpy.utils.register_class(cls)
    _panel_polls.clear()
    _native_handles.clear()
    del bpy.types.WindowManager.frelled_catalogue_help


CLASSES = (FRELLED_CatalogueHelpSettings, FRELLED_OT_catalogue_help_close,
           FRELLED_OT_catalogue_help_keep_page, FRELLED_PT_catalogue_help)
