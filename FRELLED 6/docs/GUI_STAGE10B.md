# Stage 10b — first refinements, 12 October 2026

This implements Rhys's first Stage 10b request. Stage 10a remains accepted.
The roadmap is unchanged. This is not completion of the larger Stage 10b.
Rhys accepted every item in this first set on 13 October 2026. The next request
is documented in [Stage 10b console and navigation refinements](NAVIGATION_STAGE10B.md).

## Axes

`coordinates.nice_step` now rounds sub-second RA intervals in time seconds,
using decimal multiples of 1, 2 and 5. Previously the degree-based fallback
could yield 0.12 seconds. Sub-second RA labels retain only the decimal places
needed for the chosen step (for example `01:34:02.0`, `01:34:02.1`).
The existing choices and formatting for intervals of at least one second,
declination and other coordinates are retained. Model version 5 invalidates
the old scientific cache when axes are next redrawn.

The shared whole-cube/region axes renderer measures Blender's font bounds after
body, size and alignment evaluation. Each tick label's nearest edge is placed
half a major tick length beyond the tick tip. Titles follow the measured outer
label extent with the same extra gap. Thus enlarged labels do not consume the
gap or collide with their own titles. Each horizontal RA run is checked for
overlapping measured intervals along the axis. A crowded run rotates 90 degrees,
with centred alignment, and shrinking the text restores horizontal alignment
when it fits. Tick positions and intervals do not change with text size.
This addresses adjacent labels on the same RA edge, not arbitrary projected
collisions in oblique views or collisions caused by extreme declination sizes.

When FITS display is hidden, explicit axes redraw can use every principal
projection. Previously the available exported FITS projections constrained
the redraw even with the images hidden. Cached redraw still reuses objects and
avoids unnecessary science/geometry work when specifications and view agree.

## Busy controls and console

`operations.py` provides one shared busy state across display jobs, mode builds,
survey downloads, basic imports, advanced catalogue jobs, spectra, source lookup
and renders. `ui_style.py` propagates that state through FRELLED panel drawing,
disabling properties, operators and interactive templates. Plain status text
remains readable. Existing cancellation controls remain available. Operator
dialogs and native Blender property editors are outside this panel guard.
No additional Load data or advanced-query-specific audit was performed.

Long blocking map generation, FITS exports, peak finding and region import/export
paint a disabled interface and progress message before running, restoring the
state in `finally`, including on failure. These operations remain synchronous.
The progress message does not make them cancellable or supply percentage updates.
Rapid axes redraw remains unchanged. Native redraw timing reports from this
pre-operation paint are suppressed, preserving other printed diagnostics.

`fits_warnings.py` suppresses Astropy's routine `FITSFixedWarning` repair notices
and the specific invalid floating-point `BLANK` verification warning. Other
warning categories and verification errors remain available. The shared policy
also covers direct scalar-worker imports. WCS contexts which deliberately capture
warnings reapply the policy after `simplefilter('always')`, preventing benign
repairs from reappearing as FRELLED notices. Developer controls to restore these
messages are deferred as requested.

## Free planar maps

Repeated `restack` calls have been removed from map, flux-contour and survey
updates. New planar maps retain rear-boundary placement and use unoccupied depth
layers. Initial ordering places surveys behind the other products. Subsequent generation and
deletion do not move existing maps. Spectral stretch now scales their actual
chosen depth, retaining user X/Z translation. A stored unflattened depth supports
zero-stretch round trips. Existing saved maps are adopted at their saved position
on startup without restoring the former boundary lock. Rear depth remains
provenance rather than a continuously enforced constraint. In-place renzograms,
isosurfaces, segmentation and region-axes geometry were not changed by this fix.

## Validation and limitations

- [Dedicated checks](../work/stage10b/checks.json): 39 passed in Blender 5.2.1.
  Includes decimal RA steps, label precision, rotation/restoration, measured gaps
  in all principal projections, hidden-FITS actual redraw operator, real FLUX
  generation, distinct initial depths for successively generated products without
  moving earlier maps, free translation through repeated updates, spectral stretch and
  zero round trip, saved-position adoption, all worker busy states, cancellation,
  error cleanup and unregister restoration. Unrelated warnings remained visible.
- [M33 regression](../work/stage10b/axes-regression/checks.json): previous axes
  acceptance checks passed, including cached redraw/resource reuse, pending
  science settings, fixed 2D layouts, nearest RA boundary, sparse declination
  slice indexing and saved layout restoration. Outputs were rebased to a new
  Stage 10b directory, preserving earlier evidence.
- Inspected [horizontal RA](../work/stage10b/axes-horizontal.png),
  [vertical RA](../work/stage10b/axes-vertical.png) and the M33 front render.
  Inspected [idle panels](../work/stage10b/analysis-idle.png),
  [disabled panels](../work/stage10b/analysis-busy.png) and
  [actual blocking map operation](../work/stage10b/map-operation-busy.png).
  Visible checks used an asserted isolated config, disabled preference autosave
  and a task-owned Blender process which exited. Final GUI error log is empty.
- Syntax parsing passed for the 19 affected viewer source modules.

Initial test corrections: the first overlap fixture used text too small to clash,
the region fixture needed a `Prefix_001` name, and the first decorator on a native
operator failed Blender's required two-argument signature. A native two-argument
entry point now delegates to the guarded method. Visual-script fixes corrected
Blender collection membership, camera orientation and landscape orthographic
framing. The initial blank/clipped render attempts were test setup failures.
Background save checks logged inability to write Blender's external thumbnail
cache. Their blend saves and assertions passed. The inherited M33 test also emitted
its existing Blender 6.0 `World.use_nodes` deprecation notice. These are unrelated
to FITS repair suppression. Detailed command output is retained in the Stage 10b
work directory and `work/stage10b-check.log`.

The numerical scientific map algorithms were unchanged. Initial placement was
checked with FLUX, PEAK and MOMENT1 maps. Free depth was exercised
through the generated FLUX map and the shared planar transform path, rather than
downloading every survey family or regenerating every contour variant. Full-size
interactive performance and arbitrary camera-angle text collisions were not
benchmarked. This first part was accepted following Rhys's own visual and functional checks.
