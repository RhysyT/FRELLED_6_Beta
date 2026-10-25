# Stage 20 — appearance and GUI refinements

25 October 2026. Rhys accepted the core N-body functionality and requested this
bounded cosmetic/UX pass. SPH remains a placeholder.

- The component tooltip starts with **Name of the particle component. Click to
  change.** Both the name and list-selection properties use this wording, and
  the native list receives it as its per-item tooltip. Blender still appends its
  own **Select List Item** hint. This is hardcoded in the
  [native list implementation](https://github.com/blender/blender/blob/main/source/blender/editors/interface/templates/interface_template_list.cc).
  The existing native selection and inline-renaming interaction is retained.
- A colour column replaces the picker with a colour-scheme dropdown. It offers
  exactly the same 27 schemes as "Display controls", using the shared
  `palettes.ITEMS` and scene-linear lookup tables. The range is still the current
  frame's minimum/maximum. "Custom" retains the fixed picker. Default is Jet.
- N-body, SPH, GPU and Native share one row. GPU/Native remain disabled in SPH
  mode, which retains the preceding N-body method choice.
- A size column enables "Size" as a multiplier, reset to 1.0 when a column is
  chosen. Custom radius and column multiplier have separate saved values.
  Existing projects without a multiplier use 1.0, preserving their column radii.
- "Sequence", "Start" and "End" share the row containing "Single". Discovered
  sequence bounds remain disabled. The explanatory animation heading/text was
  removed. The "Sequence" tooltip uses Rhys's requested filename example.
- "Single" has the selector row above a row containing "Particles", "Start"
  and "End", as Rhys confirmed during this pass. "Particles" means a constant
  count per stored frame. Zero still uses metadata or one static frame.
  **Sequence files may contain different particle counts**. A focused check
  exercised 1, 3 and 2 particles in consecutive files with both renderers.

Implementation remains in `viewer/particles.py` and `particle_runtime.py`.
The single-file count error and synthetic generator instructions now use the
shortened control names. No scientific input, maintained template, storage code
or source ownership changed. Full help remains a placeholder for Rhys.

## Validation

Blender 5.2.1 with the existing isolated Stage 20 config, preference autosaving
disabled. No feasibility benchmark or FITS coexistence test was repeated.

- [24 focused refinement checks](checks.json), via
  [check_stage20_refinements.py](../../../../tools/check_stage20_refinements.py):
  labels/tooltips, all shared colour schemes, exact endpoint/midpoint colours,
  custom/column sizing, multiplier resets, variable sequence counts in GPU/native,
  live native attribute updates, saved settings and earlier-project defaults.
- The [original 57 focused checks](regression-checks.json) passed again.
- [Seven native GUI views](gui-checks.json), via
  [review_stage20_refinements.py](../../../../tools/review_stage20_refinements.py),
  were captured and visually inspected. These cover the custom-colour row,
  Viridis with multiplier 2, the actual hover tooltip, native display, compact
  single-file controls, the SPH placeholder and the refined demo.
- Selected views: [sequence/colour/multiplier](sequence-viridis-multiplier.png),
  [single-file layout](single-particles-range.png),
  [native](native-viridis-multiplier.png), [tooltip](component-tooltip.png),
  [demo](refined-demo.png). Logs: [focused](check.log),
  [regression](regression.log), [GUI](gui.log).

An initial metadata assertion inspected the inherited PropertyGroup `name`
description rather than the subclass override. The harness now inspects the
override. Native hovering verified the visible tooltip and exposed Blender's
remaining generic hint. No production workaround was added for that hint.

The original 100-frame/10,000-particle fixture remains unchanged. A separate
viewer is saved at `%TEMP%/FRELLED-stage20/Stage20 N-body refinements/Demo/`
with a generated launcher. All original Stage 20 rendering/integration limits
still apply. This refinement pass is ready for Rhys's review.
