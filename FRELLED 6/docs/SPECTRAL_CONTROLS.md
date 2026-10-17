# M6 — Spectral controls and job lifecycle

M6 complete, 9 October 2026. Rhys positively reviewed the workflow, refined GUI,
angular separation and clean output names, and authorised completion after the
final tooltip/alignment pass. That pass is implemented and checked. M7 is not included.

## Using the controls

Restart the viewer with its usual `Open_*.cmd` launcher. External Python remains
authoritative, so existing viewer blends need no master-file migration. In
**FITS Analysis → Spectral analysis**, select one or more regions and choose
**Quick** or **Full**. Selection is captured when the button is pressed.

Quick saves the historical input file and native provenance. Full additionally
saves the combined AGES logspec measurements and residual spectrum. Both can use
Graphical, PNG, Postscript, Graphical + PNG, Graphical + Postscript or Run (no plotting).
The combined modes save a file and open a live preview. Graphical opens one separate Qt window after
the batch, containing successful regions. None loads no plotting backend.

New Blender runs write directly to `FRELLED 6/Mbspect/<region>/Results/`: only
scientific `.txt` files and requested PNG/PS spectra. Filenames are simply
`<region>_mbspect.txt`, `<region>_logspec.txt` (Full), `<region>.png` or `<region>.ps`.
Rerunning replaces these products. Quick removes the previous Full spectrum,
and switching plot modes removes obsolete automatic PNG/PS files. Users are
responsible for preserving science products they want to keep. Earlier files
generated with run IDs are left alone. Original region labels remain in plot
titles and AGES comments. Everything else goes under
`Mbspect/<region>/Diagnostics/<run>/`. Shared batch requests, status and logs
live in the first selected region's Diagnostics run folder. Per-region analysis
records are in its `analysis` child. Failed analyses publish no science products.
"Open results folder" opens the chosen result's Results folder. Qt Save As starts
there too, remembering subsequently chosen destinations separately per region.
Earlier output folders are retained and still reopen. Standalone CLI output
layout remains backward compatible, while supporting both new combined modes.

A hidden `.<region>_<identity>.region.json` lookup lives beside Results and
Diagnostics. Windows also marks it hidden for Explorer. FRELLED's region rename
action moves the folder, renames its products and updates diagnostic and saved UI
paths. Batch renames can exchange names. An occupied destination is rejected
before changing anything. Close the spectral job/preview before renaming. Native
Blender renaming is outside this contract. Filesystem renaming is not reversed
by Blender's object undo. A recreated region using the same name replaces the
science files and becomes the lookup owner.

The panel reports progress by region, with individual success/error rows. Choose
a result row to inspect its original region/settings and fit actions. Changing
selection, native region names, Analysis settings or current controls does not
relabel an existing result or modify an in-flight request. Explicit FRELLED
renaming updates the saved result's name and paths. While the job or its plot
window is open, close it before starting another spectral job. Blender remains
available for other interaction. "Cancel / close plot" stops the owned process
and retains completed regions. It also closes a completed job's preview without
changing scientific completion.

## Defaults and scientific conventions

- Beam weighting defaults to Point. Sum and Average retain the accepted M2
  estimators and beam requirements.
- X axis Default uses the Analysis convention, rest-frequency conversion and
  units. Frequency uses the units of the Analysis rest-frequency field. Channel
  is explicitly one based. Analysis Pixels is zero based. Analysis Redshift is
  also supported through Default. Native scientific CLI requests retain their
  earlier MIRIAD coordinate semantics.
- X Auto uses the region centre velocity ±2000 km/s, converts the endpoints into
  the selected X units and applies the accepted channel clipping rules to analysis
  only. Plots retain the complete requested X limits, leaving space outside the
  available channels blank. It uses
  the selected velocity convention, otherwise the Analysis velocity convention,
  otherwise a native velocity convention if available, otherwise optical
  velocity. The same rule converts the profile-exclusion margin. "Auto" and
  "Range" are mutually exclusive. Range takes a half-width in selected X units
  and always centres on the region's spectral centre. With neither selected,
  enter minimum/maximum. Rhys explicitly chose the half-width interpretation.
