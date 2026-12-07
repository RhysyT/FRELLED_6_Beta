"""Single-mesh analysis regions, saved settings and mask file operators."""
from . import component_visibility
from pathlib import Path
import json
import re
import hashlib

import bpy
import numpy as np
from mathutils import Matrix
from bpy.props import (StringProperty, IntProperty, EnumProperty, FloatVectorProperty,
                       CollectionProperty)
from bpy_extras.io_utils import ImportHelper
from . import region_masks as masks, operations, project_folder
from .analysis import AnalysisPanel

ROOT = Path(__file__).resolve().parents[1]
SHAPES = [(v, label, {'MONKEY': 'Oook oook oook',
                     'WHOLE_CUBE': 'Create a region of the same dimensions and central position as the Analysis cube'}.get(v, '')) for v, label in zip(masks.SHAPES,
          ('Cuboid', 'Sphere', 'Cone', 'Cylinder', 'Monkey', 'Whole Cube'))]


def regions(scene):
    return [ob for ob in scene.objects if ob.type == 'MESH' and ob.get('frelled_region')]


def selected(context):
    return sorted((ob for ob in context.selected_objects if ob.type == 'MESH' and ob.get('frelled_region')),
                  key=lambda ob: ob.name)


def figure_hidden(owner):
    return bool(owner is not None and owner.get('frelled_figure_hidden', False))


def positive_stretch(scene):
    value = scene.frelled.spectral_stretch
    if value <= 0: raise ValueError('Set spectral stretch above zero to add, import or export regions.')
    return value


def collection(scene):
    coll = next((c for c in scene.collection.children if c.get('frelled_regions')), None)
    if coll is None:
        coll = bpy.data.collections.new('FRELLED regions')
        coll['frelled_regions'] = True
        scene.collection.children.link(coll)
    return coll


def set_colour(ob, colour):
    if ob.data.users > 1: ob.data = ob.data.copy()
    mat = ob.active_material
    if mat is None or not mat.get('frelled_region_material'):
        mat = bpy.data.materials.new('FRELLED region colour')
        mat['frelled_region_material'] = True
        mat.use_nodes = True
        nodes = mat.node_tree.nodes; nodes.clear()
        emission = nodes.new('ShaderNodeEmission')
        output = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
        ob.data.materials.clear(); ob.data.materials.append(mat)
    elif mat.users > 1:
        mat = mat.copy(); ob.data.materials[0] = mat
    rgba = (*colour, 1.)
    mat.diffuse_color = rgba
    mat.node_tree.nodes.get('Emission').inputs['Color'].default_value = rgba
    viewport_colour(ob)


def viewport_colour(ob):
    """Keep wire outlines legible on the viewer's black background."""
    mat = ob.active_material
    rgb = tuple(mat.diffuse_color[:3]) if mat else tuple(ob.color[:3])
    if ob.display_type == 'WIRE':
        brightest = max(rgb)
        rgb = ((1., 1., 1.) if brightest < 1e-6 else
               tuple(min(1., channel * max(1., .85 / brightest)) for channel in rgb))
    ob.color = (*rgb, 1.)


def refresh_wire_colours(scene):
    """Upgrade saved wire regions without changing their chosen material colours."""
    for ob in regions(scene):
        if ob.display_type == 'WIRE': viewport_colour(ob)


def colour_changed(props, context):
    if context.scene == props.id_data:
        for ob in selected(context): set_colour(ob, props.colour)


def shape_changed(props, context):
    if props.shape == 'WHOLE_CUBE': props.prefix = 'WholeCube'
    elif props.prefix == 'WholeCube': props.prefix = 'Name'


