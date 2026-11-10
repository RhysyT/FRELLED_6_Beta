"""Regional flux actions and editable voxel meshes with a viewport point display."""
from . import component_visibility
import json
from pathlib import Path
import unicodedata

import bpy
import bmesh
import blf
import numpy as np
from bpy_extras.io_utils import ExportHelper
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from . import regions, maps_science, flux_sum_science as science, region_history, project_folder

KEY = 'VOXELS'
MORE_RESULTS_NOTE = 'Showing the first two selected results. Select fewer objects to view others.'
_handle = None
_cache = {}
_shaders = {}
EPS = 1e-5
OFFSETS = (Vector((1.3e-5, 2.1e-5, 3.7e-5)),
           Vector((2.9e-5, 3.1e-5, 1.7e-5)),
           Vector((3.3e-5, 1.9e-5, 2.3e-5)))
DIRECTIONS = (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))


def check_voxel_budget(counts):
    from .mapping import check_mesh_budget
    return check_mesh_budget(counts, limit_name='point_cloud_voxels')


def objects(scene):
    return [ob for ob in scene.objects if ob.type == 'MESH' and ob.get('frelled_flux_cloud')]


def evaluated(context, ob):
    """Copy evaluated vertices into native cube coordinates, then release the copy."""
    stretch = regions.positive_stretch(context.scene)
    evaluated_ob = ob.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated_ob.to_mesh()
    try:
        points = regions.vertices(mesh)
        matrix = np.asarray(evaluated_ob.matrix_world)
        points = points @ matrix[:3, :3].T + matrix[:3, 3]
        points = points[:, [0, 2, 1]]
        points[:, 2] /= stretch
        if not len(points) or not np.isfinite(points).all():
            raise ValueError(ob.name+': the mesh needs finite vertices.')
        faces = [tuple(face.vertices) for face in mesh.polygons]
        return points, faces
    finally:
        evaluated_ob.to_mesh_clear()


def hits(bvh, origin, direction, length, epsilon=EPS):
    count = 0
    start = origin.copy()
    remaining = length
    while remaining > 0:
        location, _, _, distance = bvh.ray_cast(start, direction, remaining)
        if location is None: break
        count += 1
        remaining -= distance+epsilon
        start = location+direction*epsilon
    return count


def inside(bvh, point, length, epsilon=EPS):
    votes = 0
    for i, (direction, offset) in enumerate(zip(DIRECTIONS, OFFSETS)):
        votes += hits(bvh, point+offset*(epsilon/EPS), direction, length, epsilon) % 2
        if votes >= 2: return True
        if votes+2-i < 2: break
    # Include voxel centres on the surface, consistently with bounding-box sums.
    location, _, _, distance = bvh.find_nearest(point, epsilon)
    return location is not None and distance <= epsilon


def voxel_indices(points, faces, shape):
    if not faces: raise ValueError('"Arbitrary" needs mesh faces enclosing a volume.')
    native = points-np.array([.5, .5, 0.])
    bvh = BVHTree.FromPolygons(native.tolist(), faces, all_triangles=False)
    bounds = [points.min(axis=0).tolist(), points.max(axis=0).tolist()]
    low, high = maps_science.extent(bounds, shape)
    length = float(np.linalg.norm(native.max(axis=0)-native.min(axis=0)))+10
    # BVH/mathutils coordinates use float32. A fixed 1e-5 step can fail to move
    # past a face at large pixel indices, repeatedly hitting the same triangle.
    epsilon = max(EPS, float(np.spacing(np.float32(max(1., np.abs(native).max()))))*4)
    indices = []
    for z in range(int(low[2]), int(high[2])):
        for y in range(int(low[1]), int(high[1])):
            for x in range(int(low[0]), int(high[0])):
                if inside(bvh, Vector((x, y, z)), length, epsilon):
                    indices.append((x, y, z))
                    check_voxel_budget([len(indices)])
    if not indices: raise ValueError('No Analysis voxel centres are inside this mesh.')
    # Non-manifold edges include holes and ambiguous/self-intersecting surfaces.
    bm = bmesh.new()
    try:
        for point in native: bm.verts.new(point)
        bm.verts.ensure_lookup_table()
        for face in faces: bm.faces.new([bm.verts[i] for i in face])
        open_mesh = any(not edge.is_manifold for edge in bm.edges)
    finally:
        bm.free()
    return np.asarray(indices, dtype=np.int64), bounds, open_mesh