- Y Auto uses median minus twice `1.4826022185 × MAD` as the lower bound and 10%
  of the range above the maximum. Constant spectra receive symmetric finite
  padding. This now also drives the Qt "Automatic Y limits" button. It can clip
  negative noise excursions below that robust lower bound, as intended. Manual
  Blender Y values use native intensity units. Qt Y fields use the displayed SI
  prefix, as in M5.
- Profile Auto converts the target's spectral region bounds. Mask Auto adds the
  spectral bounds of other regions whose projected sky meshes intersect the
  actual, clipped extraction rectangle. Projected triangles account for rotations,
  scaling, concavity and disconnected parts, rather than only a bounding box.
  Modifiers must be applied before submission. Boundary contact counts as overlap.
- "Mask target profile" is independent of Mask Auto and defaults on, with a
  50 km/s margin on either side. Manual masks are additive, including when Auto
  is enabled. Enter `[500, 700], [1500, 1723]` in X-axis units. Parsing never
  executes code and rejects malformed, reversed, equal or non-finite limits.
  These are baseline exclusions. They do not mask FITS voxels or automatically
  remove profile measurements.
- Hanning offers Off (zero) and audited lengths 3, 5, 7, 9, 11, 13 and 15. Width
  zero derives each positive odd spatial width by rounding down from the region
  extent, with a minimum of one. A supplied width must be positive and odd and
  applies to both sky dimensions. Position fitting defaults off, with the accepted
  three-pixel radial tolerance when enabled. Rhys explicitly confirmed retaining
  Width 0 for region size and positive odd explicit widths on 9 October. MBSPECT
  itself defaults to 1 and rejects 0. The compact Baseline dropdown uses
  MBSPECT signed orders: `-1` (default) fits and subtracts a first-order baseline,
  positive orders fit without subtracting from the plot, `-0` subtracts a constant,
  `0` fits a constant without display subtraction, and Off disables fitting.
  Only integers from -10 to 10 are supported. Non-integers/out-of-range entries
  previously failed validation, so the final pass offers only valid choices.
  Old saved signed text/blank properties migrate to the dropdown. Measurements
  still use baseline-subtracted values whenever fitting is enabled.

Plot descriptions include original RA/Dec and, when enabled and accepted, fitted
RA/Dec under the shorter "Fitted" label. A third description line gives spherical
angular separation, in degrees/arcminutes/arcseconds or decimal degrees according
to the Qt "Sexagesimal coordinates" toggle (default on). Unavailable/rejected
fits have unavailable separation. Toggling does not modify results. Display choices persist per region
during that window's session. The description has its own visibility toggle.
The Blender panel groups axes/weighting, ranges, masks, Hanning/baseline and
width/posfit on compact rows with shared label, control and value columns.
Auto/Range has the same combined width as Y/Mask/Profile Auto, Hanning and Width.
Range, paired endpoints and the mask/margin fields share the right-hand column.
Plot and Comment start at the same column as Width and span the remaining width.
Comment's placeholder is "Leave insulting remarks here", without saving that text.
The inline labels "Weighting" and "Width" retain
their flux-reconstruction and spatial-width descriptions in the property tooltips.
Weighting and X-axis tooltips have headers with individual choice descriptions
on a separate line. Y Auto uses the requested simple wording. Mask Auto says
"this region's extraction box in projection", as agreed because Width can change
the extraction footprint. Quick and Full have distinct save-product tooltips.
Posfit fits a 2D Gaussian plus constant to the raw channel-summed profile map.
Its fit does not use the Point/Sum/Average choice, so Rhys agreed to omit position
fitting from the Weighting header. These wording changes do not alter the algorithms.

Spatial region centres lose the display half-pixel offset before extraction.
Spectral region coordinates already use zero-based channels and receive no half
pixel shift. The displayed cube must have longitude, latitude, then spectral
axes. Ordinary CLI spectral-first support is unchanged. Headers missing a rest
frequency can use the Analysis rest value in memory. Supplied files are untouched.

"Cursor to fit" and "Move to fit" require a successful, accepted sky fit and an
available maximised W50 line centre. Rhys explicitly chose W50 for both actions.
The centre is converted through the saved Analysis convention into a channel,
including frequency, redshift and pixel axes. Missing W50 is an error, not a
fallback to the old spectral centre. Actions reject a changed Analysis source.
Move translates the original region in world coordinates, preserving its size,
orientation and selection. A saved identity handles renaming and rejects a
missing/ambiguous original region. Constrained regions cannot be moved by this
action. Undo is supported by the operator. No fit marker is created. Previously
created markers are retained and continue to follow stretch.