class FRELLED_RegionSettings(bpy.types.PropertyGroup):
    prefix: StringProperty(name='', default='Name', description='Region name prefix')
    count: IntProperty(name='', default=1, min=0,
        description='Numerical counter for the named regions. Regions always start from 1. Use "0" for the selection tool to (un)select all regions with the given prefix')
    shape: EnumProperty(name='', items=SHAPES, default='CUBOID', update=shape_changed,
        description='Shape of new regions')
    colour: FloatVectorProperty(name='', subtype='COLOR', size=3, default=(0,0,0), min=0, max=1,
        update=colour_changed, description='Colour of new regions and all currently selected regions')
    display: EnumProperty(items=[('SOLID','Solid',''), ('WIRE','Wire','')], default='SOLID')
    directory: StringProperty(subtype='DIR_PATH', options={'HIDDEN'})
    status: StringProperty(default='')
    conflict_index: IntProperty(options={'HIDDEN'})


def display(ob, value):
    ob.display_type = 'WIRE' if value == 'WIRE' else 'SOLID'
    ob.show_in_front = value == 'WIRE'
    ob['frelled_region_display'] = value
    viewport_colour(ob)


def vertices(mesh):
    values = np.empty(len(mesh.vertices)*3)
    mesh.vertices.foreach_get('co', values)
    return values.reshape(-1,3)


_visibility_updating = False


def update_visibility(scene):
    """Show regions crossing the current original-index slice plane, in world space."""
    global _visibility_updating
    if _visibility_updating or not hasattr(scene, 'frelled_regions'): return
    from . import modes, spectral
    _visibility_updating = True
    try:
        slice_changed = False
        objects = regions(scene)
        if not objects: return
        projection = scene.get('frelled_projection', 'XY')
        axis = spectral.AXES[projection]
        token = scene.get('frelled_dataset')
        plane = None
        if modes.current(scene) == '2D' and scene.frelled.show_fits and not scene.get('frelled_slice_error'):
            coll = next((c for c in scene.collection.children if token and c.get('frelled_owner') == token
                         and c.get('frelled_mode') == '2D' and c.get('projection') == projection
                         and not c.hide_render), None)
            if coll and coll.objects: plane = coll.objects[0]
        for ob in objects:
            hidden = False
            if plane is not None:
                # Actual primitive vertices, not a transformed local bounding box.
                values = vertices(ob.data)
                matrix = np.asarray(ob.matrix_world)
                positions = values @ matrix[axis,:3] + matrix[axis,3]
                depth = float(plane.location[axis])
                tolerance = 1e-5*max(1., abs(depth))
                hidden = not len(positions) or not (positions.min()-tolerance <= depth <= positions.max()+tolerance)
            reveal = ob.get('frelled_region_reveal')
            if reveal is not None:
                state = json.dumps([modes.current(scene), projection, scene.frame_current])
                selected_here = any(ob.name in layer.objects and ob.select_get(view_layer=layer)
                                    for layer in scene.view_layers)
                if reveal == state and selected_here:
                    hidden = False
                else:
                    del ob['frelled_region_reveal']
            if bool(ob.get(component_visibility.PARENT_SLICE_HIDDEN, False)) != bool(hidden):
                ob[component_visibility.PARENT_SLICE_HIDDEN] = bool(hidden)
                slice_changed = True
            hidden = hidden or figure_hidden(ob)
            for layer in scene.view_layers:
                if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hidden):
                    ob.hide_set(component_visibility.local_hidden(ob, hidden), view_layer=layer)
            component_visibility.render_visibility(scene, ob, hidden)
        component_visibility.sync(scene)
        if slice_changed:
            from . import axes, map_legend, renzogram_legend, isosurface_legend
            for legend in (map_legend, renzogram_legend, isosurface_legend):
                legend.update(scene)
            axes.update(scene)  # Hidden colour bars must not replace the main axes.
    finally:
        _visibility_updating = False