def build(scene, owner, indices, result):
    check_voxel_budget([len(indices)])
    mesh = bpy.data.meshes.new(owner.name+' flux voxels')
    ob = None
    try:
        points = indices.astype(float)+np.array([.5, .5, 0.])
        points = points[:, [0, 2, 1]]
        points[:, 1] *= regions.positive_stretch(scene)
        mesh.from_pydata(points.tolist(), [], [])
        mesh.update()
        ob = bpy.data.objects.new(owner.name+' PointCloud', mesh)
        ob['frelled_flux_cloud'] = True
        ob['frelled_mapping_product'] = KEY
        ob['frelled_mapping_region'] = owner
        ob['frelled_mapping_hidden'] = False
        ob['frelled_flux_stretch'] = scene.frelled.spectral_stretch
        ob['frelled_flux_result'] = json.dumps(result, allow_nan=False)
        ob.show_in_front = False
        scene.collection.objects.link(ob)
        return ob
    except Exception:
        if ob: bpy.data.objects.remove(ob, do_unlink=True)
        if mesh.users == 0: bpy.data.meshes.remove(mesh)
        raise


def remove(ob):
    _cache.pop(ob.as_pointer(), None)
    mesh = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if mesh.users == 0: bpy.data.meshes.remove(mesh)


def remove_owner(owner):
    for ob in list(bpy.data.objects):
        if ob.get('frelled_flux_cloud') and ob.get('frelled_mapping_region') == owner:
            remove(ob)


def stretch_cloud(scene, ob):
    target = scene.frelled.spectral_stretch
    old = float(ob.get('frelled_flux_stretch', target))
    if old == target: return
    if ob.data.users > 1: ob.data = ob.data.copy()
    if old == 0:
        ob.data.vertices.foreach_set('co', ob['frelled_flux_zero_vertices'])
        ob.matrix_world = Matrix(np.asarray(ob['frelled_flux_zero_matrix']).reshape(4, 4).tolist())
        old = ob['frelled_flux_zero_stretch']
        for key in ('vertices', 'matrix', 'stretch'): del ob['frelled_flux_zero_'+key]
    matrix = ob.matrix_world.copy()
    if target == 0:
        ob['frelled_flux_zero_vertices'] = regions.vertices(ob.data).ravel().tolist()
        ob['frelled_flux_zero_matrix'] = np.asarray(matrix).ravel().tolist()
        ob['frelled_flux_zero_stretch'] = old
    world = np.asarray(matrix)
    points = regions.vertices(ob.data) @ world[:3, :3].T + world[:3, 3]
    points[:, 1] *= target/old
    # Bake transforms when changing stretch, preserving manually edited world positions.
    ob.data.vertices.foreach_set('co', points.ravel())
    ob.matrix_world = Matrix.Identity(4)
    ob.data.update()
    ob['frelled_flux_stretch'] = target
    _cache.pop(ob.as_pointer(), None)


def update(scene):
    for ob in objects(scene):
        stretch_cloud(scene, ob)
        owner = ob.get('frelled_mapping_region')
        hide = bool(ob.get('frelled_mapping_hidden')) or regions.figure_hidden(owner) or owner is None or owner.name not in scene.objects
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hide):
                ob.hide_set(component_visibility.local_hidden(ob, hide), view_layer=layer)
        component_visibility.render_visibility(scene, ob, hide)


def targets(context):
    direct = [ob for ob in context.selected_objects if ob.get('frelled_flux_cloud')]
    owners = set(regions.selected(context))
    return sorted(set(direct+[ob for ob in objects(context.scene)
                              if ob.get('frelled_mapping_region') in owners]), key=lambda ob: ob.name)