## Implementation and lifecycle

- `viewer/spectrum_controls.py`: pure validation, coordinate adapter, width/range
  construction and projected footprint intersections.
- `viewer/spectrum_ui.py`: saved Scene properties, results, operators, polling,
  immutable snapshots, fitted-position actions and load/unregister cleanup.
- `viewer/spectrum_job.py`: contained external worker, atomic progress/status,
  per-region failure isolation, output staging and recovery.
- `viewer/spectrum_outputs.py`: hidden region identity, batch output renaming and
  path relocation. `regions.py` connects this to FRELLED's rename action.
- Small hooks in `viewer/__init__.py` and `ui.py` register the controls and update
  markers. `spectrum_science.py` accepts an optional Analysis coordinate adapter.
  `spectrum_ages.py` names native pixel/redshift axes. The standalone legacy path
  and its numerical algorithms remain unchanged.
- `spectrum_plot.py` provides robust Y Auto. `spectrum_plot_window.py` labels its
  status bar with the request settings and integrated windows with their run ID.
  `spectrum_worker.py` exposes accepted positions and measurements in per-region
  status, needed for W50 actions.

The Windows process group owns the worker and its Qt window. Normal cancellation,
loading another blend and unregistering stop that group. Closing/crashing Blender
also closes its owning handle. Each region writes inside a private `.pending-*`
directory and commits with a diagnostics-directory rename. Science files are
published by atomic replacement on the same local filesystem. A publication
ledger and private hard links preserve the preceding files until commit.
Recovery restores overwritten/deleted products and removes new pending products
after proving ownership against the staged files. After commit, private copies are removed,
leaving diagnostics separate from science. Already
committed regions survive cancellation. Status reconciliation finds commits made
just before termination and labels remaining regions cancelled/interrupted.
An unreadable output location clears the job slot and reports the error.

Settings and result summaries are saved in the blend. The saved run directory is
reconciled on reopen. Scientific completion is recorded before the preview event
loop. Preview failure is reported separately. Detailed logs, submitted settings,
mask contributors, coordinate units and source identity remain in each run.

## First refinement validation (historical)

Scripts and evidence:

- `tools/check_spectrum_controls.py`: **84 standalone controls checks**, including
  independent geometry expectations, seven Analysis conventions, ascending and
  descending axes, parser rejection, native-radio Auto limits, missing header
  rest frequency, both supplied M33 and NGC2903 cubes, Quick/Full batches,
  collisions, changed input and cancellation publication recovery. Latest count
  and exact evidence directory are in `work/spectral-controls/science-check.log`.
  Latest evidence: `work/spectral-controls/science-2b9c7d95c1/checks.json`.
- `tools/check_spectrum_refinements.py`: **54 refinement checks**, covering position
  descriptions, full X limits without invented channels, signed baseline settings,
  region-centred Range, W50 conversions, both combined plotting modes, clean
  Results/Diagnostics folders, preserved history, collisions and publication
  recovery. Evidence: `work/spectral-controls/refinements-0e92989c4f/checks.json`.
  Sexagesimal/decimal plot PNGs in that folder were visually inspected.
- `tools/check_spectrum_integration.py`: **40 background Blender checks**,
  including nonblocking submission, immutable identity after selection/settings
  changes, a real synthetic fit, W50 cursor/move actions, renamed owner identity,
  unchanged region size/orientation/selection, signed baseline fields (including
  saved negative zero), exclusive Auto/Range, stretch, save/reopen,
  cancellation before startup and after partial completion, unexpected exits,
  unavailable status, load cleanup and registration/unregistration. Evidence:
  `work/spectral-controls/blender-97da7ba7c6/checks.json`.
- `tools/check_spectrum_gui.py`: isolated real Windows Blender/Qt run. Timer
  callbacks continue while the worker runs and the preview remains open. The
  Move action and explicit preview closure preserve completion. The combined PNG
  is saved in the clean Results folder. Auto/Range/manual states were captured
  in `work/spectral-controls/gui-refinements/` and visually reviewed. A few labels
  were shortened for the narrow sidebar, with tooltips retaining full descriptions.