@bpy.app.handlers.persistent
def geometry_changed(scene, depsgraph):
    if _visibility_updating or not scene.get('frelled_viewer'): return
    # Region transforms/mesh edits can cross a slice without a frame or view change.
    updates = {u.id.original for u in depsgraph.updates}
    region_changed = any((isinstance(item, bpy.types.Object) and item.get('frelled_region')) or
           (isinstance(item, bpy.types.Mesh) and item.get('frelled_region_unit') is not None)
           for item in updates)
    if region_changed:
        update_visibility(scene)
    from . import axes
    whole_changed = any(isinstance(item, bpy.types.Object) and item.get('frelled_region') == 'WHOLE_CUBE'
                        for item in updates)
    if not whole_changed:
        changed_meshes = {item for item in updates if isinstance(item, bpy.types.Mesh)}
        if changed_meshes:
            whole_changed = any(ob.data in changed_meshes for ob in regions(scene)
                                if ob.get('frelled_region') == 'WHOLE_CUBE')
    if not whole_changed:
        box_collection = axes.collection(scene)
        box = next((ob for ob in box_collection.objects if ob.get('axes_part') == 'box'), None) if box_collection else None
        whole_changed = bool(box and (box in updates or box.data in updates))
    if whole_changed:
        axes.sync_wholecube_selection(scene, geometry_changed=True)


def topology(mesh):
    """Ignore face winding/order, but retain connectivity and loose edges."""
    faces = sorted(sorted(face.vertices) for face in mesh.polygons)
    edges = sorted(sorted(edge.vertices) for edge in mesh.edges)
    return hashlib.sha256(json.dumps((faces, edges)).encode()).hexdigest()


def create(context, name, shape, centre, basis):
    if name in bpy.data.objects: raise ValueError(f'{name} already exists.')
    masks.validate((name, shape, 'PIXEL', centre, basis))
    primitive = {'CUBOID':bpy.ops.mesh.primitive_cube_add, 'WHOLE_CUBE':bpy.ops.mesh.primitive_cube_add,
                 'SPHERE':bpy.ops.mesh.primitive_uv_sphere_add, 'CONE':bpy.ops.mesh.primitive_cone_add,
                 'CYLINDER':bpy.ops.mesh.primitive_cylinder_add, 'MONKEY':bpy.ops.mesh.primitive_monkey_add}[shape]
    primitive(enter_editmode=False, align='WORLD', location=(0,0,0), rotation=(0,0,0), scale=(1,1,1))
    ob = context.object
    try:
        ob.name = name
        if ob.name != name: raise ValueError('Blender could not assign the requested region name.')
        ob['frelled_region'] = shape
        points = vertices(ob.data)
        low, high = points.min(axis=0), points.max(axis=0)
        unit = (points-(low+high)/2)/(high-low)
        ob.data['frelled_region_unit'] = unit.ravel().tolist()
        ob.data['frelled_region_topology'] = topology(ob.data)
        ob.data.vertices.foreach_set('co', (unit @ np.asarray(basis).T).ravel())
        ob.data.update()
        ob.location = centre
        target = collection(context.scene)
        target.objects.link(ob)
        for coll in list(ob.users_collection):
            if coll != target: coll.objects.unlink(ob)
        ob['frelled_region_stretch'] = context.scene.frelled.spectral_stretch
        set_colour(ob, context.scene.frelled_regions.colour)
        display(ob, 'WIRE' if shape == 'WHOLE_CUBE' else context.scene.frelled_regions.display)
        context.view_layer.update()
        update_visibility(context.scene)
        return ob
    except Exception:
        remove(ob)
        raise


def remove(ob):
    from . import vector_runtime
    vector_runtime.remove_owner(ob)
    from . import figure_export
    figure_export.remove_owner(ob)
    from . import region_annotations
    region_annotations.remove_owner(ob)
    from . import flux_sum
    flux_sum.remove_owner(ob)
    from . import maps
    maps.remove_owner(ob)
    from . import flux_contours
    flux_contours.remove_owner(ob)
    from . import renzograms
    renzograms.remove_owner(ob)
    from . import isosurfaces
    isosurfaces.remove_owner(ob)
    from . import segmentation
    segmentation.remove_owner(ob)
    from . import region_axes
    region_axes.remove_owner(ob)
    from . import surveys
    surveys.remove_owner(ob)
    from . import query_markers
    query_markers.remove_owner(ob)
    mesh = ob.data
    mats = list(mesh.materials)
    bpy.data.objects.remove(ob, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)
    for mat in mats:
        if mat and mat.users == 0 and mat.get('frelled_region_material'):
            bpy.data.materials.remove(mat)


