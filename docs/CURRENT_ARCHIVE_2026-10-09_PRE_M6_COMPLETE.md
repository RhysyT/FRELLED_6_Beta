# Current handoff — 2026-10-08

## Current scope and next action

Stage 10 **M6's second refinement pass is implemented and checked**. Rhys
positively reviewed the core workflow and first refinement.
**Next: Rhys's review of the aligned controls and output replacement.** M7 has not begun. M0–M5 and Stage 9
remain accepted. See the [Miriad Roadmap](MIRIAD_ROADMAP.md) for the contracts and
[M6 report](../FRELLED%206/docs/SPECTRAL_CONTROLS.md) for behavior, implementation
and evidence. The [pre-refinement handoff](CURRENT_ARCHIVE_2026-10-08_PRE_M6_REFINEMENTS.md)
preserves the original M6 checks. The [pre-alignment handoff](CURRENT_ARCHIVE_2026-10-08_PRE_M6_ALIGNMENT.md)
preserves the first refinement.

Restart the viewer using its usual `Open_*.cmd` launcher, then open **FITS Analysis
→ Spectral analysis**. Select regions and use **Quick** or **Full**. Existing viewer
blends load external source. No master blend was rewritten.
Suggested review: aligned rows, position separation, overwritten filenames and
region renaming through FRELLED.

## M6 implementation and behavior

Authoritative modules are `viewer/spectrum_controls.py` (pure request adapter),
`spectrum_ui.py` (saved controls/results and lifecycle) and `spectrum_job.py`
(external worker, staging and recovery), with `spectrum_outputs.py` for hidden
identity and output renaming, under the inner `FRELLED 6` directory.
The science module accepts an optional Analysis coordinate adapter. Numerical
algorithms and the historical standalone request path remain unchanged.

The panel retains the legacy grouping, with Beam weighting defaulting to Point.
X Default follows the Analysis convention, rest-frequency conversion and units,
including Pixels and Redshift. Explicit Channel is one based. X Auto uses the
region centre velocity ±2000 km/s and converts to the selected X convention.
Analysis clips to available channels, but plots retain the entire requested X
limits, leaving outside space blank. "Range" means region centre ± the entered
half-width, as Rhys explicitly chose. Auto/Range are exclusive. Neither selected
exposes endpoints. Velocity
conversions use the selected/Analysis/native velocity convention where available,
otherwise optical velocity. Frequency uses the Analysis rest-frequency units.
Spatial centres remove display half-pixel offsets. Spectral centres do not.

Y Auto now uses median minus two MAD-derived noise sigmas, with 10% upper headroom
and finite constant-spectrum padding, in automatic plots and Qt. Manual Blender Y
uses native intensity units. Qt fields retain displayed SI units. Profile Auto uses
region spectral bounds. Mask Auto intersects projected region triangles with the
clipped extraction rectangle, including transformed/concave footprints. Independent
"Mask target profile" defaults on with a 50 km/s margin. Manual pairs are
additive and parsed without executing code. Masks exclude baseline samples, not
profile measurements or FITS voxels. Modifiers must be applied.

Hanning offers Off and compatible odd lengths 3–15. Width zero derives positive
odd widths rounded down per spatial dimension. An explicit positive odd width
applies to both. The Baseline text field follows MBSPECT signed orders: default
`-1` fits/subtracts degree one, positive values fit without display subtraction,
`-0` subtracts a constant, `0` fits a constant, and blank disables fitting. Old
settings migrate on load. Position fitting defaults off with three-pixel tolerance.
Compact rows share aligned control/value columns and pair axes/weighting,
Hanning/baseline and width/posfit. Plot descriptions show original RA/Dec and
"Fitted" coordinates, then spherical sky separation on a third line. Qt's
sexagesimal toggle defaults on, with arc separation, and switches both to decimal
degrees without altering measurements.

