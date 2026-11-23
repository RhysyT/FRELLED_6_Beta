"""Scene-owned figure display colours, region selection and packed text fonts."""
import math
from pathlib import Path

from . import component_visibility
import bpy
from mathutils import Color
from bpy.props import BoolProperty, EnumProperty, FloatVectorProperty, PointerProperty, StringProperty
from bpy_extras.io_utils import ExportHelper, ImportHelper

_updating = False
_grid_original = None
COLOURS = ('background', 'grid_colour', 'axes_colour')
FIELDS = {'Background colour': 'background', 'Show grid': 'show_grid',
          'Grid colour': 'grid_colour', 'Axes selectable': 'selectable', 'Axes colour': 'axes_colour'}


def colour_changed(self, context):
    global _updating
    if _updating:
        return
    _updating = True
    try:
        for key in COLOURS:
            setattr(self, 'custom_' + key, getattr(self, key))
        self.preset = 'CUSTOM'
    finally:
        _updating = False
    apply(self.id_data)


def preset_changed(self, context):
    global _updating
    if _updating:
        return
    _updating = True
    try:
        if self.preset == 'CUSTOM':
            for key in COLOURS:
                setattr(self, key, getattr(self, 'custom_' + key))
        else:
            self.background = (0, 0, 0) if self.preset == 'SCREEN' else (1, 1, 1)
            self.axes_colour = (1, 1, 1) if self.preset == 'SCREEN' else (0, 0, 0)
            from . import region_axes
            scene = self.id_data
            # Change only colour, retaining each snapshot's size and line width.
            scene.frelled_mapping.axes['colour'] = self.axes_colour
            for coll in region_axes.collections(scene):
                appearance = list(coll.get('frelled_axes_appearance',
                    [scene.frelled_mapping.axes.label_size, scene.frelled_mapping.axes.line_width, *self.axes_colour]))
                coll['frelled_axes_appearance'] = [*appearance[:2], *self.axes_colour]
                region_axes.draw(scene, coll)
    finally:
        _updating = False
    apply(self.id_data)
    from . import figure_blackground
    figure_blackground.sync(self.id_data)


def display_changed(self, context):
    if not _updating:
        apply(self.id_data)


def font_path_changed(self, context):
    value = self.font_path.strip()
    if not value:
        return
    source = self.font_source or (self.font.filepath if self.font else '')
    if self.font and bpy.path.abspath(value) == bpy.path.abspath(source):
        self.font_error = ''
        return
    try:
        load_font(self.id_data, value)
    except (OSError, RuntimeError) as exc:
        self.font_error = 'Could not load font: ' + str(exc)


class FRELLED_FigureSettings(bpy.types.PropertyGroup):
    preset: EnumProperty(name='Preset', default='SCREEN', update=preset_changed,
        description='Select preset display options for axes and background colours', items=(
        ('SCREEN', 'Screen', 'Use a black background and white main and region axes and labels'),
        ('PRINT', 'Print', 'Use a white background and black main and region axes and labels'),
        ('CUSTOM', 'Custom', 'Restore the last colours chosen with the colour pickers or loaded from a display settings file')))
    background: FloatVectorProperty(name='Background', subtype='COLOR', size=3, min=0, max=1,
        default=(0, 0, 0), update=colour_changed, description='Choose the background colour of the 3D view and rendered figures')
    grid_colour: FloatVectorProperty(name='Grid colour', subtype='COLOR', size=3, min=0, max=1,
        default=(0, 0, 0), update=colour_changed, description='Choose the colour of the viewport grid lines. Enable "Grid" to show them')
    axes_colour: FloatVectorProperty(name='Main axes', subtype='COLOR', size=3, min=0, max=1,
        default=(1, 1, 1), update=colour_changed, description='Choose the colour of the main cube axes and their labels. Region axes use the colour in "Region mapping"')
    custom_background: FloatVectorProperty(size=3, default=(0, 0, 0), options={'HIDDEN'})
    custom_grid_colour: FloatVectorProperty(size=3, default=(0, 0, 0), options={'HIDDEN'})
    custom_axes_colour: FloatVectorProperty(size=3, default=(1, 1, 1), options={'HIDDEN'})
    show_grid: BoolProperty(name='Grid', default=False, update=display_changed,
        description='Show the viewport grid, including in orthographic views')
    selectable: BoolProperty(name='Selectable', default=False, update=display_changed,
        description='Allow region axes to be manually selectable with the mouse as well as with the buttons below.')
    settings_path: StringProperty(name='Display settings file', default='FiguresDefaultFile.txt',
        description='File for custom settings.')
    font: PointerProperty(type=bpy.types.VectorFont)
    # Keep the applied source before the editable path so project path remapping
    # can recognise the already packed font without reopening its source file.
    font_source: StringProperty(options={'HIDDEN'})
    font_path: StringProperty(name='Font file', update=font_path_changed,
        description='Font file for all text objects. Enter a path or choose a file with the adjacent browser')
    font_error: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})


