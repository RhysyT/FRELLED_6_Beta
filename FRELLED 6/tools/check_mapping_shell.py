"""Bounded shell checks: real RNA/operators/persistence plus conditional layout.

No scientific source or mesh generation is exercised. Run in background Blender.
"""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
OUT = ROOT/'work/viewer-checks/mapping-shell'; OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import mapping as m
viewer.register()
s = bpy.context.scene; s['frelled_viewer'] = True
report = {}


def check(name, value=True):
    assert value, name
    report[name] = True


class Layout:
    """Observe actual panel decisions with Blender RNA properties."""
    def __init__(self, props): self.props = props
    def row(self, **kw): return self
    column = grid_flow = split = row
    def prop(self, obj, name, **kw):
        getattr(obj, name)
        self.props.append(name)
    def prop_enum(self, obj, name, value, **kw): self.prop(obj, name, **kw)
    def operator(self, *args, **kw): return SimpleNamespace()
    def label(self, **kw): pass
    def separator(self): pass
    def popover(self, **kw): pass


def draw(key, width=460):
    s.frelled_mapping.product = key
    props = []
    context = SimpleNamespace(scene=s, region=SimpleNamespace(width=width),
        preferences=bpy.context.preferences, selected_objects=bpy.context.selected_objects,
        view_layer=bpy.context.view_layer)
    m.FRELLED_PT_mapping.draw(SimpleNamespace(layout=Layout(props)), context)
    return props


for key in m.SPEC:
    for width in (280, 460):
        props = draw(key, width)
        check(f'draw_{key}_{width}', 'product' in props)
    p = m.current(s)
    p.minimum = .123
    p.display = 'TRANSPARENT'
    props = draw(key)
    check('conditional_opacity_'+key, ('opacity' in props) == (key != 'AXES'))
    p.minimum = 0
    p.display = 'OPAQUE'

props = draw('RENZOGRAM')
check('renzogram_single_level_only', 'level' in props and 'thickness' in props and not set(('minimum','maximum','step','factor','spacing')) & set(props))
p = m.current(s); p.palette = 'SINGLE'
props = draw('RENZOGRAM')
check('renzogram_single_colour', 'colour' in props and 'colour_range' not in props)
draw('FLUX_CONTOURS'); p = m.current(s)
p.colour_by = 'LEVEL'; props = draw('FLUX_CONTOURS')
check('level_colour_hides_spectral_range', 'colour_range' not in props)
p.spacing = 'MULTIPLY'
check('zero_multiplier_start_explained', 'positive Minimum' in m.validation('FLUX_CONTOURS', p))
p.minimum = .1; p.factor = 1
check('factor_one_rejected', 'greater than 1' in m.validation('FLUX_CONTOURS', p))
p.factor = 2
check('valid_multiplicative_inputs', not m.validation('FLUX_CONTOURS', p))
p.maximum = .1
check('single_level_valid', not m.validation('FLUX_CONTOURS', p))
p.maximum = 1; p.minimum = 0; p.spacing = 'ADD'; p.step = 0
check('zero_step_rejected', 'Step' in m.validation('FLUX_CONTOURS', p))
p.step = .1
draw('SURVEY'); p = m.current(s)
check('rgb_no_palette', 'image_palette' not in draw('SURVEY'))
p.survey_format = 'BAND'; p.advanced = True
props = draw('SURVEY')
check('single_band_palette_cutout_options', 'image_palette' in props and 'resolution' in props)
check('images_no_single_colour', 'SINGLE' not in [i.identifier for i in p.bl_rna.properties['image_palette'].enum_items])

for name, prop in m.FRELLED_MappingProductSettings.bl_rna.properties.items():
    if name in ('rna_type','name'): continue
    check('tooltip_'+name, 'PLACEHOLDER' in prop.description)
    if prop.type == 'ENUM':
        check('enum_tooltips_'+name, all('PLACEHOLDER' in item.description for item in prop.enum_items))
for action in m.ACTION_HELP:
    check('action_tooltip_'+action, 'PLACEHOLDER' in m.FRELLED_OT_mapping_placeholder.description(bpy.context, SimpleNamespace(action=action)))

# Deliberately short and unusually named owners prove visibility does not parse names.
owner = bpy.data.objects.new('odd_region_name + punctuation', bpy.data.meshes.new('test'))
s.collection.objects.link(owner); owner['frelled_region'] = 'CUBOID'
for ob in bpy.context.selected_objects: ob.select_set(False)
owner.select_set(True); bpy.context.view_layer.objects.active = owner
check('empty_visibility', not m.visibility_products(bpy.context))
member = bpy.data.objects.new('anything', None); s.collection.objects.link(member)
member['frelled_mapping_region'] = owner; member['frelled_mapping_product'] = 'SURVEY'; member['frelled_mapping_variant'] = 'SDSS'
check('visibility_uses_owner_not_name', len(m.visibility_products(bpy.context)) == 1)
owner.name = 'renamed freely'
check('owner_rename_preserves_lookup', len(m.visibility_products(bpy.context)) == 1)
before = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.images), tuple(bpy.context.selected_objects), member.hide_get())
for action in m.ACTION_HELP:
    check('placeholder_'+action, bpy.ops.frelled.mapping_placeholder(action=action) == {'FINISHED'})
    after = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.images), tuple(bpy.context.selected_objects), member.hide_get())
    check('no_scene_side_effect_'+action, before == after and s.frelled_mapping.status.startswith('PLACEHOLDER'))
bpy.data.objects.remove(member, do_unlink=True)
check('deleted_member_no_phantom_button', not m.visibility_products(bpy.context))
check('budget_exact_boundary', m.check_mesh_budget([600_000,400_000]) == 1_000_000)
try: m.check_mesh_budget([600_000,400_001])
except ValueError: check('budget_cumulative_rejection')
else: raise AssertionError('Cumulative limit did not reject')

s.frelled_mapping.product = 'PEAK'; m.current(s).minimum = 7.25
s.frelled_mapping.flux_contours.minimum_contour = .125
check('context_field_writes_saved_value', s.frelled_mapping.flux_contours.minimum == .125)
s.frelled_mapping.isosurfaces.step = .25
check('context_field_reads_saved_value', s.frelled_mapping.isosurfaces.step_surface == .25)
s.frelled_mapping.product = 'MOMENT1'; m.current(s).minimum = -123
s.frelled_mapping.product = 'PEAK'; check('per_product_memory', m.current(s).minimum == 7.25)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'shell.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'shell.blend'), use_scripts=False)
s = bpy.context.scene
check('reopen_selected_product', s.frelled_mapping.product == 'PEAK')
check('reopen_values', s.frelled_mapping.peak.minimum == 7.25 and s.frelled_mapping.moment1.minimum == -123)
check('context_fields_reopen', s.frelled_mapping.flux_contours.minimum_contour == .125 and s.frelled_mapping.isosurfaces.step_surface == .25)
viewer.unregister(); viewer.register()
check('reregister_preserves_values', bpy.context.scene.frelled_mapping.peak.minimum == 7.25)
viewer.unregister()
check('unregister_removes_pointer', not hasattr(bpy.types.Scene, 'frelled_mapping'))
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print('MAPPING SHELL:', len(report), 'checks passed')