def report_lines(name, result):
    lines = [name, f'Voxels: {result["voxel_count"]:,} ({result["finite_voxels"]:,} finite)',
             f'Raw sum: {result["raw_sum"]:.9g} {result["input_unit"]}',
             f'Spectral integral: {result["spectral_integral"]:.9g} {result["integral_unit"]}']
    if 'isosurface_level' in result:
        lines.append(f'Isosurface selection: values > {result["isosurface_level"]:.9g} {result["input_unit"]} within the parent region bounding box.')
    if result['total_flux'] is not None:
        lines.append(f'Total flux: {result["total_flux"]:.9g} {result["normalised_unit"]}')
    else:
        for key, label in (('gaussian_integral', 'Gaussian beam'), ('tophat_integral', 'Top-hat beam')):
            value = result[key]
            lines.append(label+': '+(f'{value:.9g} {result["normalised_unit"]}' if value is not None else 'unavailable'))
    if result['beam']:
        lines.append(f'Gaussian beam area: {result["beam"]["gaussian_pixels"]:.9g} pixels')
        lines.append('Spatial pixel area uses the WCS projection plane at the reference pixel.')
    edits = result.get('cloud_edits')
    if edits:
        lines.append(f'Cloud vertices: {edits["vertices"]:,}. Skipped: {edits["skipped_vertices"]:,}. Duplicates: {edits["duplicate_vertices"]:,}.')
    lines.extend(result['warnings'])
    return lines


def calculate(context, method):
    scene = context.scene
    regions.positive_stretch(scene)
    if context.mode == 'EDIT_MESH':
        for ob in context.objects_in_mode: ob.update_from_editmode()
    context.view_layer.update()
    path = scene.frelled_analysis.filepath.strip()
    if not path: raise ValueError('Select an Analysis FITS file first.')
    path = bpy.path.abspath(path)
    from .coordinates import read_header
    _, meta, _ = read_header(path)
    staged = []
    results = []
    if method == 'RECALCULATE':
        sources = targets(context)
        if not sources: raise ValueError('Select a voxel map, or its owning region, to use "Recalculate".')
    else:
        sources = regions.selected(context)
        if method == 'ARBITRARY':
            sources += sorted((ob for ob in context.selected_objects
                               if ob.get('frelled_mapping_product') == 'ISOSURFACES'
                               and 'frelled_isosurface_level' in ob), key=lambda ob: ob.name)
        if not sources:
            raise ValueError('Select one or more regions or isosurfaces first.' if method == 'ARBITRARY'
                             else 'Select one or more regions first.')
    try:
        for source in sources:
            isosurface = method == 'ARBITRARY' and source.get('frelled_mapping_product') == 'ISOSURFACES'
            owner = source.get('frelled_mapping_region') if method == 'RECALCULATE' or isosurface else source
            if owner is None or owner.name not in scene.objects:
                raise ValueError(source.name+': the owning region is unavailable.')
            points, faces = evaluated(context, owner if isosurface else source)
            bounds = [points.min(axis=0).tolist(), points.max(axis=0).tolist()]
            indices = None
            extra = {}
            if method == 'ARBITRARY' and not isosurface:
                indices, bounds, open_mesh = voxel_indices(points, faces, meta['shape'])
                extra['open_mesh'] = open_mesh
            elif method == 'RECALCULATE':
                indices, edits = science.cloud_indices(points-np.array([.5, .5, 0.]), meta['shape'])
                extra['cloud_edits'] = edits
            if isosurface:
                result, indices = science.extract(path, bounds, rest=scene.frelled_analysis.rest_frequency,
                    convention=scene.frelled_analysis.convention,
                    threshold=float(source['frelled_isosurface_level']), return_indices=True,
                    budget=check_voxel_budget)
            else:
                result = science.extract(path, bounds, indices, scene.frelled_analysis.rest_frequency,
                                         scene.frelled_analysis.convention)
            result.update(extra, method=method, region=owner.name, mesh=source.name,
                          timestamp_utc=region_history.timestamp())
            if extra.get('open_mesh'):
                result['warnings'].append('Open mesh: the legacy three-axis majority rule was used. Large openings can make the enclosed volume ambiguous.')
            if method == 'ARBITRARY':
                cloud = build(scene, owner, indices, result)
                if isosurface: cloud.name = source.name+' PointCloud'
                staged.append(cloud)
            results.append((owner, source, result))
    except Exception:
        for ob in staged: remove(ob)
        raise
    if method == 'ARBITRARY':
        owners = {owner for owner, _, _ in results}
        for ob in list(objects(scene)):
            if ob not in staged and ob.get('frelled_mapping_region') in owners: remove(ob)
        for owner in owners: regions.display(owner, 'WIRE')
    messages = []
    for owner, source, result in results:
        encoded = json.dumps(result, allow_nan=False)
        owner['frelled_flux_result'] = encoded
        if method == 'RECALCULATE' or source.get('frelled_mapping_product') == 'ISOSURFACES':
            source['frelled_flux_result'] = encoded
        print('\n'.join(report_lines(owner.name, result)), flush=True)
        value = result['total_flux'] if result['total_flux'] is not None else result['gaussian_integral']
        messages.append(owner.name+': '+(f'{value:.7g} {result["normalised_unit"]}' if value is not None else 'raw sum '+f'{result["raw_sum"]:.7g} (beam correction unavailable)'))
    scene.frelled_mapping.status = 'Sum flux: '+'. '.join(messages)
    if any(result['warnings'] for _, _, result in results):
        scene.frelled_mapping.status += '. See "Flux results" for metadata notes.'
    parameters = region_history.PerRegion({owner.name: dict(analysis=region_history.analysis_settings(scene), result=result)
                                          for owner, _, result in results})
    for owner, _, _ in results:
        related = [result for target, _, result in results if target == owner]
        if len(related) > 1: parameters[owner.name]['results'] = related
    region_history.write_records(scene, parameters, 'maps', 'Sum flux ('+method.title()+')', parameters)
    update(scene)
    return len(results)


