# Per-frame display files — 21 October 2026

The [user instructions](../../../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) and
[commented template](../../../FRELLED%206/examples/animate_display.py) describe
the text/JSON workflow. The FRELLED 5 comparison used the protected
`FRELLED_v5.0.2_reference/FRELLEDScripts/External_AnimationFiles.py`, read only.

## Implementation

`frelled_animation/display_files.py` maps readable parameter names to the existing
numeric override registry and FITS sequences. The evaluator and GUI preparation
path were not changed. The worker gains one preparation operation that loads
the original setup, validates sources, saves a new setup through
`animation_setup.prepare` and retains readable input snapshots in `DisplayFiles/`.
The new package renders through the existing worker. No per-frame parsing or
new interpolation system was added to the renderer.

Text files accept literal assignments and whole-line comments. JSON accepts a
flat object with the same names. Values are finite and validated against the
existing GUI ranges. Import additionally checks map RGB components against 0..1.
All prepared frames must be present exactly once. Sparse parameter lists retain
the original curves for omitted values. Full exports capture evaluated values.
The active volume has unprefixed names. Other volumes use stable ID prefixes.
Only the selected map family's supported numeric parameters are accepted.
Discrete choices, image settings, region geometry and other static features
retain the GUI package's settings.

Animated cameras export their actual turntable phase as an explicit angle.
Importing camera values enables managed poses and disables automatic turns.
Fixed cameras export no camera values, retaining their matrix unless the user
explicitly supplies camera assignments. Source filenames may be relative to the
display file. Preparation expands these paths and checks every required header.
Prepared values are embedded, with input snapshots retained for inspection.
Editing either input files or snapshots requires another preparation.

The old endpoint template is retained as `animate_display_endpoints.py`. The new
template uses annotated assignments and a sample quadratic opacity function.
Its write action creates a new folder. Its render action reads those files and
prepares a separate package before rendering. Existing images retain the normal
overwrite protection. No normal user preferences or external FITS were changed.

## Checks actually run

`tools/check_stage16_display_files.py PACKAGE --render` passed **45 assertions**.
It reused the earlier log-interpolation check's retained 6×10×12 FITS fixture,
and created fresh outputs using `viewer/work_paths.py` under an explicit
temporary `FRELLED_WORK_DIR`. Each Blender worker used its existing isolated
preferences/process-tree workflow.

- Complete numeric text and JSON round trips, registry coverage for all eight
  map families, independent second-volume settings, exact turntable poses,
  fixed-camera preservation and explicit managed-camera assignment.
- Nonlinear opacity, sparse files, relative FITS paths, full float precision and
  paths containing backslashes, hashes and equals signs.
- Rejection of duplicate/missing/out-of-range frames, duplicate text/JSON keys,
  unknown or unavailable fields, non-numeric inputs, invalid RGB shape, opacity
  and export bounds, nonfinite values and executable expressions.
- Actual template generation, original recipe byte preservation, new package
  preparation, input snapshot retention and exact compiled values.
- Three real 240×180 PNG frames with nonlinear FITS opacity and surface levels
  2, 3 and 4. The worker reported three scientific regenerations. First and last
  images were inspected and are retained here.
- Output collision refusal. An ordinary generated-project copy rendered frame
  2 after the original display input was replaced with invalid text. Original
  baseline assets remained present.

The JSON `export-displays` CLI command also completed successfully. Seven added
or affected Python files parsed, and `git diff --check` passed.

[results.json](results.json) records the checks and disposable paths.
[display_0002.txt](display_0002.txt) is a generated readable input snapshot.
[First frame](custom_0001.png) and [last frame](custom_0003.png) show the changing
surface threshold and FITS opacity. These are small pipeline checks, not
publication-layout or broad scientific-parity tests.

An initial test expected a later validation error for a Boolean written into a
numeric text field. The parser correctly rejected it earlier. The assertion was
corrected. The first real-render attempt was blocked by the sandbox's Windows
multiprocessing-pipe restriction. An approved outside-sandbox retry passed.
No production-length stress suite, new M33/NGC2903 science comparison, broad
performance suite or native GUI interaction was run for this additive scripting
change. The GUI and recipe evaluator were unchanged. Rhys's template/workflow
review remains pending.
