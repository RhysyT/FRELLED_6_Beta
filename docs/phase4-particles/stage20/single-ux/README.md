# Stage 20 — Single-mode metadata and frame bounds

25 October 2026. Follow-up to the accepted compact layout.

Selecting "Single" resets "Particles" to zero and reloads once using automatic
metadata detection. The count callback is suppressed only during that reset.
Subsequent manual edits to "Particles" use the ordinary reader callback and are
retained through frame-range edits. Selecting "Single" again after "Sequence"
rechecks metadata, even if a manual count was used previously.

If the resulting count equals the number of valid data rows, there is exactly
one stored frame. The reader sets both bounds from an underscore/numeric filename
suffix (`halo_042.txt` gives 42), or to 1 without such a suffix. It replaces stale
manual bounds. `_000` gives frame 0, which is valid in Blender. Loaded frame-zero
sources no longer display the prompt to set positive bounds. A multi-frame file
retains its existing manual-start and end-inference behaviour.

The requested Colour, Size and Single tooltip wording is applied verbatim.
Particle-panel property, menu-item and operator tooltips now end with full stops.
The particle colour-scheme menu copies descriptions from the shared scheme list
and adds punctuation locally, without changing other panels' tooltips.

Implementation is limited to `viewer/particles.py` and `viewer/particle_io.py`.
No rendering, storage, SPH or vector implementation changed.

## Validation

Blender 5.2.1, existing isolated config and preference autosaving disabled.

- [24 targeted checks](checks.json) via
  [check_stage20_single_ux.py](../../../../tools/check_stage20_single_ux.py):
  metadata reset, later manual overrides, source/frame indexing, no-metadata
  static files, explicit full-table counts, suffix/default/zero bounds, Blender's
  frame limit, unchanged multi-frame starts, preview range, save/reopen and
  tooltip wording/punctuation.
- The original [57 core checks](core-checks.json) and
  [24 appearance checks](appearance-checks.json) passed again.
- [Five GUI views](gui-checks.json), via
  [review_stage20_single_ux.py](../../../../tools/review_stage20_single_ux.py),
  check loaded frame 42, the actual Colour tooltip, the Single controls, loaded
  frame 0 and default frame 1. The test opens a copy-in-memory of the trusted demo and
  does not save changes to it. Selected views: [frame 42](single-suffix42.png),
  [Colour tooltip](colour-tooltip.png), [Single controls](single-tooltip.png),
  [frame 0](single-frame-zero.png).
- Logs: [targeted](check.log), [core](core.log),
  [appearance](appearance.log), [GUI](gui.log).

No settled benchmark or FITS coexistence check was repeated. Existing Stage 20
limitations and the native list's additional "Select List Item" hint remain.
The Single hover popup was not visible in its capture. Its exact wording and
punctuation were verified through Blender's registered property metadata.