def action(context, action):
    if action in {'CUBES', 'ARBITRARY', 'RECALCULATE'}: return calculate(context, action)
    if action == 'GENERATE': return calculate(context, 'ARBITRARY')
    clouds = targets(context)
    if not clouds: raise ValueError('Select a voxel map or a region with a voxel map first.')
    if action == 'VISIBILITY':
        hide = all(not ob.get('frelled_mapping_hidden', False) for ob in clouds)
        for ob in clouds: ob['frelled_mapping_hidden'] = hide
    elif action == 'SELECT':
        for ob in clouds:
            ob['frelled_mapping_hidden'] = False
        update(context.scene)
        for ob in clouds:
            ob.select_set(True)
            context.view_layer.objects.active = ob
    elif action == 'DELETE':
        for ob in clouds: remove(ob)
    update(context.scene)
    return len(clouds)


def result_snapshot(context, regions_only=False, include_isosurfaces=False):
    owners = regions.selected(context)
    clouds = [ob for ob in context.selected_objects if ob.get('frelled_flux_cloud') or
              (ob.get('frelled_mapping_product') == 'ISOSURFACES' and ob.get('frelled_flux_result'))]
    # Automatic region calculations must ignore stale selected voxel maps.
    # Isosurface calculations also have selected map objects as their sources.
    sources = owners + ([ob for ob in clouds if ob.get('frelled_mapping_product') == 'ISOSURFACES']
                        if include_isosurfaces else [])
    chosen = sources if regions_only else clouds or owners
    chosen = [ob for ob in chosen if ob.get('frelled_flux_result')]
    entries = []
    for ob in chosen[:2]:
        owner = ob.get('frelled_mapping_region') if ob.get('frelled_flux_cloud') or ob.get('frelled_mapping_product') == 'ISOSURFACES' else ob
        entries.append(dict(name=ob.name, region_name=owner.name if owner else ob.name,
                            result=json.loads(ob['frelled_flux_result'])))
    return dict(results=entries, selected_count=len(chosen))


