# Native Markdown help headings — 16 October 2026

## Behaviour and authoring

Panel help keeps its existing editable Markdown files. No content conversion is
needed. Keep blank lines between headings and paragraphs, as in the templates.

- `#` supplies the document title, already shown by the native help panel.
- `##` remains a boxed main heading.
- `###` is an unboxed group heading with extra vertical spacing. It stays visible
  and is not collapsible.
- `####` creates a native Blender foldout, closed by default. Clicking its arrow
  or heading opens its following paragraphs. The next heading ends the section.

The current Region Mapping file has nine fourth-level headings, all exposed as
foldouts. Its third-level moment-2 heading remains an always-visible heading,
according to the author's existing Markdown hierarchy. Help text was not edited.

Each foldout has independent state, including repeated titles. Reusing an open
help window retains those states. Closing the window and opening a fresh one
starts the foldouts closed. Paragraph edits do not change section identities.
Renaming/reparenting a heading can give it a new identity and initial state.

## Implementation

`viewer/catalogue_help.py::read_section()` accepts an opt-in
`detail_headings=True` flag to expose fourth-level headings as `detail_heading`
blocks. Advanced Query help retains the default reader and its existing renderer.

`viewer/panel_help.py::draw_content()` renders the three heading levels and uses
`UILayout.panel(..., default_closed=True)` for details. This is Blender's native
collapse control, corresponding to the panel style used by Advanced Query's
"Browse tables". There are no new project properties, preference changes or
custom click handlers. Native state is scoped to the help area. Page, parent
headings, title and repeated-title occurrence distinguish section IDs.

## Validation actually performed

`tools/check_help_headings.py` passed **22 background checks** in Blender 5.2.1.
They cover real Mapping heading recognition, opt-in parsing, default collapse,
content boundaries at both higher heading levels, independent repeated names,
page-separated identities, paragraph-edit stability, main/group styling and
registration/unregistration cleanup.

`tools/review_help_headings_gui.py` passed **27 native GUI assertions** with an
isolated configuration. Native mouse clicks opened and closed independent
foldouts, including repeated titles. Reusing a window retained state and a fresh
window reset it. The real Mapping page had nine initially closed sections, its
integrated-flux section opened by a native click, state survived scrolling and
Advanced Query help coexisted. The temporary Blender process exited after checks.

Inspected screenshots of the closed and expanded fixture, the actual Mapping
heading hierarchy, expanded integrated-flux section and page bottom. Wrapping,
foldout boundaries and the "Close help" footer were visible. No FITS data was
loaded and no scientific calculations were rerun for this UI change.

Evidence: [background checks](../work/help-headings/20261016/checks.json),
[GUI checks](../work/help-headings/20261016/gui-checks.json),
[heading hierarchy](../work/help-headings/20261016/mapping-hierarchy.png),
[expanded section](../work/help-headings/20261016/mapping-integrated-open.png).
The scripts retain the fixture, command queue and detailed observations in that
folder. All help Markdown files, including the author's backup, were preserved.
Normal-viewer confirmation remains for Rhys after reopening Blender to import
the authoritative external source.
