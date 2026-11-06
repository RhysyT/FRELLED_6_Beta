"""Renderable, selectable axes with cached science and inexpensive display updates."""
from . import component_visibility
import json
import math
import uuid
from contextlib import contextmanager
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

_models = {}
_signatures = {}
_views = {}
_wholecube_matches = {}
_captures = set()
NORMAL = {'XY': 2, 'XZ': 1, 'ZY': 0}  # Data order; Blender maps (x,y,k) to (x,k,y).


def world(point):
    return Vector((point[0], point[2], point[1]))


def model(scene):
    token = scene.get('frelled_axes_token')
    if not token:
        return None
    if token not in _models:
        _models[token] = json.loads(scene['frelled_axes_model'])
    return _models[token]


def collection(scene):
    token = scene.get('frelled_axes_token')
    return next((c for c in scene.collection.children if token and c.get('frelled_axes_owner') == token), None)


def wholecube_matches_box(owner, box):
    """Compare actual corners, so edits and rotations cannot masquerade as a cube."""
    if (owner.type != 'MESH' or len(owner.data.vertices) != 8 or
            len(owner.data.edges) != 12 or len(owner.data.polygons) != 6 or
            any(mod.show_viewport for mod in owner.modifiers)):
        return False
    corners = np.array([owner.matrix_world @ vertex.co for vertex in owner.data.vertices])
    box_points = np.array([box.matrix_world @ point.co.xyz
                           for spline in box.data.splines for point in spline.points])
    if box_points.shape != (24, 3) or not np.isfinite(corners).all() or not np.isfinite(box_points).all():
        return False
    tolerance = max(1e-5, float(np.max(np.ptp(box_points, axis=0))) * 1e-6)
    distances = np.linalg.norm(corners[:, None, :] - box_points[None, :, :], axis=2)
    return bool(np.all(np.min(distances, axis=1) <= tolerance) and
                np.all(np.min(distances, axis=0) <= tolerance))


def sync_wholecube_selection(scene, geometry_changed=False):
    """Selection is polled; corner comparison runs only after geometry changes."""
    coll = collection(scene)
    if coll is None:
        return
    box = next((ob for ob in coll.objects if ob.get('axes_part') == 'box'), None)
    if box is None:
        return
    owners = [ob for ob in scene.objects if ob.get('frelled_region') == 'WHOLE_CUBE']
    matched = False
    if len(owners) == 1:
        owner = owners[0]
        identity = (box.as_pointer(), owner.as_pointer())
        cached = _wholecube_matches.get(scene.as_pointer())
        if geometry_changed or cached is None or cached[:2] != identity:
            cached = (*identity, wholecube_matches_box(owner, box))
            _wholecube_matches[scene.as_pointer()] = cached
        matched = cached[2]
    else:
        _wholecube_matches.pop(scene.as_pointer(), None)
    for layer in scene.view_layers:
        if box.name not in layer.objects:
            continue
        selected = bool(scene.as_pointer() not in _captures and matched
                        and owner.name in layer.objects and owner.select_get(view_layer=layer)
                        and not owner.hide_get(view_layer=layer))
        hide = bool(scene.frelled_analysis.hide or selected)
        if box.hide_get(view_layer=layer) != component_visibility.local_hidden(box, hide):
            box.hide_set(component_visibility.local_hidden(box, hide), view_layer=layer)


@contextmanager
def capture_visibility(scene):
    """The WholeCube selection wire is an overlay, so retain the real box in images."""
    key = scene.as_pointer()
    nested = key in _captures
    _captures.add(key)
    try:
        sync_wholecube_selection(scene)
        yield
    finally:
        if not nested:
            _captures.discard(key)
            sync_wholecube_selection(scene)