Submissions snapshot source identity, region geometry and settings. Selection or
setting changes cannot relabel a result. Explicit FRELLED renaming updates names
and paths. Jobs run in a contained Windows process
with per-region progress/errors and cancellation. One job/preview is active at a
time. New Quick/Full outputs use `Mbspect/<region>/Results/` for scientific text
and PNG/PS only, and `Diagnostics/<run>/` for everything else. Filenames include
only the region name, replacing the last run. Quick removes obsolete Full spectra,
and changing plot mode removes obsolete automatic plots. "Open results folder" and Qt Save As use the chosen
region's Results folder. Both "Graphical + PNG" and "Graphical + Postscript" save
files and open live previews. Earlier folders remain untouched. Private staged outputs
commit per region with recoverable previous versions. Cancellation retains commits
and rolls back unfinished replacements/deletions. A hidden region/identity lookup
beside Results supports FRELLED rename of folders, products and saved paths.
Close the job/preview before renaming. Native renaming and filesystem undo are
outside this contract. Older run-ID science files are retained. Load/unregister cancels owned processes. Windows handle ownership also
terminates the worker when Blender exits. Results reconcile on reopening a blend.

"Cursor to fit" and "Move to fit" use the accepted sky fit and maximised W50 line
centre, explicitly confirmed by Rhys for both actions. Missing W50 rejects the
action. Source identity is checked. Move translates the original region, tracked
across renaming, preserving size/orientation/selection. No new marker is created.
Existing markers remain supported. Scientific
completion remains separate from preview failure/closure. Graphical windows
identify their run and show original region/request settings.

## Checks actually run

**362 targeted checks passed in the second refinement:** 84 controls, 69 refinement,
44 Blender lifecycle and 165 M5 checks. Coverage includes angular separation,
clean overwrite, obsolete-product removal, rollback restoring previous files,
hidden lookup, batch name exchanges, occupied-folder rejection, FRELLED rename,
W50 actions, persistence, cancellation and registration cleanup.
The original 715-check pass, including M2/M3 numerical regressions and supplied
M33/NGC2903 checks, remains documented in the pre-refinement handoff. Numerical
extraction/fitting algorithms were not changed by this refinement.

The isolated Windows Blender/Qt run verified continuing UI timer callbacks,
completion while the preview stayed open, Move, combined PNG output and preview
closure. Compact Auto/Range/manual panel states and scientific plot PNGs were
reviewed with shared columns. Narrow sidebars can shorten labels. The previous
real Qt regression checked five historical regions and coordinate toggling.
Paths and test-iteration failures are in the M6 report.

Older temporary-folder sandbox failures recurred in M2–M4 tests. Approved execution
outside the sandbox passed, without ACL changes. A background-save thumbnail
permission warning did not prevent test-blend save/reopen. GUI checks used isolated
preferences. The existing Qt shutdown ResourceWarning recurred without a failed
preview check or surviving test window.

## Accepted science and remaining limits

AGES formatting remains separate from readable terminal reports. Quick saves
inputs/provenance, Full adds measurements/residual spectrum. Rejected fits remain
failures. The legacy large-position-error path provides terminal-only diagnostic
measurements at original coordinates, never successful AGES products. Accepted
historical spectral discrepancies remain 0.000104–0.000361% of peak. Rhys rejects
guessed blanket 1% criteria.

Existing limits remain: separable equatorial WCS, required beam metadata, circular
Point beams, unrotated spatial axes for fitting, possible FITS memory materialization,
high-degree polynomial cancellation and unknown historical library versions. The
Blender adapter requires displayed longitude/latitude/spectral axis order. Quick
plot arrays remain in the worker's memory. Saved summaries reopen, but old plot
windows require rerunning analysis. Publication assumes the local Windows filesystem.
Arbitrary power-loss/network-filesystem durability is not claimed. M7 improved
fitting, wider Stage 10 UI work and the Sum flux placeholder remain deferred.
