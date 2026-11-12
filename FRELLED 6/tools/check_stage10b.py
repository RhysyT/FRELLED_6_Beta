"""Bounded Stage 10b axes, warning, map-motion and panel-control checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
from contextlib import redirect_stderr
from io import StringIO
import json, math, sys, warnings
from types import SimpleNamespace
import bpy
import numpy as np
from mathutils import Vector
from astropy.io import fits
from astropy.wcs import FITSFixedWarning
from astropy.io.fits.verify import VerifyWarning

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('stage10b')
OUT.mkdir(parents=True, exist_ok=True)
import viewer
from viewer import (axes, analysis, coordinates, fits_data, fits_warnings, maps,
                    map_layers, regions, operations, ui_style, jobs, modes,
                    surveys, query_import, catalogue_queries, spectrum_ui, navigation, diagnostics)
viewer.register();check_setup_project()
s = bpy.context.scene
s['frelled_viewer'] = True
for ob in list(s.objects): bpy.data.objects.remove(ob, do_unlink=True)
report = {}
def check(name, condition):
    assert condition, name
    report[name] = True

h = fits.Header()
for i, (ctype, unit, value, delta) in enumerate(zip(
        ('RA---TAN', 'DEC--TAN', 'FELO-HEL'), ('deg', 'deg', 'm/s'),
        (23.5085, 30.5, 100000.), (-.0001, .0002, 1000.)), 1):
    h[f'CTYPE{i}'] = ctype; h[f'CUNIT{i}'] = unit
    h[f'CRVAL{i}'] = value; h[f'CDELT{i}'] = delta; h[f'CRPIX{i}'] = 1.
h['RESTFRQ'] = 1420405750.; h['DATE-OBS'] = '2000-01-01T12:00:00'
h['BLANK'] = -999
path = OUT/'small-ra.fits'
fits.PrimaryHDU(np.arange(8*20*20, dtype=np.float32).reshape(8,20,20), h).writeto(path, overwrite=True)
console = StringIO()
check('diagnostic_warning_hook_active', warnings.showwarning is diagnostics.showwarning)
with warnings.catch_warnings(), redirect_stderr(console):
    warnings.simplefilter('always'); fits_warnings.suppress_repairs()
    fits_data.select_cube(path)
    quiet_diagnostic = diagnostics.last_message
    science = coordinates.build_model(str(path), '1420.40575 MHz', 'DEFAULT', 'NATIVE')
    wcs_diagnostic = diagnostics.last_message
    warnings.warn('retain an unrelated diagnostic', RuntimeWarning)
check('routine_warnings_suppressed_other_warning_retained',
      'RuntimeWarning: retain an unrelated diagnostic' in console.getvalue()
      and 'FITSFixedWarning' not in console.getvalue() and "Invalid 'BLANK' keyword" not in console.getvalue())
check('quiet_repair_retained_in_diagnostics', "Invalid 'BLANK' keyword" in quiet_diagnostic)
check('quiet_wcs_repair_retained_in_diagnostics', 'FITSFixedWarning' in wcs_diagnostic)
check('repairs_not_reprinted_as_axes_notices', not any('made the change' in w for w in science['warnings']))
verbose_console = StringIO()
controls = bpy.context.window_manager.frelled_blender
previous_verbose = controls.verbose
try:
    controls.verbose = True
    with redirect_stderr(verbose_console):
        verbose_science = coordinates.build_model(str(path), '1420.40575 MHz', 'DEFAULT', 'NATIVE')
finally:
    controls.verbose = previous_verbose
check('verbose_prints_new_wcs_repairs', 'FITSFixedWarning' in verbose_console.getvalue()
      and 'made the change' in verbose_console.getvalue())
check('verbose_repairs_not_duplicated_as_axes_notices',
      not any('made the change' in w for w in verbose_science['warnings']))
for seconds in (.001, .01, .1, .2, .5):
    step = coordinates.nice_step(seconds*5*15/3600, True, True)
    check('ra_step_'+str(seconds), math.isclose(step*3600/15, seconds))
check('ra_tenth_precision', coordinates.label(23.50875, .1*15/3600, True, True) == '01:34:02.1')
check('ra_seconds_precision', coordinates.label(23.508333333333, 15/3600, True, True) == '01:34:02.0')
s.frelled_analysis.filepath = str(path)
axes.commit(s, science)
coll = axes.collection(s)
def draw(size, projection='XY'):
    axes.draw_collection(s, coll, science, 1., size, False, projection, True, projection)
    bpy.context.view_layer.update()
    entries = axes.layout(science, projection, True, projection)
    pairs = [(ob, entries[ob['axes_label']]) for ob in coll.objects
             if 'axes_label' in ob and ob['axes_label'] < len(entries)]
    for ob, item in pairs:
        if item['title']: continue
        anchor = axes.world(item['anchor']); out = Vector(item['outward'])
        near = min((ob.location-anchor+offset).dot(out) for offset in axes.text_offsets(ob))
        assert math.isclose(near, 20*.015*1.5, abs_tol=2e-5), (item, near)
    return pairs
small = draw(.25)
check('small_ra_horizontal', all(abs((o.rotation_quaternion @ Vector((1,0,0))).x) > .99
       for o,i in small if i['axis'] == 0 and not i['title']))
large = draw(3.)
check('large_ra_vertical', all(abs((o.rotation_quaternion @ Vector((1,0,0))).z) > .99
       for o,i in large if i['axis'] == 0 and not i['title']))
draw(.25)
check('shrinking_restores_horizontal', all(abs((o.rotation_quaternion @ Vector((1,0,0))).x) > .99
       for o,i in small if i['axis'] == 0 and not i['title']))
for projection in axes.NORMAL: draw(1., projection)
check('half_tick_gap_all_projections', True)
# A displayed cube exported only in XY must not constrain hidden-FITS axes.
s['frelled_dataset'] = 'stage10b-display'
s['frelled_manifest'] = json.dumps({'projections': {'XY': []}})
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
s.frelled.show_fits = False
with bpy.context.temp_override(area=area, region=region):
    bpy.ops.view3d.view_axis(type='TOP')
    check('redraw_operator_hidden_fits', bpy.ops.frelled.redraw_axes() == {'FINISHED'})
check('hidden_fits_axes_use_current_view', json.loads(s['frelled_axes_layout'])[0] == 'XZ')
del s['frelled_dataset']; del s['frelled_manifest']

owner = regions.create(bpy.context, 'Stage10b_001', 'CUBOID', (10,4,10), np.diag((20,8,20)))
owner.select_set(True); bpy.context.view_layer.objects.active = owner
s.frelled_mapping.product = 'FLUX'
props = s.frelled_mapping.flux
props.minimum = 0.; props.maximum = 1000000.
maps.generate(bpy.context, 'FLUX')
ob = maps.objects(s)[0]
check('map_initial_rear_depth', math.isclose(ob.location.y, ob['frelled_map_depth']))
for key in ('PEAK', 'MOMENT1'):
    p = getattr(s.frelled_mapping, key.lower())
    p.minimum = 0.; p.maximum = 1000000.
    maps.generate(bpy.context, key)
check('new_products_have_distinct_initial_depths', len({round(o.location.y, 5) for o in maps.objects(s)}) == 3)
check('new_products_do_not_move_previous_map', math.isclose(ob.location.y, ob['frelled_map_depth']))
ob.location = (3., 12., 5.)
for _ in range(5): maps.update(s); surveys.update(s)
check('map_motion_survives_timer_updates', tuple(ob.location) == (3.,12.,5.))
s.frelled.spectral_stretch = 2.
check('map_chosen_depth_stretches', tuple(ob.location) == (3.,24.,5.))
s.frelled.spectral_stretch = 0.
s.frelled.spectral_stretch = 1.
check('map_zero_stretch_roundtrip', tuple(ob.location) == (3.,12.,5.))
del ob['frelled_map_stretch']; ob.location.y = 17.
map_layers.adopt_saved(s)
check('saved_map_position_preserved', ob.location.y == 17.)
for key in ('FLUX', 'PEAK', 'MOMENT1'): maps.action(bpy.context, 'DELETE', key)

# Each asynchronous operation must disable every FRELLED panel's widgets.
for module, field in ((jobs,'active'), (modes,'active_build'), (surveys,'active'),
        (query_import,'active'), (catalogue_queries,'active'), (spectrum_ui,'active'), (navigation,'_lookup')):
    original = getattr(module, field)
    setattr(module, field, {'stage10b': True})
    check('busy_'+module.__name__, operations.busy())
    setattr(module, field, original)
check('idle_restored', not operations.busy())
class Layout:
    def __init__(self, parent=None): self.parent = parent; self.enabled = True
    def row(self, **kwargs): return Layout(self)
    def prop(self, *args, **kwargs): return self.enabled
    def label(self, **kwargs): return self.enabled
    emboss = 'NORMAL'
    def operator(self, *args, **kwargs): return self.enabled
native = Layout(); gated = ui_style.Layout(native, busy=True)
check('busy_property_disabled', gated.prop(None,'test') is False)
check('busy_operator_disabled', gated.operator('frelled.redraw_axes',text='Redraw') is False)
check('busy_progress_readable', gated.label(text='Working…') is True)
check('busy_cancel_available', gated.operator('frelled.spectrum_cancel',text='Cancel') is True)
check('busy_import_cancel_available', gated.operator('frelled.query_placeholder',text='Cancel import') is True)
check('busy_catalogue_cancel_available', gated.operator('frelled.catalogue_action',text='Cancel catalogue job') is True)
@operations.blocking('Fixture operation', context_index=0)
def blocking_check(context):
    check('blocking_busy_inside', operations.busy() and operations.message == 'Fixture operation')
    raise ValueError('Fixture failure')
try: blocking_check(bpy.context)
except ValueError: pass
check('blocking_failure_restores_controls', not operations.busy() and not operations.message)
s.frelled_analysis.label_size = .7
check_save(filepath=str(OUT/'review.blend'))
viewer.unregister()
check('draw_wrappers_removed', not ui_style._draws)
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print('STAGE10B:', len(report), 'checks passed')