def world_background(scene):
    """Change camera background without adding illumination to scientific maps."""
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new('FRELLED figure background')
        scene.world = world
    elif any(other != scene and other.world == world for other in bpy.data.scenes):
        world = world.copy()
        scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    background = nodes.get('FRELLED figure background')
    if background is None:
        output = next((n for n in nodes if n.type == 'OUTPUT_WORLD' and n.is_active_output), None)
        if output is None:
            output = nodes.new('ShaderNodeOutputWorld')
        previous = output.inputs['Surface'].links[0].from_socket if output.inputs['Surface'].is_linked else None
        background = nodes.new('ShaderNodeBackground')
        background.name = 'FRELLED figure background'
        background.inputs['Strength'].default_value = 1
        rays = nodes.new('ShaderNodeLightPath')
        mix = nodes.new('ShaderNodeMixShader')
        links.new(rays.outputs['Is Camera Ray'], mix.inputs[0])
        if previous is not None:
            links.new(previous, mix.inputs[1])
        links.new(background.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs['Surface'])
    rgba = (*scene.frelled_figures.background, 1)
    if tuple(background.inputs['Color'].default_value) != rgba:
        background.inputs['Color'].default_value = rgba
    if tuple(world.color) != rgba[:3]:
        world.color = rgba[:3]


def configure_view(scene, space):
    p = scene.frelled_figures
    if space.shading.background_type != 'VIEWPORT':
        space.shading.background_type = 'VIEWPORT'
    if tuple(space.shading.background_color) != tuple(p.background):
        space.shading.background_color = p.background
    overlay = space.overlay
    for key in ('show_floor', 'show_ortho_grid'):
        if getattr(overlay, key) != p.show_grid:
            setattr(overlay, key, p.show_grid)
    for key in ('show_axis_x', 'show_axis_y', 'show_axis_z'):
        if getattr(overlay, key):
            setattr(overlay, key, False)


def grid_theme(scene):
    global _grid_original
    theme = bpy.context.preferences.themes[0].view_3d
    if _grid_original is None:
        _grid_original = tuple(theme.grid)
    rgba = (*Color(scene.frelled_figures.grid_colour).from_scene_linear_to_srgb(), 1)
    # Theme colours are stored as bytes, unlike the scene colour properties.
    if any(abs(a-b) > 1/255 for a, b in zip(theme.grid, rgba)):
        theme.grid = rgba


def main_axes(scene, coll=None):
    from . import axes
    coll = coll or axes.collection(scene)
    if coll is None:
        return
    rgba = (*scene.frelled_figures.axes_colour, 1)
    for mat in {mat for ob in coll.objects for mat in ob.data.materials if mat}:
        if tuple(mat.diffuse_color) != rgba:
            mat.diffuse_color = rgba
        for node in mat.node_tree.nodes:
            if node.type == 'EMISSION' and tuple(node.inputs['Color'].default_value) != rgba:
                node.inputs['Color'].default_value = rgba


def region_selection(scene, coll=None):
    from . import region_axes
    for collection in [coll] if coll else region_axes.collections(scene):
        for ob in collection.objects:
            override = ob.get('frelled_mapping_selected', False)
            selected = override and any(ob.select_get(view_layer=layer) for layer in scene.view_layers if ob.name in layer.objects)
            if override and (not selected or scene.frelled_figures.selectable):
                del ob['frelled_mapping_selected']
            locked = component_visibility.selection_lock(scene, ob, not (scene.frelled_figures.selectable or selected))
            if ob.hide_select != locked:
                ob.hide_select = locked


def text_font(scene, objects=None):
    font = scene.frelled_figures.font
    if font is None:
        return
    for ob in scene.objects if objects is None else objects:
        if ob.type == 'FONT':
            for key in ('font', 'font_bold', 'font_italic', 'font_bold_italic'):
                if getattr(ob.data, key) != font:
                    setattr(ob.data, key, font)


def apply(scene):
    if not scene.get('frelled_viewer'):
        return
    p = scene.frelled_figures
    if p.font and not p.font_path:
        p.font_source = p.font.filepath
        p.font_path = p.font.filepath
    world_background(scene)
    main_axes(scene)
    region_selection(scene)
    text_font(scene)
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    configure_view(scene, area.spaces.active)
                    area.tag_redraw()
    if bpy.context.scene == scene:
        grid_theme(scene)