def dispose(coll):
    if coll is None:
        return
    token = coll.get('frelled_axes_owner')
    for ob in list(coll.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if data and data.users == 0:
            bpy.data.curves.remove(data)
    bpy.data.collections.remove(coll)
    for mat in list(bpy.data.materials):
        if mat.get('frelled_axes_owner') == token and mat.users == 0:
            bpy.data.materials.remove(mat)
    _models.pop(token, None)


def layout(science, projection, negative, view_projection=None, ra_face=None):
    """Fixed principal-view orientations, plus a fixed plane for the depth axis."""
    normal = NORMAL[view_projection or projection]
    face = 0 if negative else 1
    n = Vector((0, 0, 0)); n[(0,2,1)[normal]] = -1 if negative else 1
    up = Vector((0,-1 if negative else 1,0)) if normal == 1 else Vector((0,0,1))
    right = up.cross(n).normalized(); up = n.cross(right)
    rotation = Matrix((right, up, n)).transposed().to_quaternion()
    result = []
    for edge_id, edge in enumerate(science['projections'][projection]['edges']):
        axis = edge['axis']
        others = [a for a in range(3) if a != axis]
        if axis != normal:
            edge_face = ra_face if ra_face is not None and axis == 0 and normal == 1 else face
            if edge['sides'][others.index(normal)] != edge_face:
                continue
            other = next(a for a in others if a != normal)
            outward = Vector((0,0,0)); outward[(0,2,1)[other]] = 1 if edge['sides'][others.index(other)] else -1
            rot = rotation
            horizontal = abs(outward.dot(right)) > .5
            align = ('LEFT' if outward.dot(right) > 0 else 'RIGHT') if horizontal else 'CENTER'
            vertical = 'CENTER' if horizontal else ('BOTTOM' if outward.dot(up) > 0 else 'TOP')
        else:
            if edge['sides'] != [0, 0]:
                continue
            # Depth labels lie in a plane containing depth and the first other axis.
            text_right = Vector((0,0,0)); text_right[(0,2,1)[others[0]]] = 1
            text_up = Vector((0,0,0)); text_up[(0,2,1)[axis]] = 1
            rot = Matrix((text_right, text_up, text_right.cross(text_up))).transposed().to_quaternion()
            outward = -text_right
            align, vertical = 'RIGHT', 'CENTER'
        upper_right = axis != normal and (outward.dot(right) > .5 or outward.dot(up) > .5)
        major = [t for t in edge['ticks'] if t['major']]
        for tick in major:
            result.append(dict(anchor=tick['anchor'], text=tick['label'], axis=axis,
                               outward=list(outward), rotation=list(rot), align=align, vertical=vertical,
                               title=False, edge_id=edge_id, ra=edge['title'].startswith('RA ['),
                               upper_right=upper_right))
        width = max((len(t['label']) for t in major), default=8)
        # One title per visible coordinate: horizontal below, vertical left.
        if upper_right:
            continue
        title_rotation = rot
        if align != 'CENTER':
            title_rotation = rot @ Quaternion((0,0,1), -math.pi/2 if align == 'LEFT' else math.pi/2)
        result.append(dict(anchor=[(a+b)/2 for a,b in zip(edge['start'],edge['end'])],
                           text=edge['title'], axis=axis, outward=list(outward), rotation=list(rot),
                           align='CENTER', vertical='CENTER', title=True, label_width=width,
                           side_title=align!='CENTER', edge_id=edge_id))
        result[-1]['rotation'] = list(title_rotation)
    return result


def line_segments(science, projection, stretch, ra_face=None):
    extent = science['shape'][::-1]
    length = max(extent[:2])*.015
    lines = {'box': [], 'ticks': [], 'spectral_ticks': []}
    for edge in science['projections'][projection]['edges']:
        start, end = world(edge['start']), world(edge['end'])
        start.y *= stretch; end.y *= stretch
        lines['box'].append((start, end))
        others = [a for a in range(3) if a != edge['axis']]
        if ra_face is not None and edge['axis'] == 0 and edge['sides'][others.index(1)] != ra_face:
            continue
        for tick in edge['ticks']:
            anchor = world(tick['anchor']); anchor.y *= stretch
            for other, side in zip(others, edge['sides']):
                direction = Vector((0,0,0)); direction[(0,2,1)[other]] = (1 if side else -1)
                size = length if tick['major'] else length*.5
                key = 'spectral_ticks' if edge['axis'] == 2 else 'ticks'
                lines[key].append((anchor, anchor+size*direction))
    return lines


def write_lines(curve, segments):
    # Allocate only on construction/projection changes; stretch reuses every spline.
    if len(curve.splines) != len(segments):
        curve.splines.clear()
        for _ in segments:
            spline = curve.splines.new('POLY'); spline.points.add(1)
    for spline, pair in zip(curve.splines, segments):
        for point, value in zip(spline.points, pair):
            point.co = (*value, 1)
    curve.update_tag()


def create(scene, science, fixed_xy=False):
    token = uuid.uuid4().hex
    coll = bpy.data.collections.new('FRELLED Axes')
    coll['frelled_axes_owner'] = token
    scene.collection.children.link(coll)
    mat = bpy.data.materials.new('FRELLED Axes white')
    mat['frelled_axes_owner'] = token
    mat.diffuse_color = (1,1,1,1); mat.use_nodes = True
    mat.node_tree.nodes.clear()
    emission = mat.node_tree.nodes.new('ShaderNodeEmission'); emission.inputs['Color'].default_value = (1,1,1,1)
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
    try:
        for name in ('box', 'ticks', 'spectral_ticks'):
            curve = bpy.data.curves.new('Axes '+name, 'CURVE')
            curve.dimensions = '3D'; curve.resolution_u = 1
            curve.bevel_depth = max(science['shape'][1:])*.0012
            curve.bevel_resolution = 0; curve.resolution_u = 1
            ob = bpy.data.objects.new('Axes '+name, curve)
            ob['axes_part'] = name; coll.objects.link(ob); curve.materials.append(mat)
        count = len(layout(science, 'XY', True, 'XY')) if fixed_xy else max(len(layout(science,p,side,view)) for p in NORMAL for view in NORMAL for side in (False, True))
        for index in range(count):
            curve = bpy.data.curves.new('Axes label', 'FONT')
            ob = bpy.data.objects.new(f'Axes label {index:03}', curve)
            ob['axes_label'] = index; coll.objects.link(ob); curve.materials.append(mat)
        for ob in coll.objects: ob.hide_select = not fixed_xy
        from . import figures
        figures.text_font(scene, coll.objects)
        if not fixed_xy:
            figures.main_axes(scene, coll)
        for layer in scene.view_layers:layer.update()
        return coll
    except Exception:
        dispose(coll)
        raise


def commit(scene, science, preserve_layout=False):
    """Stage complete geometry before replacing the last successfully drawn model."""
    old = collection(scene)
    saved = {k: scene.get(k) for k in ('frelled_axes_token','frelled_axes_model','frelled_axes_layout')}
    old_signature = _signatures.get(scene.as_pointer())
    selection = []
    if old:
        for layer in scene.view_layers:
            for ob in old.objects:
                if ob.name in layer.objects and (ob.select_get(view_layer=layer) or layer.objects.active == ob):
                    selection.append((layer, ob.get('axes_part'), ob.get('axes_label'),
                                      ob.select_get(view_layer=layer), layer.objects.active == ob))
    coll = create(scene, science)
    token = coll['frelled_axes_owner']
    coll['frelled_selection_default'] = True
    try:
        scene['frelled_axes_token'] = token
        scene['frelled_axes_model'] = json.dumps(science, allow_nan=False)
        _models[token] = science
        if old is None:
            scene['frelled_axes_layout'] = json.dumps(['XY', True, 'XY', True])
        update(scene, force=True, reorient=old is not None and not preserve_layout)
    except Exception:
        for key,value in saved.items():
            if value is None:
                if key in scene:del scene[key]
            else:scene[key] = value
        dispose(coll)
        if old_signature is None:_signatures.pop(scene.as_pointer(), None)
        else:_signatures[scene.as_pointer()] = old_signature
        raise
    dispose(old)
    for layer, part, label_index, selected, active in selection:
        replacement = next((ob for ob in coll.objects if
            (part is not None and ob.get('axes_part') == part) or
            (label_index is not None and ob.get('axes_label') == label_index)), coll.objects[0])
        replacement.select_set(selected, view_layer=layer)
        if active:layer.objects.active = replacement


def update(scene, force=False, projection=None, negative=None, view_projection=None, view_negative=None, reorient=False):
    science = model(scene)
    if science is None:
        return
    coll = collection(scene)
    if coll is None:
        return
    if not coll.get('frelled_selection_default'):
        for ob in coll.objects:
            ob.hide_select = True
            for layer in scene.view_layers:
                if ob.name in layer.objects: ob.select_set(False, view_layer=layer)
        coll['frelled_selection_default'] = True
    p = scene.frelled_analysis
    projection = projection or scene.get('frelled_projection', 'XY')
    negative = bool(scene.get('frelled_negative', False)) if negative is None else negative
    if view_projection is None:
        view_projection, view_negative = _views.get(scene.as_pointer(), (projection, negative))
    if view_negative is None:view_negative = negative
    from . import modes
    mode = modes.current(scene)
    if reorient or 'frelled_axes_layout' not in scene:
        available = (modes.manifest(scene)['projections']
                     if scene.get('frelled_dataset') and scene.frelled.show_fits else NORMAL)
        projection = view_projection if view_projection in available else next(iter(available))
        negative = view_negative
        scene['frelled_axes_layout'] = json.dumps([projection, negative, view_projection, view_negative])
    projection, negative, view_projection, view_negative = json.loads(scene['frelled_axes_layout'])
    ra_face = None
    if mode == '2D' and projection == 'XZ':
        # Slice locations are zero based; choose the closest cube boundary.
        index = scene.frame_current - 1
        if scene.get('frelled_dataset') and 'XZ' in modes.manifest(scene)['indices']:
            # Orbit can switch the displayed projection and its timeline. Keep
            # using the remembered declination slice, not that other timeline.
            if scene.get('frelled_projection') != 'XZ':
                index = modes.frame_for(scene, 'XZ') - 1
            indices = modes.manifest(scene)['indices']['XZ']
            index = indices[max(0, min(index, len(indices)-1))]
        elif scene.get('frelled_dataset'):
            # A retained XZ axes layout can outlive the loaded XZ projection.
            index = (science['shape'][1] - 1) // 2
        ra_face = int(index > science['shape'][1] / 2)
    stretch = float(scene.frelled.spectral_stretch)
    size = float(p.label_size)
    if not math.isfinite(stretch) or stretch < 0 or not math.isfinite(size):
        return
    signature = (coll.name, projection, negative, stretch, size, p.hide, view_projection, view_negative, p.line_width, mode, ra_face)
    previous = _signatures.get(scene.as_pointer())
    if not force and previous == signature:
        sync_wholecube_selection(scene)
        return
    draw_collection(scene, coll, science, stretch, size, p.hide, projection, view_negative,
                    view_projection, ra_face, line_width=p.line_width/.1,
                    geometry_changed=(force or previous is None or previous[:4] != signature[:4] or
                    previous[-3:] != signature[-3:]))
    _signatures[scene.as_pointer()] = signature
    sync_wholecube_selection(scene, geometry_changed=True)


def draw_collection(scene, coll, science, stretch, size, hide, projection='XY',
                    view_negative=True, view_projection='XY', ra_face=None,
                    line_width=1., geometry_changed=True, title_size=1.,
                    title_gap=1., bottom_left=False):
    """Shared renderer. Region maps supply independent visibility and layout."""
    if geometry_changed:
        segments = line_segments(science, projection, stretch, ra_face)
        for ob in coll.objects:
            if 'axes_part' in ob:
                ob.data.bevel_depth = max(science['shape'][1:])*.0012*line_width
                write_lines(ob.data, segments[ob['axes_part']])
    entries = layout(science, projection, view_negative, view_projection, ra_face)
    # Older region snapshots allocated only the labels needed by XY. Other
    # projections can need more labels, so grow their pool without replacing it.
    if coll.get('frelled_region_axes'):
        pool = sorted((ob for ob in coll.objects if 'axes_label' in ob), key=lambda ob: ob['axes_label'])
        for index in range(len(pool), len(entries)):
            ob = pool[0].copy()
            ob.data = pool[0].data.copy()
            ob['axes_label'] = index
            coll.objects.link(ob)
    from . import renzogram_legend, isosurface_legend, map_legend
    replace_right = component_visibility.group_visible(scene, 'maps') and ((renzogram_legend.replaces(scene, coll.get('frelled_mapping_region')) or
                      isosurface_legend.replaces(scene, coll.get('frelled_mapping_region')) or
                      map_legend.replaces(scene, coll.get('frelled_mapping_region')))
                     if coll.get('frelled_region_axes') else
                     coll == collection(scene) and (renzogram_legend.any_visible(scene) or
                                                    isosurface_legend.any_visible(scene) or
                                                    map_legend.any_visible(scene)))
    base = max(science['shape'][1:])*.024
    labels = []
    for ob in coll.objects:
        hidden = hide
        if 'axes_label' in ob:
            index = ob['axes_label']
            hidden |= index >= len(entries)
            if index < len(entries):
                item = entries[index]
                # The colour bar is fixed for XY/front, independently of view.
                hidden |= bool(replace_right and item['axis']==1 and item['outward'][0]>.5)
                hidden |= stretch == 0 and item['axis'] == 2
                hidden |= bool(bottom_left and not item['title'] and item['upper_right'])
                body = item['text']
                if ob.data.body != body:ob.data.body = body
                ob.data.align_x, ob.data.align_y = item['align'], item['vertical']
                ob.data.size = base*size*(.9*title_size if item['title'] else 1)
                ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = item['rotation']
                labels.append((ob, item))
        elif ob.get('axes_part') == 'spectral_ticks':
            hidden |= stretch == 0
        for layer in scene.view_layers:
            if ob.name in layer.objects and ob.hide_get(view_layer=layer) != component_visibility.local_hidden(ob, hidden):
                ob.hide_set(component_visibility.local_hidden(ob, hidden), view_layer=layer)
        component_visibility.render_visibility(scene, ob, hidden)
    place_labels(scene, labels, max(science['shape'][1:])*.015, stretch, title_gap)


def text_offsets(ob):
    """Measured font bounds relative to the object origin, in world orientation."""
    return [ob.rotation_quaternion @ Vector(tuple(c*s for c, s in zip(corner, ob.scale)))
            for corner in ob.bound_box]


def place_labels(scene, labels, tick_length, stretch, title_gap=1.):
    # Font bounds become available after Blender evaluates body, size and alignment.
    for layer in scene.view_layers: layer.update()
    groups = {}
    for ob, item in labels:
        if not item['title']:
            groups.setdefault(item['edge_id'], []).append((ob, item))
    ra_runs = []
    for run in groups.values():
        ob, item = run[0]
        # RA is world X. Only rotate runs whose text currently follows that axis.
        if not item['ra'] or item['axis'] != 0 or abs((ob.rotation_quaternion @ Vector((1,0,0))).x) < .5:
            continue
        ra_runs.append(run)
    rotated = False
    if ra_runs:
        # Measure a zero with the actual label font and size. Restore its body
        # before measuring the intervals along both RA edges.
        probe = ra_runs[0][0][0]
        body = probe.data.body
        try:
            probe.data.body = '0'
            for layer in scene.view_layers: layer.update()
            offsets = text_offsets(probe)
            zero_width = max(v.x for v in offsets)-min(v.x for v in offsets)
        finally:
            probe.data.body = body
            for layer in scene.view_layers: layer.update()
    for run in ra_runs:
        intervals = sorted((world(i['anchor']).x + min(v.x for v in text_offsets(o)),
                            world(i['anchor']).x + max(v.x for v in text_offsets(o))) for o, i in run)
        if any(right[0]-left[1] < zero_width for left, right in zip(intervals, intervals[1:])):
            rotated = True
            break
    if rotated:
        for run in ra_runs:
            for ob, item in run:
                ob.rotation_quaternion = Quaternion(item['rotation']) @ Quaternion((0,0,1), math.pi/2)
                ob.data.align_x = ob.data.align_y = 'CENTER'
        for layer in scene.view_layers: layer.update()
    extents = {}
    for ob, item in labels:
        if item['title']: continue
        outward = Vector(item['outward'])
        bounds = [v.dot(outward) for v in text_offsets(ob)]
        gap = tick_length*1.5 - min(bounds)
        anchor = world(item['anchor']); anchor.y *= stretch
        ob.location = anchor + outward*gap
        extents[item['edge_id']] = max(extents.get(item['edge_id'], 0), gap+max(bounds))
    for ob, item in labels:
        if not item['title']: continue
        outward = Vector(item['outward'])
        gap = extents.get(item['edge_id'], tick_length) + tick_length*.5*title_gap
        gap -= min(v.dot(outward) for v in text_offsets(ob))
        anchor = world(item['anchor']); anchor.y *= stretch
        ob.location = anchor + outward*gap



def render_view(scene):
    if not scene.camera or not model(scene):return
    direction = scene.camera.matrix_world.to_quaternion() @ Vector((0,0,1))
    from . import geometry
    projection = geometry.choose_projection(direction)
    update(scene, view_projection=projection, view_negative=direction[geometry.AXES[projection]] < 0)


def set_view(scene, direction):
    """Remember view direction without repositioning the drawn axes."""
    from . import geometry
    previous = _views.get(scene.as_pointer())
    projection = geometry.choose_projection(direction, previous[0] if previous else None)
    _views[scene.as_pointer()] = (projection, direction[geometry.AXES[projection]] < 0)


def capture_view(scene):
    """Sample the viewport on explicit Redraw/Load, including axes-only scenes."""
    areas = [a for w in bpy.context.window_manager.windows if w.scene == scene
             for a in w.screen.areas if a.type == 'VIEW_3D']
    if areas:
        area = bpy.context.area if bpy.context.area in areas else max(areas, key=lambda a:a.width*a.height)
        direction = area.spaces.active.region_3d.view_rotation @ Vector((0,0,1))
        from . import geometry
        projection = geometry.choose_projection(direction)
        _views[scene.as_pointer()] = (projection, direction[geometry.AXES[projection]] < 0)


def clear():
    _models.clear(); _signatures.clear(); _views.clear(); _wholecube_matches.clear()
    _captures.clear()
