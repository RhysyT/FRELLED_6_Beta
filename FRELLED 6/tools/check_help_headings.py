"""Bounded heading parsing, section boundaries and registration regression checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('help-headings/20261016')
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import catalogue_help as q, panel_help as h
from bl_ui import properties_scene

report = {}


def check(name, value):
    assert value, name
    report[name] = True


fixture = OUT / 'heading-fixture.md'
fixture.write_text('''# Heading test

Introduction stays visible.

## Main heading

Main introduction stays visible.

### Group heading

Group introduction stays visible.

#### First details

FIRST DETAIL CONTENT: This paragraph belongs only to the first foldout.

#### Second details

SECOND DETAIL CONTENT: This paragraph belongs only to the second foldout.

#### First details

REPEATED DETAIL CONTENT: A repeated heading has its own foldout.

### Following group

FOLLOWING GROUP CONTENT stays visible even when the preceding details are closed.

#### First details

OTHER GROUP DETAIL CONTENT belongs to a different group.

## Following main heading

FOLLOWING MAIN CONTENT stays visible even when the preceding details are closed.
''', encoding='utf-8')
blocks = q.read_section(str(fixture), detail_headings=True)
check('four_detail_sections', sum(k == 'detail_heading' for k, _ in blocks) == 4)
check('three_heading_levels', {k for k, _ in blocks} == {'heading', 'subheading', 'detail_heading', 'paragraph'})
check('title_supplied_by_window', all(text != 'Heading test' for _, text in blocks))
check('legacy_reader_is_opt_in', all(k != 'detail_heading' for k, _ in q.read_section(str(fixture))))

mapping = q.read_section('analysis-mapping.md', detail_headings=True)
expected = [line[5:].strip() for line in (q.HELP_ROOT / 'analysis-mapping.md').read_text(encoding='utf-8').splitlines()
            if line.startswith('#### ')]
check('real_mapping_detail_titles', [text for kind, text in mapping if kind == 'detail_heading'] == expected and bool(expected))


class Layout:
    def __init__(self, record, name='root', opened=()):
        self.record, self.name, self.opened = record, name, opened

    def separator(self, **kwargs):
        pass

    def box(self):
        return Layout(self.record, 'box', self.opened)

    def column(self):
        return Layout(self.record, 'group', self.opened)

    def panel(self, identifier, *, default_closed):
        index = len(self.record['panels'])
        self.record['panels'].append((identifier, default_closed))
        return (Layout(self.record, 'header', self.opened),
                Layout(self.record, 'body'+str(index), self.opened) if index in self.opened else None)


def draw(page='fixture', content=blocks, opened=()):
    record = dict(panels=[], labels=[])
    old = h.wrapped_label
    h.wrapped_label = lambda layout, context, text: record['labels'].append((layout.name, text))
    try:
        h.draw_content(Layout(record, opened=opened), SimpleNamespace(), content, page)
    finally:
        h.wrapped_label = old
    return record


closed = draw()
check('details_default_closed', len(closed['panels']) == 4 and all(default for _, default in closed['panels']))
check('closed_details_hide_contents', not any('DETAIL CONTENT' in text for _, text in closed['labels']))
check('group_boundary_restores_body', ('root', 'FOLLOWING GROUP CONTENT stays visible even when the preceding details are closed.') in closed['labels'])
check('main_boundary_restores_body', ('root', 'FOLLOWING MAIN CONTENT stays visible even when the preceding details are closed.') in closed['labels'])
check('main_headings_boxed', ('box', 'Main heading') in closed['labels'])
check('group_headings_unboxed', ('group', 'Group heading') in closed['labels'])
opened = draw(opened=(0,))
check('only_open_section_drawn', any(name == 'body0' and text.startswith('FIRST DETAIL CONTENT') for name, text in opened['labels'])
      and not any(text.startswith(('SECOND DETAIL CONTENT', 'REPEATED DETAIL CONTENT', 'OTHER GROUP DETAIL CONTENT')) for _, text in opened['labels']))
ids = [identifier for identifier, _ in closed['panels']]
check('duplicate_titles_independent', len(set(ids)) == 4)
check('page_states_independent', set(ids).isdisjoint(identifier for identifier, _ in draw(page='other')['panels']))
check('paragraph_edits_keep_ids', ids == [identifier for identifier, _ in draw(content=[('paragraph', 'New introduction'), *blocks])['panels']])

for page, (_, filename) in q.PAGES.items():
    check('advanced_query_unchanged_'+page, q.read_section(filename) == q.read_section(filename, detail_headings=False))
original = [(cls, cls.__dict__.get('poll')) for cls in properties_scene.classes if issubclass(cls, bpy.types.Panel)]
viewer.register();check_setup_project()
check('native_panel_api_available', 'panel' in bpy.types.UILayout.bl_rna.functions)
check('classes_registered', all(cls.is_registered for cls in h.CLASSES))
viewer.unregister()
viewer.register()
viewer.unregister()
check('registration_and_cleanup', all(cls.__dict__.get('poll') is poll for cls, poll in original)
      and not h._panel_polls and not h._native_handles and not h._keymaps)
(OUT / 'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
(OUT / 'help-hashes.json').write_text(json.dumps({str(path.relative_to(q.HELP_ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                                for path in q.HELP_ROOT.glob('*.md')}, indent=2), encoding='utf-8')
print(f'Help headings: {len(report)} background checks passed', flush=True)