def geometry(ob):
    """Recover full affine primitive geometry, including applied native transforms."""
    if any(m.show_viewport or m.show_render for m in ob.modifiers):
        raise ValueError(f'{ob.name}: mask files cannot represent mesh modifiers.')
    points = vertices(ob.data)
    unit = np.array(ob.data.get('frelled_region_unit', []))
    if unit.size != points.size or ob.data.get('frelled_region_topology') != topology(ob.data):
        raise ValueError(f'{ob.name}: edited topology cannot be stored as a primitive mask.')
    design = np.column_stack((unit.reshape(-1,3), np.ones(len(points))))
    transform, _, rank, _ = np.linalg.lstsq(design, points, rcond=None)
    if rank < 4 or np.max(np.abs(design @ transform-points)) > 2e-5*max(1, np.max(np.abs(points))):
        raise ValueError(f'{ob.name}: edited mesh is no longer a simple primitive.')
    world = np.array(ob.matrix_world)
    centre = world[:3,:3] @ transform[3] + world[:3,3]
    basis = world[:3,:3] @ transform[:3].T
    return centre, basis


def pixel_record(scene, ob):
    stretch = positive_stretch(scene)
    centre, basis = geometry(ob)
    centre[1] /= stretch; basis[1] /= stretch
    return masks.validate((ob.name, ob['frelled_region'], 'PIXEL', centre, basis))


def apply_stretch(scene):
    """Stretch actual geometry in world Y, retaining rotations and primitive topology.

    Zero has a saved nonzero snapshot, since collapsed coordinates are not invertible.
    Restoring from zero discards edits made to the collapsed representation.
    """
    target = scene.frelled.spectral_stretch
    for ob in regions(scene):
        old = ob.get('frelled_region_stretch', target)
        if old == target: continue
        if ob.data.users > 1: ob.data = ob.data.copy()
        if old == 0:
            points = np.array(ob['frelled_zero_vertices']).reshape(-1,3)
            matrix = Matrix(np.array(ob['frelled_zero_matrix']).reshape(4,4).tolist())
            old = ob['frelled_zero_stretch']
            for key in ('frelled_zero_vertices','frelled_zero_matrix','frelled_zero_stretch'): del ob[key]
            ob.data.vertices.foreach_set('co', points.ravel())
            ob.matrix_world = matrix
        else:
            matrix = ob.matrix_world.copy()
        if target == 0:
            ob['frelled_zero_vertices'] = vertices(ob.data).ravel().tolist()
            ob['frelled_zero_matrix'] = np.array(matrix).ravel().tolist()
            ob['frelled_zero_stretch'] = old
        ratio = target/old
        # Avoid decomposing a sheared D @ world matrix into Blender TRS.
        linear = matrix.to_3x3()
        if abs(linear.determinant()) > 1e-20:
            delta = linear.inverted() @ Matrix.Diagonal((1.,ratio,1.)) @ linear
            ob.data.transform(delta.to_4x4())
        else:
            # Native zero-scale transforms are already degenerate; preserve their visible geometry.
            points = vertices(ob.data)
            world = np.array(matrix)
            points = points @ world[:3,:3].T
            points[:,1] *= ratio
            ob.data.vertices.foreach_set('co', points.ravel())
            matrix = Matrix.Translation(matrix.translation)
        matrix.translation.y *= ratio
        ob.matrix_world = matrix
        ob.data.update()
        ob['frelled_region_stretch'] = target
    from . import flux_sum
    flux_sum.update(scene)