- **120 M4 + 165 M5 regressions passed again after refinement**, giving 463
  targeted checks including the three suites above. Summaries are in
  `work/spectral-controls/{m4-refinements,plot-regression}.log`. The initial M6
  implementation also passed 173 M2 and 141 M3 checks. The refinement does not
  change extraction/fitting algorithms, so those were not rerun.
- `tools/check_spectrum_saved_viewer.py` reopened the existing trusted development
  master read-only and verified that its startup registered M6 without migration.
  Evidence: `work/spectral-controls/saved-viewer.json`.
- The real Qt desktop regression exercised five successful historical regions,
  window exposure, region selection, Quick output and closure. Its screenshot
  and coordinate toggling were inspected at
  `work/spectral-plotting/desktop-b26df79a68/{window,window-decimal}.png`.

The old temporary-directory sandbox restriction recurred in M2–M4 tests. They
passed when rerun with approved execution outside the sandbox, without changing
ACLs. Background Blender saving reported a denied external thumbnail write but
the test blend saved and reopened successfully. The isolated desktop tests used
their own saved preferences. The existing Qt shutdown garbage-collection
ResourceWarning recurred without a failed check or surviving window.

## Second refinement validation

**362 targeted checks passed:** 84 controls, 69 refinements, 44 background Blender
and 165 M5 plot checks. Evidence respectively:
`work/spectral-controls/science-96fa482deb/checks.json`,
`work/spectral-controls/refinements-93cf288ed7/checks.json`,
`work/spectral-controls/blender-9082940f00/checks.json`,
`work/spectral-plotting/checks-c507427397/`. Logs use the
`work/spectral-controls/alignment-` prefix. Checks cover the third description
line, coordinate toggle, clean replacement, obsolete-product removal, recovery
of overwritten and deleted products, hidden lookup, occupied-folder rejection,
batch name exchange, shared batch records outside moved folders and explicit
FRELLED rename with saved result paths.
Extraction and fitting algorithms and AGES serialization were not changed.

The isolated desktop run captured Auto/Range/manual states in
`work/spectral-controls/gui-alignment/`. It verified live-preview completion,
Move, closure and combined PNG output. Saved sexagesimal/decimal plots in
`work/spectral-controls/refinements-e9539369ae/` were inspected, along with the
aligned manual controls. Narrow sidebars can still shorten labels.
The first isolated-preferences attempt omitted the config directory and Blender
attempted its normal preferences path, where the sandbox denied the write. No
normal preferences were saved. The test now asserts the config folder exists.
A subsequent GUI iteration timed out after a provisional identity-collision
guard rejected the recreated test region. That guard was removed to respect the
requested replacement by name, and the final desktop run passed.

## Final tooltip/alignment validation

`tools/check_spectrum_integration.py` passed **54 background Blender checks**,
including signed-order dropdown choices, rejection of non-integer/out-of-range
choices, migration of old signed text, persistence of "-0" and the existing
worker/fit/rename/cancellation lifecycle. Evidence:
`work/spectral-controls/blender-d0b94c7c6d/checks.json` and
`work/spectral-controls/final-tooltip-integration.log`.
The isolated desktop run in `work/spectral-controls/gui-tooltips/` verified
field alignment, the comment placeholder, enum tooltip header/choice display,
and the preview/Move/closure lifecycle. Final source changes are UI wording,
layout and the validated Baseline choice adapter. Width, extraction, Gaussian
position fitting, masks and numerical baseline algorithms remain unchanged.

## Remaining limits and acceptance

Rhys positively reviewed the layout, position separation and science filenames,
and authorised M6 completion after these final changes. M6 is complete. Existing scientific limits
remain: separable equatorial WCS, required beam metadata, circular beams for
Point, original legacy fit guards, and memory materialization during fitting.
Graphical Quick keeps plot arrays in its worker only, so closing/reopening the
blend preserves the result summary but does not reopen an old plot window.
Run again to regenerate the preview. Arbitrary filesystem failure/power-loss
durability and network-filesystem publication are not claimed. M7 fitting
refinements remain separate work requiring authorisation.
