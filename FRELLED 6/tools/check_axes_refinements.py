"""M33-only checks for Stage 5 label, explicit-layout and cache refinements."""
from pathlib import Path
import sys, json, time
from types import SimpleNamespace
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/axes-refinements-followup'
OUT.mkdir(parents=True, exist_ok=True)
import viewer
from viewer import analysis, axes, coordinates, jobs, ui, modes
viewer.register()
s = bpy.context.scene
s['frelled_viewer'] = True
p, a = s.frelled, s.frelled_analysis
p.filepath = str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
p.spectral_stretch = 3.75
for kind in ('export', 'import'):
    for projection in axes.NORMAL:
        setattr(p, kind+'_'+projection.lower(), False)
area = next(ar for ar in bpy.context.screen.areas if ar.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
def view(name):
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.view3d.view_axis(type=name)
def snapshot():
    return [(o.name, tuple(o.location), tuple(o.rotation_quaternion), o.hide_render,
             o.data.body if o.type == 'FONT' else
             [tuple(pt.co) for sp in o.data.splines for pt in sp.points])
            for o in axes.collection(s).objects]
report = {}
def check(name, condition):
    assert condition, name
    report[name] = True
view('FRONT')
# Axes-only loading must not depend on image transfer limits.
p.data_min = p.data_max
# Exercise the actual panel draw: the backend-only check missed its disabled row.
buttons = []
class Layout:
    def __init__(self, parent=None): self.parent, self.enabled = parent, True
    def row(self, **kwargs): return Layout(self)
    split = column = row
    def label(self, **kwargs): pass
    def prop(self, *args, **kwargs): pass
    def separator(self, **kwargs): pass
    def operator(self, name, **kwargs):
        button = SimpleNamespace()
        buttons.append((kwargs.get('text'), self, button))
        return button
    def active(self): return self.enabled and (self.parent is None or self.parent.active())
with bpy.context.temp_override(area=area, region=region):
    ui.FRELLED_PT_main.draw(SimpleNamespace(layout=Layout()), bpy.context)
check('load_button_enabled_without_projections', next(row for text,row,button in buttons if text == 'Load data').active())
check('load_operator_axes_only', bpy.ops.frelled.job(operation='export') == {'FINISHED'})
science = axes.model(s)
check('axes_only_load_no_worker_or_dataset', science is not None and jobs.active is None and not s.get('frelled_dataset'))
check('titles', science['titles'] == ['RA [J2000]', 'Dec [J2000]', 'Optical velocity [km/s]'])
for edges in (m['edges'] for m in science['projections'].values()):
    for edge in edges:
        if edge['coordinate'] < 2:
            for tick in edge['ticks']:
                if tick['major']:
                    assert tick['label'].count(':') == 2, tick
                    if edge['coordinate'] == 1: assert tick['label'][0] in '+-'
check('colon_labels', True)
entries = axes.layout(science, 'XY', True)
for coordinate, outward in ((0, (0,0,-1)), (1, (-1,0,0))):
    titles = [e for e in entries if e['title'] and e['axis'] == coordinate]
    check('single_title_'+str(coordinate), len(titles) == 1 and tuple(titles[0]['outward']) == outward)
before = snapshot()
a.rest_frequency = '1.5 GHz'
check('pending_does_not_change_axes', snapshot() == before and a.pending)
a.rest_frequency = science['rest']
build, read, layout, lines = coordinates.build_model, coordinates.read_header, axes.layout, axes.write_lines
def forbidden(*args, **kwargs): raise AssertionError('Unexpected scientific or geometry work')
coordinates.build_model = coordinates.read_header = axes.layout = axes.write_lines = forbidden
try:
    start = time.perf_counter()
    for i in range(300):
        direction = Vector(((i%7)-3, (i%11)-5, (i%5)-2)).normalized()
        axes.set_view(s, direction)
        axes.update(s, projection=list(axes.NORMAL)[i%3], negative=bool(i%2))
    report['300_orbit_callbacks_seconds'] = time.perf_counter()-start
    check('3d_orbit_no_writes_or_science', snapshot() == before)
finally:
    axes.layout, axes.write_lines = layout, lines
try:
    resources = [(o.as_pointer(), o.data.as_pointer()) for o in axes.collection(s).objects]
    view('TOP')
    check('cached_orientation_redraw', analysis.redraw(s))
    check('redraw_repositions', snapshot() != before)
    check('redraw_reuses_objects', resources == [(o.as_pointer(), o.data.as_pointer()) for o in axes.collection(s).objects])
    axes.layout = axes.write_lines = forbidden
    try:
        check('unchanged_redraw_no_geometry_work', analysis.redraw(s))
    finally:
        axes.layout, axes.write_lines = layout, lines
    for stretch in (0., .5, 3.75):
        p.spectral_stretch = stretch
        axes.update(s)
    check('stretch_without_science', True)
finally:
    coordinates.build_model, coordinates.read_header = build, read
# Fundamental changes must build again; use a different output convention on M33.
calls = []
def counted(*args, **kwargs):
    calls.append(args)
    return build(*args, **kwargs)
coordinates.build_model = counted
a.convention = 'VELO'
assert analysis.redraw(s)
check('settings_recalculate', len(calls) == 1 and axes.model(s)['titles'][2] == 'Radio velocity [km/s]')
a.convention = 'DEFAULT'
assert analysis.redraw(s)
coordinates.build_model = build
science = axes.model(s)
s['frelled_mode'] = '2D'
s['frelled_projection'] = 'XZ'
view('TOP'); assert analysis.redraw(s)
before = snapshot()
coordinates.build_model = coordinates.read_header = axes.layout = axes.write_lines = forbidden
try:
    for projection, direction in (('XY',(0,-1,0)), ('ZY',(1,0,0)), ('XZ',(0,0,-1))):
        s['frelled_projection'] = projection
        axes.set_view(s, Vector(direction))
        axes.update(s, projection=projection, negative=True)
        check('2d_fixed_orbit_'+projection, snapshot() == before)
finally:
    coordinates.build_model, coordinates.read_header = build, read
    axes.layout, axes.write_lines = layout, lines
for frame, face in ((1,0), (270,1)):
    s.frame_current = frame
    axes.update(s)
    entries = axes.layout(science, 'XZ', False, 'XZ', face)
    check('nearest_RA_labels_'+str(face), all(e['anchor'][1] == face*270 for e in entries if e['axis'] == 0))
    segments = axes.line_segments(science, 'XZ', 3.75, face)
    expected = sum(len(e['ticks'])*2 for e in science['projections']['XZ']['edges']
                   if e['axis'] != 2 and (e['axis'] != 0 or e['sides'][0] == face))
    check('nearest_RA_ticks_'+str(face), len(segments['ticks']) == expected)
    check('nearest_RA_applied_'+str(face), axes._signatures[s.as_pointer()][-1] == face)
# M33 sparse declination indices: changing to another projection's timeline
# must not masquerade as changing the remembered declination plane.
s['frelled_dataset'] = 'axes-followup-metadata'
modes._manifests[s['frelled_dataset']] = dict(indices={'XZ':[0,269]}, projections={'XZ':['low','high'],'XY':['other']})
s['frelled_slice_frames'] = json.dumps({'XZ':1})
s['frelled_projection'] = 'XZ'; s.frame_current = 1; axes.update(s)
before = snapshot()
s['frelled_projection'] = 'XY'; s.frame_current = 270; axes.update(s)
check('other_projection_timeline_keeps_RA_boundary', snapshot() == before)
s['frelled_projection'] = 'XZ'; s.frame_current = 2; axes.update(s)
check('sparse_original_declination_index', axes._signatures[s.as_pointer()][-1] == 1 and snapshot() != before)
modes._manifests.pop(s['frelled_dataset']); del s['frelled_dataset']; del s['frelled_slice_frames']
view('FRONT'); assert analysis.redraw(s)
check('2d_explicit_redraw_reorients', json.loads(s['frelled_axes_layout'])[2] == 'XY')
a.convention = 'PIXELS'; assert analysis.redraw(s)
check('pixel_titles', axes.model(s)['titles'] == ['X [pixels]', 'Y [pixels]', 'Z [pixels]'])
a.convention = 'DEFAULT'; assert analysis.redraw(s)
# Save/cache reload preserves the fixed 3D layout without needing the FITS again.
s['frelled_mode'] = '3D'
view('FRONT'); assert analysis.redraw(s)
before = snapshot()
axes.clear(); axes.update(s)
check('cached_saved_layout_restored', snapshot() == before)
# Render front and both XZ boundary choices for visual review.
if '--checks-only' in sys.argv:
    (OUT/'checks.json').write_text(json.dumps(report, indent=2))
    print('AXES REFINEMENTS PASSED', json.dumps(report))
    raise SystemExit(0)
for ob in list(s.objects):
    if ob not in list(axes.collection(s).objects): bpy.data.objects.remove(ob, do_unlink=True)
camdata = bpy.data.cameras.new('Review camera')
cam = bpy.data.objects.new('Review camera', camdata); s.collection.objects.link(cam); s.camera = cam
camdata.type = 'ORTHO'; camdata.clip_end = 10000
s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = 8
s.render.resolution_x = 1100; s.render.resolution_y = 900; s.render.resolution_percentage = 100
s.world.color = (0,0,0); s.world.use_nodes = True
s.world.node_tree.nodes.get('Background').inputs[0].default_value = (0,0,0,1)
s.view_settings.view_transform = 'Standard'
for name, native, mode, frame in (('front','FRONT','3D',1), ('xz-low','TOP','2D',1), ('xz-high','TOP','2D',270)):
    if '--high-only' in sys.argv and name != 'xz-high': continue
    s['frelled_mode'] = mode; s['frelled_projection'] = 'XY' if native == 'FRONT' else 'XZ'
    s.frame_set(frame); view(native); assert analysis.redraw(s)
    rotation = area.spaces.active.region_3d.view_rotation
    centre = Vector((150,150,135))
    cam.location = centre + (rotation @ Vector((0,0,1000)))
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = rotation
    bpy.context.view_layer.update()
    inverse = cam.matrix_world.inverted()
    points = [inverse @ (o.matrix_world @ Vector(c)) for o in axes.collection(s).objects if not o.hide_render for c in o.bound_box]
    camdata.ortho_scale = max(max(abs(v.x)*2 for v in points), max(abs(v.y)*2*1100/900 for v in points))*1.1
    bpy.context.view_layer.update()
    (OUT/(name+'-camera.json')).write_text(json.dumps(dict(location=list(cam.location), rotation=list(cam.rotation_quaternion), scale=camdata.ortho_scale)))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'review.blend'))
    s.render.filepath = str(OUT/(name+'.png')); bpy.ops.render.render(write_still=True)
    (OUT/(name+'-objects.json')).write_text(json.dumps(snapshot(), indent=2))
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print('AXES REFINEMENTS PASSED', json.dumps(report))