def add(context):
    scene = context.scene; p = scene.frelled_regions
    stretch = positive_stretch(scene)
    if p.shape == 'WHOLE_CUBE':
        from . import coordinates
        if not scene.frelled_analysis.filepath: raise ValueError('Select an Analysis FITS file first.')
        _, meta, _ = coordinates.read_header(bpy.path.abspath(scene.frelled_analysis.filepath))
        nz, ny, nx = meta['shape']
        sizes = np.array((nx, nz*stretch, ny))
        centre = sizes/2
        value = 'WholeCube'; p.prefix = value
    else:
        value = masks.prefix(p.prefix)
        if value == 'WholeCube': raise ValueError('WholeCube is reserved for the Whole Cube shape.')
        sizes = np.full(3, 5.)
        centre = tuple(scene.cursor.location)
    name = masks.free_name(value, p.count, bpy.data.objects)
    return create(context, name, p.shape, centre, np.diag(sizes))


def rename(context):
    p = context.scene.frelled_regions
    objects = selected(context)
    if not objects: raise ValueError('Select one or more regions to rename.')
    value = masks.prefix(p.prefix)
    # Compute the complete plan before changing names. Selected objects may exchange names.
    occupied = set(bpy.data.objects.keys()) - {ob.name for ob in objects}
    plan = []
    for ob in objects:
        prefix = 'WholeCube' if ob['frelled_region'] == 'WHOLE_CUBE' else value
        if prefix == 'WholeCube' and ob['frelled_region'] != 'WHOLE_CUBE':
            raise ValueError('WholeCube is reserved for the Whole Cube shape.')
        name = masks.free_name(prefix, p.count, occupied)
        occupied.add(name); plan.append((ob, name))
    from . import spectrum_ui
    spectrum_ui.rename_outputs(context, plan)
    for ob, _ in plan: ob.name = 'FRELLED temporary region name'
    for ob, name in plan: ob.name = name
    return len(plan)


def toggle(context):
    p = context.scene.frelled_regions
    value = masks.prefix(p.prefix)
    objects = []
    for ob in regions(context.scene):
        try: prefix, number = masks.split_name(ob.name)
        except ValueError: continue
        if prefix == value and (p.count == 0 or number == p.count) and ob.name in context.view_layer.objects:
            objects.append(ob)
    if not objects: raise ValueError('No matching regions in this view layer.')
    chosen = [ob for ob in objects if ob.select_get()]
    for ob in (chosen if p.count == 0 and chosen else objects):
        selecting = not ob.select_get()
        if selecting and ob.hide_get():
            from . import modes
            ob['frelled_region_reveal'] = json.dumps([modes.current(context.scene),
                context.scene.get('frelled_projection', 'XY'), context.scene.frame_current])
            ob.hide_set(False); component_visibility.render_visibility(context.scene, ob, False)
        elif not selecting and 'frelled_region_reveal' in ob:
            del ob['frelled_region_reveal']
        ob.select_set(selecting)
    update_visibility(context.scene)
    active = next((ob for ob in objects if ob.select_get()), None)
    if active: context.view_layer.objects.active = active


class RegionOperator:
    @classmethod
    def poll(cls, context):
        from . import jobs, modes
        return bool(context.scene and context.scene.get('frelled_viewer') and context.mode == 'OBJECT'
                    and not jobs.active and not modes.active_build and not bpy.app.is_job_running('RENDER'))