def sync(scene, areas):
    # New/split viewports inherit the saved colours and grid settings too.
    for area in areas:
        configure_view(scene, area.spaces.active)
    if bpy.context.scene == scene:
        grid_theme(scene)
    region_selection(scene)


@bpy.app.handlers.persistent
def new_text(scene, depsgraph):
    scene = scene.original
    if scene.get('frelled_viewer') and scene.frelled_figures.font:
        objects = [u.id.original for u in depsgraph.updates if isinstance(u.id, bpy.types.Object) and u.id.type == 'FONT']
        text_font(scene, objects)


def path(scene):
    value = scene.frelled_figures.settings_path.strip()
    if not value:
        raise ValueError('Choose a display settings file first.')
    if value.startswith('//'):
        if not bpy.data.filepath:
            raise ValueError('Choose a full file path or save the project first.')
        return Path(bpy.path.abspath(value))
    result = Path(value).expanduser()
    if not result.is_absolute():
        from . import project_folder
        if not scene.frelled_project.directory:
            raise ValueError('Choose a full file path or a project folder first.')
        result = project_folder.directory(scene) / result
    return result.resolve()


def read_settings(filepath):
    """Validate everything before changing the scene. Legacy annotation rows are ignored."""
    values = {}
    for line in Path(filepath).read_text(encoding='utf-8-sig').splitlines():
        key, separator, raw = line.partition(' = ')
        if not separator or key not in FIELDS:
            continue
        field = FIELDS[key]
        if field in values:
            raise ValueError('Duplicate display setting: ' + key)
        if field in COLOURS:
            colour = tuple(float(c.strip()) for c in raw.split(','))
            if len(colour) != 3 or any(not math.isfinite(c) or not 0 <= c <= 1 for c in colour):
                raise ValueError('Invalid colour for ' + key)
            values[field] = colour
        else:
            if raw not in {'True', 'False'}:
                raise ValueError('Invalid toggle for ' + key)
            values[field] = raw == 'True'
    if set(values) != set(FIELDS.values()):
        raise ValueError('The file does not contain all five display settings.')
    return values


def load_settings(scene, filepath):
    global _updating
    values = read_settings(filepath)
    p = scene.frelled_figures
    _updating = True
    try:
        for key, value in values.items():
            setattr(p, key, value)
        for key in COLOURS:
            setattr(p, 'custom_' + key, getattr(p, key))
        p.preset = 'CUSTOM'
    finally:
        _updating = False
    apply(scene)


def save_settings(scene, filepath):
    p = scene.frelled_figures
    rows = []
    for label, key in FIELDS.items():
        value = getattr(p, key)
        rows.append(label + ' = ' + (','.join(str(c) for c in value) if key in COLOURS else str(value)))
    Path(filepath).write_text('\n'.join(rows) + '\n', encoding='utf-8')


