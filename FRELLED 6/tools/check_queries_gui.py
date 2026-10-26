"""Bounded Stage 9 panel, category and save/reopen checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json
import sys
from types import SimpleNamespace

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/query-gui')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import queries, query_types, regions

viewer.register();check_setup_project()
verify = 'verify' in sys.argv
if verify:
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'query-gui-check.blend'),use_scripts=False)
scene = bpy.context.scene
scene['frelled_viewer'] = True
p = scene.frelled_queries
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


class Layout:
    emboss='NORMAL'
    def __init__(self, parent=None):
        self.fields = [] if parent is None else parent.fields
        self.actions = [] if parent is None else parent.actions
        self.enabled = True if parent is None else parent.enabled
    def row(self, **kw): return Layout(self)
    def column(self, **kw): return Layout(self)
    def split(self, **kw): return Layout(self)
    grid_flow = split
    def prop(self, obj, name, **kw): getattr(obj, name); self.fields.append(name)
    def prop_enum(self, obj, name, value, **kw): getattr(obj, name); self.fields.append(name)
    def popover(self, **kw): pass
    def label(self, **kw): pass
    def separator(self): pass
    def operator(self, name, **kw):
        self.actions.append((name, kw.get('text'), self.enabled))
        return type('Op', (), {})()


if not verify:
    check('defaults', p.ned and p.simbad and not p.images and not p.import_objects and
          p.object_provider == 'BOTH' and p.label_position == 'RIGHT' and
          p.ned_mode == 'MODERN' and p.fov == 0 and p.fov_units == 'ARCMIN' and not p.types)
    check('all_servers', len(queries.IMAGE_SERVERS) == 9)
    check('all_markers', len(p.bl_rna.properties['marker'].enum_items) == 4)
    check('panel_order', queries.FRELLED_PT_queries.bl_order > 4)
    check('has_type_search', len(query_types.choices('NED', 'galaxy')) >= 1 and
          len(query_types.choices('SIMBAD', 'star')) >= 1)
    bpy.ops.frelled.query_type(key='GROUPS:GALAXIES')
    bpy.ops.frelled.query_type(key='NED:QSO')
    check('multi_type', {item.key for item in p.types} == {'GROUPS:GALAXIES', 'NED:QSO'})
    bpy.ops.frelled.query_type(key='GROUPS:ALL')
    check('all_exclusive', [item.key for item in p.types] == ['GROUPS:ALL'])
    bpy.ops.frelled.query_type(key='SIMBAD:PN')
    check('all_replaced', [item.key for item in p.types] == ['SIMBAD:PN'])
    bpy.ops.frelled.query_type(key='GROUPS:GALAXIES')
    p.fov = 4.5; p.fov_units = 'ARCSEC'; p.marker = 'BOX'; p.text_size = 3.5
    p.redshifts_only = True; p.image_server = 'PANSTARRS'; p.ned_mode = 'CLASSIC'; p.images = True
    check('range_auto_enabled', p.in_range)
    context = SimpleNamespace(scene=scene, region=SimpleNamespace(width=500),
                              preferences=bpy.context.preferences, selected_objects=[])
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('compact_controls', {'ned','simbad','images','ned_mode','redshifts_only','in_range','fov',
                               'fov_units','image_server','import_objects'} <= set(layout.fields) and
          'marker' not in layout.fields)
    check('compact_actions', [action[1] for action in layout.actions if action[0] == 'frelled.query_placeholder'] == ['Basic query'] and
          any(action[0]=='frelled.catalogue_dialog' for action in layout.actions))
    check('cursor_without_regions', all(action[2] for action in layout.actions))
    selected = SimpleNamespace(type='MESH', name='Region', get=lambda key: True if key == 'frelled_region' else None)
    context.selected_objects = [selected]
    context.region.width = 300
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('narrow_compact', len([action for action in layout.actions if action[0]=='frelled.query_placeholder']) == 1 and all(action[2] for action in layout.actions))
    p.import_objects = True
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('expanded_controls', {'marker','colour','marker_size','text_size','label_position','object_provider','exclude_sdss','exclude_wise'} <= set(layout.fields))
    check('survey_exclusions_optional',not p.exclude_sdss and not p.exclude_wise)
    p.exclude_sdss=True; p.exclude_wise=True
    check('expanded_actions', [action[1] for action in layout.actions if action[0] == 'frelled.query_placeholder'] ==
          ['Basic query', 'Delete objects', 'Show markers', 'Show labels'])
    p.types.clear()
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('web_links_allow_no_types', next(action for action in layout.actions if action[1] == 'Basic query')[2] is True)
    bpy.ops.frelled.query_type(key='SIMBAD:PN')
    bpy.ops.frelled.query_type(key='GROUPS:GALAXIES')
    p.import_objects = False; p.ned = False; p.simbad = False
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('image_only', layout.actions[0][2] and 'marker' not in layout.fields)
    p.images = False; p.import_objects = True; p.object_provider = 'NED'; p.label_position = 'BELOW'
    layout = Layout(); queries.FRELLED_PT_queries.draw(SimpleNamespace(layout=layout), context)
    check('objects_only', next(action for action in layout.actions if action[1]=='Basic query')[2] and
          'object_provider' in layout.fields and
          'label_position' in layout.fields)
    p.images = True
    p.ned = True; p.simbad = True; p.import_objects = True
    layout = Layout()
    queries.FRELLED_OT_query_types.draw(SimpleNamespace(layout=layout), context)
    check('type_dialog', 'type_tab' in layout.fields and 'type_search' in layout.fields)
    calls = []
    context.window_manager = SimpleNamespace(invoke_props_dialog=lambda op, **kw: calls.append(kw) or {'RUNNING_MODAL'})
    check('native_accept', queries.FRELLED_OT_query_types.invoke(SimpleNamespace(), context, None) == {'RUNNING_MODAL'} and calls == [dict(width=440, confirm_text='Accept')])
    check('accept_keeps_choices', queries.FRELLED_OT_query_types.execute(SimpleNamespace(), context) == {'FINISHED'} and len(p.types) == 2)
    check_save(filepath=str(OUT/'query-gui-check.blend'))
else:
    check('saved', p.fov == 4.5 and p.fov_units == 'ARCSEC' and p.marker == 'BOX' and
          p.text_size == 3.5 and p.redshifts_only and p.in_range and p.image_server == 'PANSTARRS' and
          p.ned_mode == 'CLASSIC' and p.images and p.import_objects and
          p.object_provider == 'NED' and p.label_position == 'BELOW' and p.exclude_sdss and p.exclude_wise and {item.key for item in p.types} ==
          {'SIMBAD:PN', 'GROUPS:GALAXIES'})
    bpy.ops.frelled.query_type(key='SIMBAD:PN')
    check('remove_saved', [item.key for item in p.types] == ['GROUPS:GALAXIES'])
    viewer.unregister()
    check('unregister', not hasattr(bpy.types.Scene, 'frelled_queries'))

(OUT / ('reopen.json' if verify else 'checks.json')).write_text(json.dumps(report, indent=2))
print('QUERY_GUI_CHECKS', len(report), sorted(report))
