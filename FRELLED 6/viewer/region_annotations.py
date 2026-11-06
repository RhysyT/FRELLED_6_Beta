"""Editable figure annotations associated with region objects, like maps."""
from . import component_visibility
import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, FloatVectorProperty, StringProperty
from . import regions

TYPES = (
    ('ARROW', 'Arrow', 'Add an arrow'),
    ('PLUS', 'Plus', 'Add a plus sign'),
    ('CROSS', 'Cross', 'Add a diagonal cross'),
    ('BOX', 'Box', 'Add an open square'),
    ('CIRCLE', 'Circle/torus', 'Add an open circle'),
    ('BEAM_LINE', 'Beam line', 'Add a line showing the beam major axis from the Analysis FITS header'),
    ('BEAM', 'Beam', 'Add an open ellipse showing the beam from the Analysis FITS header'),
    ('TEXT', 'Text', 'Add editable text'),
)


def objects(scene):
    return [ob for ob in scene.objects if ob.get('frelled_annotation')]


def owner(context):
    selected = regions.selected(context)
    if len(selected) != 1:
        raise ValueError('Select a single region first.')
    return selected[0]


def set_colour(ob, colour):
    if ob.data.users > 1:
        ob.data = ob.data.copy()
    mat = ob.active_material
    if mat is None or not mat.get('frelled_annotation_material'):
        mat = bpy.data.materials.new('FRELLED annotation colour')
        mat['frelled_annotation_material'] = True
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        emission = nodes.new('ShaderNodeEmission')
        output = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    elif mat.users > 1:
        mat = mat.copy()
        ob.data.materials[0] = mat
    rgba = (*colour, 1.)
    mat.diffuse_color = rgba
    next(n for n in mat.node_tree.nodes if n.type == 'EMISSION').inputs['Color'].default_value = rgba
    ob.color = rgba


def appearance(props, context, field):
    if context.scene != props.id_data:
        return
    selected = regions.selected(context)
    if len(selected) != 1:
        return
    for ob in objects(context.scene):
        if ob.get('frelled_annotation_region') == selected[0] and ob['frelled_annotation'] == props.kind:
            if field == 'colour':
                set_colour(ob, props.colour)
            else:
                ob.scale = (props.scale,) * 3


def colour_changed(props, context):
    appearance(props, context, 'colour')


def scale_changed(props, context):
    appearance(props, context, 'scale')


class FRELLED_AnnotationSettings(bpy.types.PropertyGroup):
    kind: EnumProperty(name='Annotation type', items=TYPES, default='TEXT',
        description='Choose the type of annotation to add or adjust')
    colour: FloatVectorProperty(name='Colour', subtype='COLOR', size=3, min=0, max=1,
        default=(0, 1, 0), update=colour_changed,
        description='Set the colour of new annotations and all annotations of this type belonging to the single selected region')
    scale: FloatProperty(name='Scale', default=1, min=.001, soft_max=100, update=scale_changed,
        description='Set the size multiplier for new annotations and all annotations of this type belonging to the single selected region. For beams, 1 uses the FITS header size')
    text: StringProperty(name='Text', default='Space Monkeys !',
        description='Text for new annotations. Edit existing text objects directly in Blender')
    hidden: BoolProperty(default=False, options={'HIDDEN'})


def beam_basis(scene):
    """Full-width vectors in spatial pixels, with PA measured north through east.

    Use the local sky Jacobian at the cursor, preserving unequal, reversed and
    rotated pixel axes. Beam sizes in FITS are degrees, independent of CUNIT.
    """
    from . import coordinates
    p = scene.frelled_analysis
    if not p.filepath.strip():
        raise ValueError('Choose an Analysis FITS file for beam annotations.')
    source = coordinates.Source(bpy.path.abspath(p.filepath), p.rest_frequency, 'DEFAULT', 'NATIVE')

    def positive(key):
        try:
            value = float(source.header.get(key, 0))
            return value if math.isfinite(value) and value > 0 else None
        except (TypeError, ValueError):
            return None

    major, minor = positive('BMAJ'), positive('BMIN')
    if major is None and minor is None:
        raise ValueError('Beam annotations need a positive "BMAJ" or "BMIN" in the Analysis FITS header.')
    major, minor = major or minor, minor or major
    try:
        pa = float(source.header.get('BPA', 0))
    except (TypeError, ValueError):
        pa = 0
    if not math.isfinite(pa):
        pa = 0
    if source.celestial is None:
        raise ValueError('Beam annotations need usable celestial WCS to convert degrees to pixels.')
    stretch = regions.positive_stretch(scene)
    pixel = np.array(scene.cursor.location)[[0, 2, 1]]
    pixel[2] /= stretch
    pixel -= coordinates.OFFSETS['XY']
    delta = np.eye(3)[:2] * .01
    centre = source.evaluate([pixel])[0]
    diff = source.evaluate(pixel + delta)[:, :2] - source.evaluate(pixel - delta)[:, :2]
    diff[:, 0] = (diff[:, 0] + 180) % 360 - 180
    diff[:, 0] *= np.cos(np.deg2rad(centre[1]))
    jacobian = diff.T / .02
    angle = math.radians(pa)
    sky = np.array([[math.sin(angle), math.cos(angle)],
                    [math.cos(angle), -math.sin(angle)]]) @ np.diag([major, minor])
    try:
        basis = np.linalg.solve(jacobian, sky)
    except np.linalg.LinAlgError as exc:
        raise ValueError('Beam annotations need a nonzero spatial pixel scale.') from exc
    if not np.isfinite(basis).all():
        raise ValueError('Sky coordinates are undefined at the 3D cursor.')
    return basis