class FRELLED_OT_region(RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.region'
    bl_label = 'Region'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(v,v,'') for v in ('ADD','RENAME','DELETE','SELECT','WIRE','SOLID')])

    @classmethod
    def description(cls, context, properties):
        return {'ADD':'Add the selected region at the 3D cursor position',
                'RENAME':'Rename selected regions, increasing counters to avoid all existing object names',
                'DELETE':'Delete selected regions',
                'SELECT':'Toggle the selection state of the specified region. "0" applies to all objects of the given prefix',
                'WIRE':'Show selected and future regions as wire outlines',
                'SOLID':'Show selected and future regions with solid surfaces'}[properties.action]

    @project_folder.output_operation(when=lambda self, context: self.action == 'RENAME' and
        bool(context.scene.frelled_project.directory) and any(ob.get('frelled_spectrum_id') for ob in selected(context)))
    def execute(self, context):
        try:
            p = context.scene.frelled_regions
            if self.action == 'ADD': p.status = 'Added '+add(context).name
            elif self.action == 'RENAME': p.status = f'Renamed {rename(context)} region(s).'
            elif self.action == 'SELECT': toggle(context); p.status = ''
            elif self.action == 'DELETE':
                objects = selected(context)
                if not objects: raise ValueError('Select one or more regions to delete.')
                for ob in objects: remove(ob)
                p.status = f'Deleted {len(objects)} region(s).'
            else:
                p.display = self.action
                for ob in selected(context): display(ob, self.action)
                p.status = ''
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


def default_directory(scene):
    if scene.frelled_project.directory:
        return project_folder.output_directory(scene, 'Regions')
    previous = scene.frelled_regions.directory
    return Path(bpy.path.abspath(previous)) if previous else Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()


def world(scene):
    return masks.World(bpy.path.abspath(scene.frelled_analysis.filepath), scene.frelled_analysis.rest_frequency)


def quick_catalogue(scene, records):
    from . import coordinates
    p = scene.frelled_analysis
    convention = 'DEFAULT' if p.convention == 'PIXELS' else p.convention
    source = coordinates.Source(bpy.path.abspath(p.filepath), p.rest_frequency, convention, p.sky)
    offset = coordinates.OFFSETS[scene.get('frelled_projection', 'XY')]
    pixels = np.array([record[3][[0,2,1]]-offset for record in records])
    values = source.evaluate(pixels)
    if p.convention == 'PIXELS': values[:,2] = pixels[:,2]
    if not np.isfinite(values).all(): raise ValueError('QuickCat coordinates are undefined for one or more regions.')
    titles = source.sky_titles()+[source.spec_title]
    if p.convention == 'PIXELS': titles[2] = 'Z [pixels]'
    if source.celestial is not None: titles[:2] = [title+' [deg]' for title in titles[:2]]
    width = max(12, max(len(record[0]) for record in records))
    lines = ['# FRELLED QuickCat: selected regions; spatial coordinates are decimal.',
             '# Source | '+' | '.join(titles),
             '# Analysis FITS: '+str(source.identity[0]),
             '# Projection: '+scene.get('frelled_projection', 'XY')]
    for record, row in zip(records, values):
        lines.append(f'{record[0]:<{width}}  '+ '  '.join(f'{v:18.10g}' for v in row))
    return '\n'.join(lines)+'\n'


@operations.blocking('Exporting regions…', context_index=0)
def export(context, directory):
    objects = selected(context)
    if not objects: raise ValueError('Select one or more regions to export.')
    records = [pixel_record(context.scene, ob) for ob in objects]
    converter = world(context.scene)
    projection = context.scene.get('frelled_projection', 'XY')
    contents = (masks.text(records), masks.text([converter.export(r, projection) for r in records]),
                quick_catalogue(context.scene, records))
    directory = Path(directory).resolve()
    if not directory.is_dir(): raise ValueError('Choose an existing export folder.')
    numbers = [int(m[1]) for path in directory.iterdir()
               if (m := re.fullmatch(r'(?:BlenderMask|WCSMask|QuickCat)_([0-9]+)\.txt', path.name, re.I))]
    number = max(numbers, default=-1)+1
    paths = [directory/f'{stem}_{number:03}.txt' for stem in ('BlenderMask','WCSMask','QuickCat')]
    made = []
    try:
        for path, content in zip(paths, contents):
            with path.open('x', encoding='utf-8', newline='\n') as stream:
                made.append(path); stream.write(content)
    except Exception:
        for path in made: path.unlink()
        raise
    context.scene.frelled_regions.directory = str(directory)
    return paths


