"""Inspect expert-mode availability while drawing the actual Blender dialogue."""
from pathlib import Path
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'work/viewer-checks/advanced-catalogues/expert-controls'
OUT.mkdir(parents=True, exist_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--preferences' in sys.argv:
    bpy.ops.wm.save_userpref()
    raise SystemExit
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_queries as q
draws = []

class LayoutAudit:
    def __init__(self, layout, records, parent=None):
        object.__setattr__(self, '_layout', layout)
        object.__setattr__(self, '_records', records)
        object.__setattr__(self, '_parent', parent)
    @property
    def available(self):
        return self._layout.enabled and (self._parent.available if self._parent else True)
    def __setattr__(self, name, value): setattr(self._layout, name, value)
    def __getattr__(self, name):
        value = getattr(self._layout, name)
        if not callable(value): return value
        def call(*args, **kwargs):
            entry = None
            if name in ('prop', 'prop_enum', 'prop_search'):
                entry = dict(kind='property', name=args[1], enabled=self.available,
                             rule_id=getattr(args[0], 'id', None))
            elif name == 'operator':
                entry = dict(kind='operator', name=args[0], enabled=self.available)
            result = value(*args, **kwargs)
            if entry is not None:
                if name == 'operator': entry['_properties'] = result
                self._records.append(entry)
            def wrap(item):
                return LayoutAudit(item, self._records, self) if isinstance(item, bpy.types.UILayout) else item
            return tuple(wrap(item) for item in result) if isinstance(result, tuple) else wrap(result)
        return call

class DrawAudit:
    def __init__(self, operator, records):
        object.__setattr__(self, '_operator', operator)
        object.__setattr__(self, 'layout', LayoutAudit(operator.layout, records))
    def __getattr__(self, name): return getattr(self._operator, name)
    def __setattr__(self, name, value): setattr(self._operator, name, value)

original_draw = q.FRELLED_OT_catalogue_dialog.draw
def audited_draw(self, context):
    records = []
    original_draw(DrawAudit(self, records), context)
    for entry in records:
        properties = entry.pop('_properties', None)
        if properties is not None and hasattr(properties, 'action'):
            entry.update(action=properties.action, index=properties.index)
    p = context.scene.frelled_catalogues
    draws.append(dict(tab=p.tab, expert=p.expert, records=records))
q.FRELLED_OT_catalogue_dialog.draw = audited_draw
viewer.register()
main = bpy.context.window
area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
main.scene['frelled_viewer'] = True
p = main.scene.frelled_catalogues
p.tab = 'CONDITIONS'
q.set_columns(p, [dict(name=n, datatype='double', unit='km/s' if n == 'W50' else '')
                  for n in ('RA', 'Dec', 'T', 'W50')])
q.set_mapping(p, dict(ra='RA', dec='Dec'))
p.show_columns = p.show_mapping = True
pre = q.add_rule(p, column='T', op='GE', value='0'); pre.stage = 'PRE'
post = q.add_rule(p, column='T', op='IN', value='1,3,7')
group = q.add_rule(p, kind='GROUP'); group.logic = 'ANY'
q.add_rule(p, parent=group.id, column='W50', op='GT', value='200')
p.query_text = bpy.data.texts.new('Expert controls fixture')
p.query_text.write('SELECT RA,Dec,T,W50 FROM example')
original_rules = q.rules(p)
report = {'checks': {}}
phase = 0

def check(name, value):
    assert value, name
    report['checks'][name] = True

def latest(tab, expert):
    return next(d['records'] for d in reversed(draws) if d['tab'] == tab and d['expert'] == expert)

def prop(records, name, rule_id=None):
    return next(r['enabled'] for r in records if r['kind'] == 'property'
                and r['name'] == name and r['rule_id'] == rule_id)

def action(records, name):
    return next(r['enabled'] for r in records if r.get('action') == name)

def shot(name):
    with bpy.context.temp_override(window=main): bpy.ops.screen.screenshot(filepath=str(OUT / name))

def run():
    global phase
    try:
        if phase == 0:
            p.expert = True
            with bpy.context.temp_override(window=main, area=area, region=region):
                bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT')
        elif phase == 1:
            records = latest('CONDITIONS', True)
            check('restore_button_removed', not any(r.get('action') == 'BUILDER' for r in records))
            check('expert_toggle_available', prop(records, 'expert'))
            check('edit_available', action(records, 'EDIT'))
            check('update_available', action(records, 'UPDATE'))
            check('before_filter_disabled', not prop(records, 'value', pre.id))
            check('after_filter_available', prop(records, 'value', post.id))
            check('after_group_available', prop(records, 'logic', group.id))
            check('stages_disabled', all(not r['enabled'] for r in records if r['name'] == 'stage'))
            check('nearby_toggle_available', prop(records, 'suppress_nearby'))
            shot('conditions-expert.png')
            p.tab = 'CATALOGUE'; q.redraw()
        elif phase == 2:
            records = latest('CATALOGUE', True)
            for name in ('preset', 'table_name', 'retrieve_all'):
                check('disabled_' + name, not prop(records, name))
            check('retrieve_checkboxes_disabled', all(not r['enabled'] for r in records if r['name'] == 'retrieve'))
            for name in ('provider', 'display_all', 'map_ra', 'map_dec', 'row_limit', 'byte_limit_mb', 'fov'):
                check('available_' + name, prop(records, name))
            for name in ('PRESET', 'TABLES', 'COLUMNS'):
                check('disabled_action_' + name, not action(records, name))
            shot('catalogue-expert.png')
            # A minimal completed-result fixture avoids all worker/service activity.
            folder = OUT / 'fixture'; folder.mkdir(exist_ok=True)
            (folder / 'table.vot').write_text('Presence-only GUI fixture')
            with q.hold_preview():
                session = p.sessions.add(); session.result_id = 'fixture'; session.name = 'Fixture'
                session.manifest = str(folder / 'manifest.json'); session.view = str(folder / 'view.json')
                session.count = session.matched = session.visible = 1
                session.preview_json = json.dumps(dict(columns=['T'], rows=[dict(index=0, values=[7])], pages=1))
                p.loaded_id = 'fixture'; p.session_index = 0; p.tab = 'RESULTS'
            q.redraw()
        elif phase == 3:
            records = latest('RESULTS', True)
            check('markers_available', action(records, 'APPLY'))
            check('html_available', action(records, 'HTML'))
            check('no_worker_started', q.active is None)
            shot('results-expert.png')
            p.tab = 'CONDITIONS'; p.expert = False
        elif phase == 4:
            records = latest('CONDITIONS', False)
            check('before_filter_restored', prop(records, 'value', pre.id))
            check('stages_restored', all(r['enabled'] for r in records if r['name'] == 'stage'))
            check('edit_disabled_in_builder', not action(records, 'EDIT'))
            check('query_text_retained', p.query_text.as_string() == 'SELECT RA,Dec,T,W50 FROM example')
            check('rules_retained', q.rules(p) == original_rules)
            check('builder_restored', not q.specification(bpy.context)['expert'])
            shot('conditions-builder.png')
            main.event_simulate(type='ESC', value='PRESS')
            main.event_simulate(type='ESC', value='RELEASE')
        elif phase == 5:
            check('popup_cleanup', not q._DIALOG_REGIONS)
            viewer.unregister(); viewer.register(); viewer.unregister()
            check('registration_cycle', True)
            report['draws'] = draws
            (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
            print('EXPERT_CONTROLS', len(report['checks']), 'checks passed', flush=True)
            with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
            return None
        phase += 1
        return 1.5
    except Exception:
        report['failure'] = traceback.format_exc()
        (OUT / 'checks.json').write_text(json.dumps(report, indent=2))
        print(report['failure'], flush=True)
        with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(run, first_interval=2)
