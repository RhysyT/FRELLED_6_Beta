# Current handoff — 2026-10-14

## Current scope and next action

Stages 10, 10a, 10b and 10c remain accepted. The first additional feature requested
before Phase 2 cleanup, [regional Sum flux](../FRELLED%206/docs/SUM_FLUX.md), is
implemented and checked. Rhys accepted the scientific and UX approaches and
confirmed console output. The automatic result dialog and final wrapping, ASCII
export and footer refinements are accepted. Rhys visually confirmed the expanding
"OK" button and small gap beside "Save results" in the normal viewer. Await the
second additional feature request before final cleanup. Neither roadmap was
edited. The [pre-flux handoff](CURRENT_ARCHIVE_2026-10-14_PRE_SUM_FLUX.md) preserves
superseded detail. External source is authoritative. Reopen Blender to import it.

## Sum flux and editable voxel maps

Implementation is `FRELLED 6/viewer/flux_sum.py` and `flux_sum_science.py`, dispatched
by `mapping.py`. "Cubes" streams Analysis voxel values within each evaluated
region's axis-aligned bounds. Rotated/noncuboid regions use their bounding boxes.
"Arbitrary" builds a BVH from evaluated geometry, including modifiers, and uses
the legacy three-axis odd-intersection majority rule. It tolerates some open meshes
and reports ambiguous open/non-manifold geometry. Native voxel coordinates ensure
spectral stretch cannot change membership. Spatial centres use x+0.5/y+0.5 and
spectral centres use integer channel indices. Surface centres are included.

Arbitrary produces one editable vertex-only mesh per region. "Voxels" is its
visibility button. The "Flux voxel map" dropdown provides existing Generate,
Select and Delete controls. Generate runs Arbitrary. Select makes the cloud active
for native Edit Mode. Object Mode uses a depth-tested GPU point display, while Edit
Mode uses Blender's vertices. The point overlay is for viewport use, not final
renders. Alt+B filtering is implemented but not separately GUI-tested. Generation
preserves selected regions and makes them wireframe. The existing 1,000,000-vertex
budget applies. Batch failure preserves previous clouds/results.

"Recalculate" uses selected clouds or clouds of selected regions. It reads current
world vertex positions, rounds to voxels, excludes outside/nonfinite positions and
counts duplicate vertices once. Counts are reported. Manual transforms affect
sampling. Stretch changes preserve the sampled coordinates, including zero and
restoration. As for regions, edits while collapsed are discarded on restoration.
Calculating requires positive stretch. Owner pointers, clouds, results and
visibility survive saving/reopening. Region deletion removes its clouds.

"Flux results" opens automatically after successful flux calculations and voxel-map
generation. Its reopen button remains visible below "Sum flux", disabled when the
selection has no saved results. It shows raw sums, spectral integrals, Gaussian/top-hat corrections,
counts, metadata notes and timestamps. It displays at most two selected results.
Full results persist on regions/clouds and in per-region map histories. Text wraps
to the available popup width. "Save results" exports the displayed snapshot as
plain ASCII, defaulting to `Regions/<region>_SumFlux.txt`. The footer has a native
"OK" dismissal that expands beside "Save results", with a small gap and no
"Cancel" button. The panel shows the Gaussian value or per-pixel Jy total.
Console output remains detailed.

The legacy code already used BMAJ/BMIN, not a hardcoded Arecibo beam. New factors
use positive finite header beam dimensions and the celestial WCS pixel-area
determinant, including rectangular/skewed pixels. This is the projection-plane
area at the reference pixel, not varying spherical area across wide fields.
Channel widths come from spectral boundaries in the selected Analysis convention,
including nonlinear conversions. Jy/beam becomes Jy, mJy scaling is retained,
Jy/Jy-per-pixel avoids double correction, and K/unknown units retain their meaning.
M33's "Data Value" never becomes Jy by assumption. Missing/invalid beam metadata
or a BEAMS table yields unavailable corrections with notes. Per-channel beam
integration is not implemented. Accepted FITS header edits are used immediately
on calculation. Existing clouds/results remain snapshots until recalculated or
regenerated.

Validation: 77 background Blender assertions and six native GUI assertions passed.
Checks included independent small M33/NGC2903 sums, units, channel-edge widths,
header overlays, CD skew, compressed/singleton cubes, analytic/open/rotated meshes,
modifiers, manual edits, stretch, batch rollback, save/reopen and cleanup. Point,
hidden-point, Edit Mode and result-dialog screenshots were inspected. A dialog
context error caught in GUI testing was corrected. Evidence is under
`FRELLED 6/work/flux-sum/`, with `latest-run.txt` locating the final API run and
`gui/` containing screenshots and checks. Details/limits are in the feature report.
The automatic-dialog correction passed 19 further native GUI assertions covering
all four calculation paths, busy-state restoration, fresh regional results when
an old cloud is also selected, manual reopening and failed calculations. Evidence
is in `work/flux-sum/gui-autopopup/`. The original GUI test had opened results
explicitly and therefore missed the production invocation gap.

## Retained FITS header editor and operation histories

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) remains in
`viewer/header_editor.py` and `fits_headers.py`. The separate native Properties
window has editable Keyword/Value/Comment rows, Add new, Cancel, Revert and Accept.
Drafts stay isolated until Accept. Accepted edits are scene/source-specific and
persist in saved viewers. Title-bar closing discards only an unaccepted draft.
Revert reloads the disk header. Coordinates and scientific operations read the
accepted overlay. Display readers remain separate. Existing axes need Redraw,
and maps/spectra need regeneration after relevant header changes.

"Save modifications" streams replacement header bytes and unchanged payload to
an atomic destination. Structural/scaling edits require confirmation. The exact
header writer bypasses Astropy dimensional repairs, retaining even deliberately
incorrect dimensions. Such edits can prevent analysis or make files unreadable.
Ordinary derived maps retain calculated dimensions. Earlier header checks and
evidence remain in the linked feature report.

[Region operation histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) remain
in `Regions/<region>_maps.json` and `<region>_queries.json`, alongside Mbspect.
They append timestamps, operations and settings, including accepted headers.
Renaming/deleting a region retains previous history. Atomic writes retain corrupt
history and warn without cancelling the primary operation. Live appearance edits
and automatic previews do not log.

## Retained architecture and limitations

Main-axis line width remains independent of region axes. Navigation Auto defaults
off, with slice locking taking precedence. Help windows/templates and the external
Sparse factor label remain accepted. Mapping help now covers Sum flux. Other
unfinished help sections retain PLACEHOLDER text.

External Python under `FRELLED 6/viewer/` is authoritative. Launchers preserve
preferences/keymaps and enable trusted project scripts. Coordinates/Navigation use
the right TOOLS region (N), other panels the left UI region (T). The empty viewer
stores 400-pixel right and 509-pixel left regions. Older viewers may need widening.
The first axes redraw after changing Analysis FITS preserves an existing XY layout.
Selection outlines, Display peak navigation, sparse-plane cursor locking, movable
planar maps, image packing and scoped Alt+B clipping remain accepted.

Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region coordinate format remains. Baseline
masks do not exclude FITS voxels. Pre-Hanning records earlier smoothing without
resampling. Position-fitting uncertainty and existing WCS/beam/library limits
remain documented in their reports. Supplied FITS data, reference exports, legacy
installations, earlier viewers and normal preferences were preserved.