def result_lines(entry):
    result = entry['result']
    return report_lines(entry['name'], result)+[result['method'].title()+' at '+result['timestamp_utc']]


def results_text(snapshot):
    """Plain human-readable ASCII, retaining unusual characters as explicit escapes."""
    text = 'Flux results\n\n'+'\n\n'.join('\n'.join(result_lines(entry)) for entry in snapshot['results'])+'\n'
    if snapshot['selected_count'] > 2: text += '\n'+MORE_RESULTS_NOTE+'\n'
    for old, new in (('\u00b5', 'u'), ('\u03bc', 'u'), ('\u00b0', ' deg'),
                     ('\u2212', '-'), ('\u2013', '-'), ('\u2014', '-')):
        text = text.replace(old, new)
    normalised = ''.join(char for char in unicodedata.normalize('NFKD', text) if not unicodedata.combining(char))
    return normalised.encode('ascii', 'backslashreplace').decode('ascii')


def results_path(snapshot, scene=None):
    entries = snapshot['results']
    name = region_history.filename(entries[0]['region_name']) if entries else 'Region'
    scene = scene or bpy.context.scene
    folder = (project_folder.output_directory(scene, 'Regions') if scene.frelled_project.directory else
              Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home())
    return str(folder/(name+'_SumFlux.txt'))


def wrapped_result_lines(text, width, measure):
    lines = []
    line = ''
    for word in text.split():
        candidate = line+' '+word if line else word
        if line and measure(candidate) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines+[line] if line else lines


