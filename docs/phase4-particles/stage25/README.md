# Stage 25 initial cleanup — 2 November 2026

Historical initial batch. Rhys accepted the disabled loading controls, tooltips
and flight-mode fix. The [minor cleanup refinements](refinements/README.md)
supersede the custom numeric controls and cancellation behaviour below. The
remaining significant feature and documentation work will be assigned separately.

## Changes

Interactive particle reads now run in a contained external Python worker.
FRELLED panel controls use the existing shared disabled appearance. The particle
heading shows "Loading particles..." with an active "Cancel" button on the same
row. Cancel stops the worker and removes its intermediate array. A replacement
source unloads its previous geometry before reading, so cancellation cannot leave
the new path labelling old particles. A runtime clear,
project open, undo/redo restoration or unregister also stops outstanding reads.
Worker logs remain in the disposable job directory. Only M33 was used as a FITS
input for this batch.

`viewer/particle_jobs.py` manages the process and hands a prepared reader back to
`particle_runtime.load`. `particle_worker.py` reads the source, selected sequence
frame and metadata without importing Blender. GPU/native construction remains on
Blender's main thread after reading, so that final construction can still briefly
block interaction. Scripted direct loads and saved-project restoration retain
their synchronous path. Interactive completion pushes an undo entry.

GPU and "Enable display controls" descriptions use Rhys's wording. The "Shading"
menu has a useful hover description. Display/analysis path fields have the
requested cosmetic FITS hints, including the additional display-volume field.
The particle path field shows "Particle source file" when empty. Stored paths
remain empty and the existing FITS load validation is untouched.

`viewer/display_values.py` supplies the opacity/colour Min/Max controls in the
regular and particle "Display controls" panel. Nonzero magnitudes below 1E-5 or
above 1E5 use scientific notation. The boundaries and zero use ordinary notation.
Negative values follow the same magnitude rule. Examples are `123.45`, `0.00001`,
`100000`, `1.25E-6` and `2.5E6`.

These are formatted draggable value buttons rather than native filled sliders.
Drag adjusts the existing saved float. Shift gives finer movement, Escape
restores the original value, and a click opens an exact-value entry popup that
accepts scientific notation. Tooltips retain the scientific descriptions and
omit internal property names. Existing FITS hard limits, remembered drag floors,
particle soft ranges and transfer callbacks are retained. Narrow panels can
truncate long values, as can the earlier controls. The popup shows the full value.
Blender's numeric widget has no Python option for custom notation thresholds
([native formatting implementation](https://github.com/blender/blender/blob/main/source/blender/editors/interface/interface.cc)).

`particle_clipping.update_view` freezes the established near/far clip distances
while Blender's Fly or Walk modal operator runs in the window. Normal adaptation
resumes afterwards. It does not restore the old 10,000-unit far limit on entering
Fly. Rhys subsequently confirmed that the original GADGET flicker was fixed.
No GADGET or larger FITS source
was loaded here.

## Validation

The maintained runner passed all four selected entries: `stage25_cleanup`,
`stage25_cleanup_viewport`, `particle_display_controls`, and `particle_clipping`.
The full suite was not run.

- [Background checks](background.json): **24 assertions** for formatting,
  unchanged empty paths, regular FITS hard limits, M33's 5,633,920 finite voxels,
  cancellation, worker errors/cleanup, saved numeric edits, sequence gap holding
  and changing counts, and Single-file animation metadata/frame handoff.
- [Viewport checks](viewport.json): **35 assertions**, including an actual Fly
  invocation, fixed clipping at three temporary view distances, Escape exit and
  adaptation resumption, actual drag/revert/commit, click-to-type handler cleanup,
  popup dismissal, Cancel-button execution and replacement-source unloading. M33 data and simulation-scale test
  bounds were used. This checks the clipping guard, not a reproduction or visual
  measurement of GADGET flickering.
- Existing particle display controls: **34 background checks**, including
  transfer numerics and M33 save/reopen. Existing clipping: **20 checks**.
- [Runner result](focused-regressions.json) and the
  [final cleanup recheck](final-regressions.json) retain the successful runs.
  [Inventory audit](inventory-audit.json): 129 entries, 392 tools, all 293 baseline
  tools accounted for. The runner gained optional per-check Blender arguments so
  the viewport check can enable Blender's event-simulation test API.

Inspected [display controls](display-controls.png), [typed entry](typed-entry.png)
and [loading controls](loading.png). Earlier test-harness failures concerned
selecting a panel before its first draw and omitting the event-simulation value
argument. Both were corrected before the successful run. An early loading-row
screenshot exposed a truncated status label, which the compact row corrected.
The viewport images are UI evidence, not scientific appearance comparisons.

Disposable full logs and job directories remain under the system temporary
`FRELLED-stage25-*` working roots. User preferences, launchers and template were
not changed. No unrelated bug fixes were included.
