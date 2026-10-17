# Stage 10b — console and navigation refinements, 13 October 2026

Rhys accepted the [first Stage 10b changes](GUI_STAGE10B.md) and requested this
second set. These changes are implemented and checked, pending user review.
The larger Stage 10b remains open and neither roadmap was edited.
Rhys subsequently confirmed the console compaction, levels refresh, Display peak,
2D cursor lock and single-region frame buttons. The next refinements are documented
in [hidden regions, saving and clipping](REFINEMENTS_STAGE10B.md).

## Console and timely refresh

`progress.status` now prints incremental projection import/preparation counts
using carriage-return updates. Each projection ends with one completed console
line. Both ordinary geometry construction and multi-volume preparation yield a
final count, including projections with fewer than 16 images or a final partial
batch. A new diagnostic or cancellation ends a partial line cleanly. Raw redirected
logs contain the carriage returns, whereas an interactive console overwrites the
previous count in place.

Routine GPU texture/view messages remain panel progress, but no longer appear in
the console. `progress.draw_window` suppresses Blender's routine redraw timing
report and is shared by GPU preparation and blocking operations. GPU failures and
other errors remain visible. Worker coordinator/Python-path/PID diagnostics stay
in their worker log rather than being echoed whenever a scientific action starts.
The normal source and scientific result/progress messages remain. FRELLED source
contained no explicit operator-invocation or timeline-line print statement.
Startup now clears Blender's window-manager debug flag, which can emit native
operator and draw traces.

Status changes request redraw of every area in the scene's windows. This fixes the
completion path where `jobs.poll_job` cleared the active levels job before the
runtime timer's later busy-state redraw check. No mouse warp or synthetic input
is involved. Numerical levels and worker scheduling are unchanged.

## Peak and cursor behaviour

"Peak cursor" now reads the FITS path selected in "FITS Display". Its small
header-only source description supplies image metadata and pixel extent without
requiring Analysis WCS, rest frequency or an Analysis file. The existing finite
maximum, physical FITS scaling and first-maximum tie behaviour are retained.
Other navigation coordinate transforms and "Where Am I ?" retain Analysis WCS.

Trusted startup disables Preferences > Editing > 3D Cursor > "Surface Project"
through `runtime.configure_cursor`. This is session-only, runs after preference
autosave is disabled, and restores the previous value on viewer unregister.
No launcher command or persistent user preference file needed rewriting.
Navigation, mode switching and stretch do not enable this option. The only
assignment back to its old value is explicit unregister cleanup.

`navigation.lock_cursor_to_slice` constrains the cursor's perpendicular coordinate
to the current original-index slice in "2D". XY fixes Blender Y to spectral index
times stretch, XZ fixes Blender Z to declination index, and ZY fixes Blender X to
RA index. The other two coordinates stay unchanged. Frame evaluation and stretch
changes update it immediately. The existing 50 ms runtime timer corrects placement
through Blender's native cursor tools. "3D" remains unconstrained. The constraint
is suspended when the current slice is unavailable. It follows the original slice
index in sparse exports, rather than treating the timeline frame as a channel.
Heightfield displacement does not redefine the underlying slice plane.

In "2D", Navigation's "XY", "XZ" and "ZY" buttons capture a single selected
region's evaluated world bounding-box centre before changing projection, then
select the nearest available slice through that centre. This also works when
pressing the current projection's button. No region or multiple selected regions
retain the previous frame-choice behaviour. Out-of-range centres select the
nearest available boundary slice. Zero stretch can recover a region's spectral
centre from the existing unflattened region snapshot. If such a snapshot does not
exist, the saved XY frame is retained. Existing "Lock projection" still takes
precedence over switching to a different projection.

## Checks and evidence

Evidence is under `work/stage10b/navigation-2026-10-13/`.

- [32 dedicated checks](../work/stage10b/navigation-2026-10-13/checks.json) passed
  in Blender 5.2.1 using a 60 × 8 × 10 synthetic contrast fixture and actual image
  geometry in all three projections. Display and Analysis files have different
  peaks. Checks cover peak independence, header-only Display use, console line
  overwrite/final counts, worker diagnostic filtering, frame 50, all cursor axes,
  3D freedom, live/zero stretch, single/multiple selection, same-projection
  recentering, sparse original channels, startup preference restoration and the
  levels completion redraw callback.
- [54 earlier M33 navigation checks](../work/stage10b/navigation-2026-10-13/m33-regression/checks.json)
  passed, including WCS inversion across coordinate conventions, cursor/field
  separation, peak extraction, actual operators, zero-stretch errors, save/reopen
  and re-registration. Outputs were rebased to preserve earlier evidence. Its
  old timeline-only fake manifest was supplemented with the actual M33 shape
  required by the new cursor-plane helper.
- [Visible trusted-startup and levels checks](../work/stage10b/navigation-2026-10-13/gui-checks.json)
  passed with seven assertions. The isolated saved preferences deliberately had
  "Surface Project" enabled. Trusted startup disabled it and subsequent actions
  left it off. The real data-level worker completed in approximately 1.1 seconds.
  No redraw call, mouse movement or input event was issued between starting it
  and capturing the resulting idle screen.
- Inspected [before levels](../work/stage10b/navigation-2026-10-13/levels-before.png),
  [updated while idle](../work/stage10b/navigation-2026-10-13/levels-after-idle.png)
  and [cursor on frame 50](../work/stage10b/navigation-2026-10-13/cursor-frame50.png).
  The changed fields and "Data levels ready" are visible on the idle screenshot.
  The GUI process used an asserted isolated config and exited after the checks.
- Syntax parsing passed for all 12 affected viewer modules. Narrow source search
  found no other code enabling "Surface Project". GPU error handling remains.

Test setup corrections: region-selection cases initially moved to planes outside
their region, causing Blender's existing slice visibility to deselect it. The
cases were adjusted to retain a visible selection; region visibility behaviour
was not changed. The first GUI script kept region references from before startup's
timeline editor swaps, so its context override failed. Resolving them after setup
corrected this. The initial failure is preserved as `gui-failure-initial.txt`.
An initial debug-flag injection produced native menu traces before startup cleared
the flag. The final normal-startup run omits that injection. Background blend saves
again logged inability to write the external thumbnail cache, while the saves and
assertions passed. No protected data or earlier blends were rewritten.

Limits: console overwrite was checked through captured output and console-line
simulation. No full-size import benchmark or interactive native-cursor dragging
was added. Native cursor correction can take one existing timer interval (50 ms).
Sparse exports select the nearest available slice, which may lie outside a small
region and hide/deselect it according to existing visibility rules. This second
set still needs Rhys's verification before acceptance.