class FRELLED_OT_flux_results_save(bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.flux_results_save'
    bl_label = 'Save results'
    bl_description = 'Save the displayed flux results as a plain ASCII text file'
    filename_ext = '.txt'
    filter_glob: bpy.props.StringProperty(default='*.txt', options={'HIDDEN'})
    snapshot: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    check_existing: bpy.props.BoolProperty(default=True, options={'HIDDEN'})

    def invoke(self, context, event):
        if not self.snapshot:
            self.snapshot = json.dumps(result_snapshot(context), allow_nan=False)
        snapshot = json.loads(self.snapshot)
        if not snapshot['results']:
            self.report({'ERROR'}, 'Select a region, isosurface or voxel map with saved flux results.')
            return {'CANCELLED'}
        if not self.filepath: self.filepath = results_path(snapshot, context.scene)
        return ExportHelper.invoke(self, context, event)

    def execute(self, context):
        try:
            snapshot = json.loads(self.snapshot)
            if not snapshot['results']: raise ValueError('No displayed flux results to save.')
            Path(bpy.path.abspath(self.filepath)).write_text(results_text(snapshot), encoding='ascii')
        except (OSError, ValueError, KeyError) as exc:
            self.report({'ERROR'}, 'Could not save flux results: '+str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Saved flux results: '+self.filepath)
        return {'FINISHED'}


class FRELLED_OT_flux_results(bpy.types.Operator):
    bl_idname = 'frelled.flux_results'
    bl_label = 'Flux results'
    bl_description = 'Show saved regional sums, beam corrections and metadata notes. Calculate again after changing the region, voxels or Analysis header'
    regions_only: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    include_isosurfaces: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    snapshot: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    def invoke(self, context, event):
        self.snapshot = json.dumps(result_snapshot(context, self.regions_only, self.include_isosurfaces), allow_nan=False)
        return context.window_manager.invoke_props_dialog(self, width=640)
    def execute(self, context): return {'FINISHED'}
    def draw(self, context):
        scale = context.preferences.system.ui_scale
        popup = context.region_popup
        width = (popup.width if popup and popup.width > 0 else 640*scale)-40*scale
        blf.size(0, context.preferences.ui_styles[0].widget.points*scale)
        def label(layout, text):
            for line in wrapped_result_lines(text, width, lambda value: blf.dimensions(0, value)[0]):
                layout.label(text=line)
        snapshot = json.loads(self.snapshot)
        for entry in snapshot['results']:
            box = self.layout.box()
            for line in result_lines(entry): label(box, line)
        if snapshot['selected_count'] > 2:
            label(self.layout, MORE_RESULTS_NOTE)
        row = self.layout.row(align=True)
        row.operator_context = 'INVOKE_DEFAULT'
        save = row.operator('frelled.flux_results_save', text='Save results')
        save.snapshot = self.snapshot
        row.separator(factor=.3)
        right = row.row(align=True)
        right.alignment = 'EXPAND'
        # Replace the dialog's standard footer with a single native dismissal.
        # This read-only report has nothing to apply or cancel.
        right.template_popup_confirm("", cancel_text="OK")


@bpy.app.handlers.persistent
def changed(scene, depsgraph):
    if any(isinstance(update.id, (bpy.types.Mesh, bpy.types.Object)) for update in depsgraph.updates):
        _cache.clear()


@bpy.app.handlers.persistent
def clear(_=None):
    _cache.clear()
    _shaders.clear()


def draw():
    """Loose mesh vertices need an explicit point display in Object Mode in 5.2."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    context = bpy.context
    if not context.scene or not context.scene.get('frelled_viewer') or context.region_data is None: return
    clipping = bool(context.region_data.use_clip_planes)
    planes = np.asarray(context.region_data.clip_planes) if clipping else None
    shader = _shaders.get('points')
    if shader is None:
        shader = gpu.shader.from_builtin('POINT_UNIFORM_COLOR')
        _shaders['points'] = shader
    previous_depth = gpu.state.depth_test_get()
    previous_blend = gpu.state.blend_get()
    try:
        gpu.state.depth_test_set('LESS_EQUAL')
        gpu.state.blend_set('ALPHA')
        for ob in objects(context.scene):
            if ob.mode == 'EDIT' or not ob.visible_get(view_layer=context.view_layer, viewport=context.space_data): continue
            owner = ob.get('frelled_mapping_region')
            if owner is None or owner.name not in context.scene.objects: continue
            token = ob.as_pointer()
            signature = (tuple(np.asarray(ob.matrix_world).ravel()), tuple(planes.ravel()) if clipping else ())
            entry = _cache.get(token)
            if entry is None or entry[0] != signature:
                points = regions.vertices(ob.data)
                matrix = np.asarray(ob.matrix_world)
                points = points @ matrix[:3, :3].T + matrix[:3, 3]
                if clipping:
                    points = points[((points @ planes[:, :3].T + planes[:, 3]) >= 0).all(axis=1)]
                batch = batch_for_shader(shader, 'POINTS', {'pos': points.astype(np.float32)}) if len(points) else None
                entry = (signature, batch)
                _cache[token] = entry
            if entry[1] is None: continue
            shader.bind()
            shader.uniform_float('color', (1., .45, .06, 1.) if ob.select_get() else (.15, .85, 1., 1.))
            gpu.state.point_size_set(4.0*context.preferences.system.ui_scale)
            entry[1].draw(shader)
    finally:
        gpu.state.depth_test_set(previous_depth)
        gpu.state.blend_set(previous_blend)


def register():
    global _handle
    bpy.utils.register_class(FRELLED_OT_flux_results_save)
    bpy.utils.register_class(FRELLED_OT_flux_results)
    bpy.app.handlers.depsgraph_update_post.append(changed)
    bpy.app.handlers.load_pre.append(clear)
    if not bpy.app.background:
        _handle = bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW')


def unregister():
    global _handle
    if _handle is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle, 'WINDOW')
        _handle = None
    for handlers, callback in ((bpy.app.handlers.depsgraph_update_post, changed), (bpy.app.handlers.load_pre, clear)):
        if callback in handlers: handlers.remove(callback)
    clear()
    bpy.utils.unregister_class(FRELLED_OT_flux_results)
    bpy.utils.unregister_class(FRELLED_OT_flux_results_save)
