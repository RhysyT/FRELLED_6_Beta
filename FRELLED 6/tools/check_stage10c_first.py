"""Bounded Blender checks for axes width, Auto navigation and help lifecycle."""
from pathlib import Path
import sys, json
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/stage10c/first-2026-10-13'
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import analysis, axes, navigation as nav, modes, panel_help, catalogue_help
viewer.register()
s = bpy.context.scene
s['frelled_viewer'] = True
s.frelled.filepath = str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
s.frelled.spectral_stretch = 3.75
a, p = s.frelled_analysis, s.frelled_navigation
report = {}

def check(name, value):
    assert value, name
    report[name] = True

def close(name, actual, expected, atol=1e-4):
    check(name, np.allclose(actual, expected, rtol=0, atol=atol))

def readout(name):
    pixel = nav.cursor_pixels(s)
    expected = nav.source(s).evaluate([pixel])[0]
    close(name+'_pixels', p.pixels, pixel)
    close(name+'_world', [p.longitude, p.latitude, p.spectral], expected, .05)
    scale = 15 if p.sky == 'ICRS' else 1
    lon = (p.lon_major+p.lon_minute/60+p.lon_second/3600)*scale
    lat = (p.lat_major+p.lat_minute/60+p.lat_second/3600)*(-1 if p.lat_negative else 1)
    close(name+'_triplets', [lon,lat], expected[:2])

check('auto_defaults_off', not p.auto)
for proj in ('XY','XZ','ZY'):
    s['frelled_projection'] = proj
    p.pixels = (150,135,40)
    close('manual_pixel_moves_'+proj, nav.cursor_pixels(s), p.pixels)
    nav.where(s)
    before = tuple(p.pixels)
    s.cursor.location.x += 5
    nav.sync_cursor(s)
    check('manual_cursor_readout_unchanged_'+proj, tuple(p.pixels) == before)
    old_cursor = tuple(s.cursor.location)
    p.longitude += .001
    p.lon_second += .1
    p.spectral += .01
    check('manual_world_does_not_move_'+proj, tuple(s.cursor.location) == old_cursor)
    nav.where(s)
    nav.take(s)
    close('manual_roundtrip_'+proj, s.cursor.location, old_cursor, .002)

p.auto = True
readout('enable_auto')
for proj in ('XY','XZ','ZY'):
    s['frelled_projection'] = proj
    s.cursor.location = nav.to_world(s, [150,135,40])
    nav.sync_cursor(s)
    readout('cursor_'+proj)
    p.pixels = (149,134,39)
    readout('pixel_edit_'+proj)

for sky in ('ICRS','GALACTIC'):
    p.sky = sky
    p.pixels = (150,135,40)
    for field, delta in [('longitude',.001), ('latitude',.001), ('spectral',.05),
                         ('lon_second',.1), ('lat_second',.1)]:
        old = np.array(s.cursor.location)
        if field.endswith('second') and getattr(p,field)>59: delta = -delta
        target = getattr(p,field)+delta
        setattr(p,field,target)
        check('edit_moves_'+sky+'_'+field, np.linalg.norm(np.array(s.cursor.location)-old)>1e-6)
        close('edit_value_'+sky+'_'+field, getattr(p,field), target, .03 if field.endswith('second') else .002)
        readout('edit_readout_'+sky+'_'+field)
    old = tuple(s.cursor.location)
    p.sky = 'GALACTIC' if sky == 'ICRS' else 'ICRS'
    close('frame_switch_keeps_cursor_'+sky, s.cursor.location, old)
    readout('frame_switch_'+sky)

p.sky = 'ICRS'
nav.centre(s); readout('centre_auto')
nav.apply_lookup(s, dict(ra=23.4620690622, dec=30.660175112, redshift=None, provider='fixture'))
readout('lookup_auto')
for convention in ('DEFAULT','VELO','FELO','FREQ','REDSHIFT','PIXELS'):
    old = tuple(s.cursor.location)
    a.convention = convention
    close('scheme_keeps_cursor_'+convention, s.cursor.location, old)
    readout('scheme_'+convention)

p.auto = False
before = (p.longitude,p.latitude,p.spectral,tuple(p.pixels))
s.cursor.location.x += 3
nav.sync_cursor(s)
check('disable_restores_manual', before == (p.longitude,p.latitude,p.spectral,tuple(p.pixels)))

a.convention = 'DEFAULT'
check('axes_redraw', analysis.redraw(s))
coll = axes.collection(s)
lines = [o for o in coll.objects if 'axes_part' in o]
before = [o.data.bevel_depth for o in lines]
segments = [[tuple(pt.co) for spl in o.data.splines for pt in spl.points] for o in lines]
a.line_width = .25
close('main_width_live', [o.data.bevel_depth for o in lines], np.array(before)*2.5)
check('width_keeps_tick_geometry', segments == [[tuple(pt.co) for spl in o.data.splines for pt in spl.points] for o in lines])
check('width_survives_redraw', analysis.redraw(s))
close('redrawn_width', [o.data.bevel_depth for o in axes.collection(s).objects if 'axes_part' in o], np.array(before)*2.5)
from viewer import region_axes
science = axes.model(s)
region_coll = axes.create(s, science, fixed_xy=True)
axes.draw_collection(s, region_coll, science, s.frelled.spectral_stretch, 1, False, line_width=3)
region_widths = [o.data.bevel_depth for o in region_coll.objects if 'axes_part' in o]
a.line_width = .05
close('main_width_independent', [o.data.bevel_depth for o in lines], np.array(before)*.5)
close('region_width_independent', [o.data.bevel_depth for o in region_coll.objects if 'axes_part' in o], region_widths)

for page, (title, filename) in panel_help.PAGES.items():
    check('help_registered_'+page, getattr(bpy.types, 'FRELLED_PT_help_'+page).is_registered)
    blocks = catalogue_help.read_section(filename)
    check('help_grouped_'+page, sum(kind == 'heading' for kind,text in blocks) >= 2)
    check('help_placeholder_'+page, any('PLACEHOLDER' in text for kind,text in blocks))
check('advanced_help_pages_unchanged', set(catalogue_help.PAGES) == {'GLOBAL','CATALOGUE','CONDITIONS','RESULTS'})

p.auto = True
a.line_width = .25
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'settings.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'settings.blend'))
s = bpy.context.scene
check('saved_auto', s.frelled_navigation.auto)
close('saved_width', s.frelled_analysis.line_width, .25)
nav.sync_cursor(s)
viewer.unregister()
check('help_unregistered', all(not cls.is_registered for cls in panel_help.CLASSES))
check('cursor_cache_cleared', not nav._cursor_states)
viewer.register()
check('help_reregistered', all(cls.is_registered for cls in panel_help.CLASSES))
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print(f'Stage10c first set: {len(report)} assertions passed')