def tube(points, radius, closed=True):
    """A capped or closed tube mesh, with thickness visible from all directions."""
    points = np.asarray(points, dtype=float)
    vertices, faces = [], []
    for i, point in enumerate(points):
        before = points[(i-1) % len(points)] if closed or i else point
        after = points[(i+1) % len(points)] if closed or i < len(points)-1 else point
        tangent = after-before
        normal = np.array([-tangent[1], tangent[0], 0.])
        normal /= np.linalg.norm(normal)
        for j in range(8):
            angle = j*math.tau/8
            vertices.append(point + radius*(math.cos(angle)*normal + np.array([0, 0, math.sin(angle)])))
    for i in range(len(points) if closed else len(points)-1):
        a, b = i*8, ((i+1) % len(points))*8
        for j in range(8):
            k = (j+1) % 8
            faces.append((a+j, a+k, b+k, b+j))
    if not closed:
        faces.extend([tuple(reversed(range(8))), tuple(range(len(vertices)-8, len(vertices)))])
    return vertices, faces


def polygon(points, thickness=.02):
    n = len(points)
    vertices = [(x, y, z) for z in (-thickness/2, thickness/2) for x, y in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
    faces.extend((i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n))
    return vertices, faces


def geometry(scene, kind):
    if kind in {'BEAM', 'BEAM_LINE', 'CIRCLE', 'BOX'}:
        basis = beam_basis(scene) if kind.startswith('BEAM') else np.eye(2)
        width = np.linalg.svd(basis, compute_uv=False).min() * (.02 if kind == 'BOX' else .01)
        if kind == 'BEAM_LINE':
            # Only the major vector sets the line's length and thickness.
            end = np.array([*basis[:, 0]/2, 0.])
            return tube([-end, end], np.linalg.norm(end)*.01, closed=False)
        if kind == 'BOX':
            points = np.array([[-.5, -.5, 0], [.5, -.5, 0], [.5, .5, 0], [-.5, .5, 0]])
        else:
            angles = np.arange(128)*math.tau/128
            xy = np.column_stack((np.cos(angles), np.sin(angles))) @ basis.T / 2
            points = np.column_stack((xy, np.zeros(len(xy))))
        return tube(points, width)
    if kind == 'ARROW':
        return polygon([(-.05, -.5), (.05, -.5), (.05, .2), (.22, .2), (0, .5), (-.22, .2), (-.05, .2)])
    points = np.array([[-.05,-.5], [.05,-.5], [.05,-.05], [.5,-.05], [.5,.05], [.05,.05],
                       [.05,.5], [-.05,.5], [-.05,.05], [-.5,.05], [-.5,-.05], [-.05,-.05]])
    if kind == 'CROSS':
        angle = math.pi/4
        points = points @ np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]])
    return polygon(points)


def add(context):
    scene = context.scene
    parent = owner(context)
    p = scene.frelled_annotations
    # Validate scientific metadata before creating any Blender resources.
    mesh = geometry(scene, p.kind) if p.kind != 'TEXT' else None
    label = dict((key, name) for key, name, _ in TYPES)[p.kind]
    data = (bpy.data.meshes.new('FRELLED '+label) if mesh else
            bpy.data.curves.new('FRELLED text', 'FONT'))
    if mesh:
        data.from_pydata(mesh[0], [], mesh[1])
        data.update()
    else:
        data.body = p.text
    ob = bpy.data.objects.new(parent.name+' '+label, data)
    scene.collection.objects.link(ob)
    ob['frelled_annotation'] = p.kind
    ob['frelled_annotation_region'] = parent
    ob['frelled_annotation_hidden'] = False
    ob.location = scene.cursor.location
    ob.rotation_euler = (math.pi/2, 0, 0)
    ob.scale = (p.scale,) * 3
    ob.hide_select = False
    set_colour(ob, p.colour)
    from . import figures
    figures.text_font(scene, [ob])
    visible(scene, ob)
    return ob