class FRELLED_OT_figure_file(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.figure_file'
    bl_label = 'Choose display settings file'
    bl_description = 'Choose a text file for "Save" and "Load"'
    filename_ext = '.txt'
    filter_glob: StringProperty(default='*.txt', options={'HIDDEN'})
    check_existing: BoolProperty(default=False, options={'HIDDEN'})

    def execute(self, context):
        context.scene.frelled_figures.settings_path = self.filepath
        return {'FINISHED'}


class FRELLED_OT_figure_save(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.figure_save'
    bl_label = 'Save display settings'
    bl_description = 'Save the settings to a text file.'
    filename_ext = '.txt'
    filter_glob: StringProperty(default='*.txt', options={'HIDDEN'})

    def invoke(self, context, event):
        try:
            self.filepath = str(path(context.scene))
        except ValueError:
            self.filepath = 'FiguresDefaultFile.txt'
            return ExportHelper.invoke(self, context, event)
        if Path(self.filepath).exists():
            return context.window_manager.invoke_confirm(self, event, message='Replace the display settings in this file?')
        return self.execute(context)

    def execute(self, context):
        try:
            target = Path(self.filepath) if self.filepath else path(context.scene)
            save_settings(context.scene, target)
            context.scene.frelled_figures.settings_path = str(target)
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Display settings saved')
        return {'FINISHED'}


class FRELLED_OT_figure_load(bpy.types.Operator):
    bl_idname = 'frelled.figure_load'
    bl_label = 'Load display settings'
    bl_description = 'Load the settings from a text file.'
    bl_options = {'UNDO'}

    def execute(self, context):
        try:
            load_settings(context.scene, path(context.scene))
        except (OSError, ValueError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Display settings loaded')
        return {'FINISHED'}


def load_font(scene, filepath):
    source = bpy.path.abspath(filepath)
    if not Path(source).is_file():
        raise OSError('Font file not found: ' + source)
    font = bpy.data.fonts.load(source, check_existing=True)
    if not font.packed_file:
        font.pack()
    p = scene.frelled_figures
    p.font = font
    p.font_source = filepath
    p.font_path = filepath
    p.font_error = ''
    refresh_font(scene)


def refresh_font(scene):
    text_font(scene)
    # Font bounds affect the spacing of coordinate labels.
    from . import axes, region_axes
    axes.update(scene, force=True)
    region_axes.update(scene)
    from . import legend_typography
    legend_typography.update(scene)


class FRELLED_OT_figure_font_reset(bpy.types.Operator):
    bl_idname = 'frelled.figure_font_reset'
    bl_label = 'Restore Blender internal font'
    bl_description = 'Use the Blender internal font for all text objects, including main and region axes labels'
    bl_options = {'UNDO'}

    def execute(self, context):
        # A fresh text curve supplies Blender's own font even if its datablock
        # has been renamed or removed from the current project.
        curve = bpy.data.curves.new('Internal font reference', 'FONT')
        try:
            p = context.scene.frelled_figures
            p.font = curve.font
            p.font_source = ''
            p.font_path = ''
            p.font_error = ''
            refresh_font(context.scene)
            p.font = None
        finally:
            bpy.data.curves.remove(curve)
        if context.space_data and context.space_data.type == 'FILE_BROWSER' and bpy.ops.file.cancel.poll():
            bpy.ops.file.cancel()
        return {'FINISHED'}


class FRELLED_OT_figure_font(bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.figure_font'
    bl_label = 'Choose text font'
    bl_description = 'Choose a font for all text objects, including main and region axes labels. The font is stored in the saved project and also applies to new text'
    filter_glob: StringProperty(default='*.ttf;*.otf;*.ttc', options={'HIDDEN'})
    bl_options = {'UNDO'}

    def draw(self, context):
        self.layout.operator('frelled.figure_font_reset', icon='LOOP_BACK')

    def execute(self, context):
        try:
            load_font(context.scene, self.filepath)
        except (OSError, RuntimeError) as exc:
            self.report({'ERROR'}, 'Could not load font: ' + str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_PT_figures(bpy.types.Panel):
    bl_label = 'Main display options'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 0

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        p = context.scene.frelled_figures
        layout = self.layout
        from . import panel_help
        panel_help.heading(layout, 'Set global display options', 'figures_main')
        row = layout.split(factor=.48)
        row.label(text='Choose preset options:')
        row.prop(p, 'preset', text='')
        from .mapping import fixed_cells
        save, load, field = fixed_cells(layout, 3)
        save.operator('frelled.figure_save', text='Save')
        load.operator('frelled.figure_load', text='Load')
        row = field.row(align=True)
        row.prop(p, 'settings_path', text='')
        op = row.operator('frelled.figure_file', text='', icon='FILE_FOLDER')
        try:
            op.filepath = str(path(context.scene))
        except ValueError:
            op.filepath = p.settings_path
        split = layout.row(align=True).split(factor=.5, align=True)
        split.column(align=True).row(align=True).prop(p, 'background')
        row = split.column(align=True).row(align=True)
        row.prop(p, 'show_grid', toggle=True)
        row.prop(p, 'grid_colour', text='')
        # Native folder buttons draw inset from their allocated right edge.
        # Compensate in UI-scaled pixels to align the visible button with the swatch.
        font_share = .5 + 6 * context.preferences.system.ui_scale / max(context.region.width, 1)
        split = layout.row(align=True).split(factor=min(font_share, .9), align=True)
        field = split.column(align=True).row(align=True)
        field.prop(p, 'font_path', text='')
        field.operator('frelled.figure_font', text='', icon='FILE_FOLDER').filepath = p.font_path
        label = split.column(align=True).row(align=True)
        label.separator(factor=.3)
        label.label(text='Font: ' + (p.font.name if p.font else 'Blender internal font'))
        label.operator('frelled.figure_font_reset', text='', icon='LOOP_BACK')
        if p.font_error:
            from .ui import wrapped_label
            row = layout.column(); row.alert = True
            wrapped_label(row, context, p.font_error)


def clear():
    global _grid_original
    if _grid_original is not None:
        bpy.context.preferences.themes[0].view_3d.grid = _grid_original
        _grid_original = None


CLASSES = (FRELLED_FigureSettings, FRELLED_OT_figure_file, FRELLED_OT_figure_save,
           FRELLED_OT_figure_load, FRELLED_OT_figure_font_reset, FRELLED_OT_figure_font, FRELLED_PT_figures)

from .region_figures import CLASSES as _region_figure_classes
CLASSES += _region_figure_classes
