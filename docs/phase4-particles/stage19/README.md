# Stage 19 — particle GUI first pass

25 October 2026. Rhys accepted this particle GUI without refinements. The subsequent
[vector GUI report](../stage19-vectors/README.md) records his additional particle
coordinate and spectral-stretch requirements. Rendering integration is still pending. The preceding
[handoff](../../PHASE4_STAGE19_HANDOFF.md) retains Stage 18 decisions and sources.

## Interface and implemented behaviour

Open the usual FRELLED launcher. In "FITS Display", "Particle display" follows
"Main data controls" and remains expanded by default throughout Phase 4.
The empty template was not rewritten. Authoritative code is
[viewer/particles.py](../../../FRELLED%206/viewer/particles.py), registered through
the normal viewer lifecycle. Existing later panels retain their relative order.

- Plus adds an empty component and selects it. Minus removes the selected
  component. Names are editable in the list using Blender's normal inline rename
  interaction. Round visibility toggles are independent. Visibility records intent only.
- Settings appear for a component even without data, deliberately enabling GUI
  review now. The panel explicitly says that no particles are loaded.
- N-body/SPH, GPU rectangles/Native (N-body only), colour, size and base opacity
  are per component. GPU rectangles are the default. SPH hides the method selector
  and retains the N-body selection.
- Colour and size have adjacent column menus. "Custom" is always present.
  Fixed controls are disabled when a column is selected. The `set_columns`
  reader hook accepts all column labels, gives unnamed columns numbered labels,
  defaults size to column four when available, and leaves colour on "Custom".
  Ordinary components have no fabricated headers. Screenshots with "h" and
  "temperature" use an explicitly test-only header.
- The bottom file browser records a source path for the selected component,
  creating one if needed. It does not read the file or generate objects. Editing
  the path clears previous column choices and sequence bounds. Filters cover
  TXT, CSV, DAT, TSV, ASC and (added with the vector GUI) FITS/FIT/FTS.
  Blender can disable the filter.
- "Single file" shows "Particles per frame" (zero reserved for metadata),
  "Start" and "End". Positive ordered frame bounds set scene playback and any
  enabled preview range, clamp the current frame into that range, and use the
  existing timeline framing helper with zero as the visible-range origin and
  10% padding. Zero/inverted bounds leave the timeline unchanged. Component
  selection alone does not change the timeline. The most recently edited valid
  range owns the scene timeline for now.
- "File sequence" shows disabled automatic bounds. They remain zero in this
  scaffold, with an explicit placeholder message. Manual single-file bounds are
  retained separately when switching modes.

Settings survive project save/reopen. No asset management or save implementation
changed. Source paths are stored strings at this stage. The help route contains
placeholders for Rhys. Unfinished-function tooltips remain marked PLACEHOLDER.

## Reader contract for subsequent stages

One external file supplies one component, with x, y, z as the first three columns.
Extra columns are allowed. With four or more columns, the fourth is assumed to
contain SPH kernel size and is the default size source in either display mode.
Header labels populate both column menus where available.

Single-file animation should search commented metadata for NPARTICLES and likely
variants (for example N_PARTICLES, NPART and NUM_PARTICLES). The GUI permits an
explicit particles-per-frame value. The start frame identifies the first frame
stored in the file, with no offset frames to skip. Metadata parsing, row validation,
frame indexing and loading remain unimplemented.

Sequence discovery should match the selected file's basename and extension,
using a suffix such as `_001.txt` or `_002.csv`. All matching files must be in
the selected file's directory. Determine first/last frames from the numeric suffix,
populate the disabled bounds and apply the timeline range. Discovery and missing
frame policy remain later work. No scan occurs in Stage 19.

Size units and SPH h-versus-2h interpretation, scalar-to-colour mapping,
render opacity and interaction with FITS/display animation remain unresolved
backend details. The GUI does not settle those scientific/rendering choices.

## Validation

Blender 5.2.1, isolated config under `%TEMP%/FRELLED-stage19/config`, preference
autosaving disabled. No FITS input or particle data was loaded.

- [21 focused checks](checks.json), via
  [check_stage19_particles.py](../../../tools/check_stage19_particles.py): defaults,
  independent settings, header choices, range edge cases, save/reopen through
  `saving.save_project`, removal, path recording without loading, source changes,
  unregister and re-register.
- [Six native GUI checks](gui-checks.json), via
  [review_stage19_particles.py](../../../tools/review_stage19_particles.py):
  [empty panel](empty.png), [N-body](nbody.png), [SPH/column fixture](sph-columns.png),
  [sequence](sequence.png), [file browser](source-browser.png), and visible timeline
  bounds −9.90 to 110.02 for an end frame of 100. Final screenshots were visually
  inspected. Native mouse renaming, undo gestures and narrow-window layouts were
  not separately exercised.
- Final logs: [background](check.log), [GUI](gui-review.log). No draw errors.
  The first GUI attempt displayed Blender's disabled-startup warning, so its
  screenshots were rejected. An intermediate harness opening the template from
  the startup script caused a Blender access violation. The final review uses
  ordinary command-line trusted-template loading, with the isolated config
  assertion and autosave disabling executed before the blend is loaded. Two runs
  of that launch order completed normally. No production workaround was added.

Particle GUI is accepted. See the [vector GUI report](../stage19-vectors/README.md)
for the final Stage 19 interface and next action. No performance tests were repeated.