class FRELLED_OT_region_export(RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.region_export'
    bl_label = 'Export region masks'
    bl_description = 'Export selected regions to numbered BlenderMask, WCSMask and QuickCat files in the chosen folder'
    directory: StringProperty(subtype='DIR_PATH')
    filter_folder: bpy.props.BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        self.directory = str(default_directory(context.scene))
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        try:
            paths = export(context, self.directory or str(default_directory(context.scene)))
            counter = paths[0].stem.rsplit('_',1)[1]
            context.scene.frelled_regions.status = f'Exported masks and QuickCat ({counter}).'
            self.report({'INFO'}, context.scene.frelled_regions.status)
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


def prepare(scene, path):
    legacy = None
    def restore_legacy(name, values):
        nonlocal legacy
        if legacy is None:
            legacy = masks.LegacyWorld(bpy.path.abspath(scene.frelled_analysis.filepath), scene.frelled_analysis.rest_frequency)
        return legacy.restore(name, values)
    records = masks.read(path, legacy_world=restore_legacy)
    converter = world(scene) if any(r[2] in masks.WORLD_SPACES for r in records) else None
    positive_stretch(scene)
    return [converter.restore(r) if r[2] in masks.WORLD_SPACES else r for r in records]


def conflicts(records):
    occupied = set(bpy.data.objects.keys()); result = []
    for index, record in enumerate(records):
        if record[0] in occupied: result.append(index)
        occupied.add(record[0])
    return result


@operations.blocking('Importing regions…', context_index=0)
def import_records(context, records, decisions):
    """Plan all names first; rollback the entire import on construction failure."""
    stretch = positive_stretch(context.scene)
    occupied = set(bpy.data.objects.keys())
    # Reserve incoming original names so renumbering cannot create fresh conflicts.
    reserved = occupied | {r[0] for r in records}
    plan = []; skipped = 0
    for index, record in enumerate(records):
        name, shape, _, centre, basis = masks.validate(record)
        if name in occupied:
            if decisions.get(index, 'SKIP') == 'SKIP': skipped += 1; continue
            prefix, count = masks.split_name(name)
            name = masks.free_name(prefix, count, reserved)
        occupied.add(name); reserved.add(name)
        centre = centre.copy(); basis = basis.copy()
        centre[1] *= stretch; basis[1] *= stretch
        plan.append((name, shape, centre, basis))
    before = list(context.selected_objects); active = context.view_layer.objects.active
    made = []
    try:
        for args in plan: made.append(create(context, *args))
    except Exception:
        for ob in made: remove(ob)
        for ob in before: ob.select_set(True)
        context.view_layer.objects.active = active
        raise
    if made:
        for ob in context.selected_objects: ob.select_set(False)
        visible = [ob for ob in made if not ob.hide_get()]
        for ob in visible: ob.select_set(True)
        context.view_layer.objects.active = visible[-1] if visible else None
    context.scene.frelled_regions.status = f'Imported {len(made)} region(s); skipped {skipped}.'
    return made


class FRELLED_RegionConflict(bpy.types.PropertyGroup):
    index: IntProperty()
    choice: EnumProperty(items=[('SKIP','Skip','Keep the existing object'),
                                ('RENAME','Renumber','Import with the next free counter')], default='SKIP')


class FRELLED_OT_region_conflicts(RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.region_conflicts'
    bl_label = 'Resolve region name conflicts'
    bl_options = {'UNDO'}
    payload: StringProperty(options={'HIDDEN'})
    rows: CollectionProperty(type=FRELLED_RegionConflict)
    all_choice: EnumProperty(name='Apply to all', default='INDIVIDUAL', items=[
        ('INDIVIDUAL','Choose individually','Use the choices below'),
        ('SKIP','Skip all conflicts',''), ('RENAME','Renumber all conflicts','')])

    def records(self):
        return [masks.validate(r) for r in json.loads(self.payload)]

    def invoke(self, context, event):
        records = self.records(); self.rows.clear()
        for index in conflicts(records):
            row = self.rows.add(); row.index = index; row.name = records[index][0]
        return context.window_manager.invoke_props_dialog(self, width=480)

    def draw(self, context):
        self.layout.label(text='Existing objects are kept. Choose how to import conflicts.')
        self.layout.prop(self, 'all_choice')
        if self.all_choice == 'INDIVIDUAL':
            self.layout.template_list('FRELLED_UL_region_conflicts', '', self, 'rows',
                                     context.scene.frelled_regions, 'conflict_index', rows=5)

    def execute(self, context):
        try:
            records = self.records()
            decisions = ({row.index:row.choice for row in self.rows} if self.all_choice == 'INDIVIDUAL'
                         else {i:self.all_choice for i in range(len(records))})
            import_records(context, records, decisions)
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_UL_region_conflicts(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.label(text=item.name); layout.prop(item, 'choice', text='')


class FRELLED_OT_region_import(RegionOperator, bpy.types.Operator, ImportHelper):
    bl_idname = 'frelled.region_import'
    bl_label = 'Import region masks'
    bl_description = 'Import regions from a specified BlenderMask or WCSMask file. Existing objects are always preserved.'
    bl_options = {'UNDO'}
    filename_ext = '.txt'
    filter_glob: StringProperty(default='*.txt', options={'HIDDEN'})

    def invoke(self, context, event):
        self.filepath = str(default_directory(context.scene))+'/'
        return ImportHelper.invoke(self, context, event)

    def execute(self, context):
        try:
            records = prepare(context.scene, self.filepath)
            context.scene.frelled_regions.directory = str(Path(self.filepath).parent)
            if conflicts(records):
                payload = json.dumps([(n,s,c,p.tolist(),b.tolist()) for n,s,c,p,b in records])
                bpy.ops.frelled.region_conflicts('INVOKE_DEFAULT', payload=payload)
            else: import_records(context, records, {})
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'}, str(exc)); return {'CANCELLED'}


class FRELLED_PT_regions(AnalysisPanel, bpy.types.Panel):
    bl_label = 'Region setup'
    bl_order = 3

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_regions; layout = self.layout
        from . import panel_help
        panel_help.heading(layout, 'Set up regions for analysis', 'regions')
        row = layout.row(align=True)
        name = row.row(align=True); name.enabled = p.shape != 'WHOLE_CUBE'; name.prop(p, 'prefix')
        count = row.row(align=True); count.ui_units_x = 2; count.prop(p, 'count')
        row.prop(p, 'shape')
        row.operator('frelled.region', text='Rename').action = 'RENAME'
        row = layout.row(align=True)
        row.operator('frelled.region', text='Add').action = 'ADD'
        row.operator('frelled.region', text='Delete').action = 'DELETE'
        row.operator('frelled.region_import', text='Import')
        row.operator('frelled.region_export', text='Export')
        row = layout.grid_flow(row_major=True, columns=4, even_columns=True, align=True)
        row.operator('frelled.region', text='(Un)select').action = 'SELECT'
        row.prop(p, 'colour', text='')
        for value in ('WIRE','SOLID'):
            row.operator('frelled.region', text=value.title(), depress=p.display == value).action = value
        if context.scene.frelled.spectral_stretch == 0:
            wrapped_label(layout, context, 'Regions are collapsed. Restore positive stretch before editing them.')
        if p.status: wrapped_label(layout, context, p.status)


CLASSES = (FRELLED_RegionSettings, FRELLED_RegionConflict, FRELLED_OT_region,
           FRELLED_OT_region_export, FRELLED_UL_region_conflicts,
           FRELLED_OT_region_conflicts, FRELLED_OT_region_import, FRELLED_PT_regions)