def remove(ob):
    data = ob.data
    materials = list(data.materials)
    bpy.data.objects.remove(ob, do_unlink=True)
    if data.users == 0:
        (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.curves).remove(data)
    for mat in materials:
        if mat and mat.users == 0 and mat.get('frelled_annotation_material'):
            bpy.data.materials.remove(mat)


def remove_owner(parent):
    for ob in list(bpy.data.objects):
        if ob.get('frelled_annotation') and ob.get('frelled_annotation_region') == parent:
            remove(ob)


def visible(scene, ob):
    if 'frelled_annotation_hidden' not in ob:
        ob['frelled_annotation_hidden'] = bool(ob.get(component_visibility.PREFIX + 'render_base', ob.hide_render) or any(
            ob.hide_get(view_layer=layer) for layer in scene.view_layers if ob.name in layer.objects))
    parent_hidden = regions.figure_hidden(ob.get('frelled_annotation_region'))
    hide = parent_hidden or bool(ob['frelled_annotation_hidden'])
    for layer in scene.view_layers:
        if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
            ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
    component_visibility.render_visibility(scene, ob, hide)
    if ob.get('frelled_annotation_figure_hidden') != parent_hidden:
        ob['frelled_annotation_figure_hidden'] = parent_hidden


def sync_orphans(scene):
    # Native object deletion bypasses Region setup. Run on the main timer, away
    # from depsgraph evaluation. Blender's scene undo restores both objects.
    for ob in objects(scene):
        parent = ob.get('frelled_annotation_region')
        if parent is None or parent.name not in scene.objects:
            remove(ob)
        else:
            parent_hidden = regions.figure_hidden(parent)
            if (parent_hidden or 'frelled_annotation_hidden' not in ob or
                    bool(ob.get('frelled_annotation_figure_hidden')) != parent_hidden):
                visible(scene, ob)
            locked = component_visibility.selection_lock(scene, ob, False)
            if ob.hide_select != locked:
                ob.hide_select = locked


def hidden(context):
    selected = regions.selected(context)
    if len(selected) == 1:
        return any((ob.hide_render or ob.hide_get()) for ob in objects(context.scene)
                   if ob.get('frelled_annotation_region') == selected[0])
    return context.scene.frelled_annotations.hidden


class FRELLED_OT_annotation(regions.RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.annotation'
    bl_label = 'Region annotation'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(key, key, '') for key in ('ADD', 'HIDE', 'DELETE')])

    @classmethod
    def description(cls, context, properties):
        return {'ADD': 'Add an annotation at the 3D cursor, associated with the single selected region',
                'HIDE': 'Hide selected annotations. Deactivate with a single region selected to reveal all its annotations',
                'DELETE': 'Delete selected annotations'}[properties.action]

    def execute(self, context):
        try:
            p = context.scene.frelled_annotations
            if self.action == 'ADD':
                add(context)
            elif self.action == 'HIDE' and hidden(context):
                parent = owner(context)
                for ob in objects(context.scene):
                    if ob.get('frelled_annotation_region') == parent:
                        ob['frelled_annotation_hidden'] = False
                        visible(context.scene, ob)
                p.hidden = False
            else:
                targets = [ob for ob in context.selected_objects if ob.get('frelled_annotation')]
                if not targets:
                    raise ValueError('Select one or more annotations first.')
                for ob in targets:
                    if self.action == 'DELETE':
                        remove(ob)
                    else:
                        ob['frelled_annotation_hidden'] = True
                        visible(context.scene, ob)
                if self.action == 'HIDE':
                    p.hidden = True
        except (ValueError, OSError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_PT_annotations(bpy.types.Panel):
    bl_label = 'Region annotations'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 1

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from . import panel_help
        from .mapping import fixed_cells
        layout = self.layout
        p = context.scene.frelled_annotations
        panel_help.heading(layout, 'Add labelling features for making shiny figures', 'figures_annotations')
        kind, colour, scale = fixed_cells(layout, 3)
        kind.prop(p, 'kind', text='')
        colour.prop(p, 'colour', text='')
        scale.prop(p, 'scale')
        if p.kind == 'TEXT':
            layout.prop(p, 'text', text='')
        label, hide, delete, add_button = fixed_cells(layout, 4)
        label.label(text='Operations:')
        hide.operator('frelled.annotation', text='Hide', depress=hidden(context)).action = 'HIDE'
        delete.operator('frelled.annotation', text='Delete').action = 'DELETE'
        add_button.operator('frelled.annotation', text='Add').action = 'ADD'


CLASSES = (FRELLED_AnnotationSettings, FRELLED_OT_annotation, FRELLED_PT_annotations)
