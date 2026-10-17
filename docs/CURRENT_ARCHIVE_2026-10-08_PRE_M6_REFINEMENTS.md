# Current handoff — 2026-10-08

## Current scope and next action

Stage 10 **M6 is implemented and automatically checked**. Rhys requested it after
accepting M5. **Next: Rhys's end-to-end review of the integrated spectral workflow.**
M6 is not yet user-accepted. M7 is separate and has not begun. M0–M5 and Stage 9
remain accepted. See the [Miriad Roadmap](MIRIAD_ROADMAP.md) for the contracts and
[M6 report](../FRELLED%206/docs/SPECTRAL_CONTROLS.md) for behavior, implementation
and evidence. The [pre-M6 handoff](CURRENT_ARCHIVE_2026-10-08_PRE_M6.md) preserves M5.

Restart the viewer using its usual `Open_*.cmd` launcher, then open **FITS Analysis
→ Spectral analysis**. Select regions and use **Quick** or **Full**. Existing viewer
blends use external source automatically. The trusted development master was
reopened read-only and its M6 registration checked. No master blend was rewritten.
Suggested user review: defaults and overlapping regions, manual/symmetric ranges,
Quick/Full products, cancellation, mixed-success batches and accepted fit actions.

## M6 implementation and behavior

Authoritative modules are `viewer/spectrum_controls.py` (pure request adapter),
`spectrum_ui.py` (saved controls/results and lifecycle) and `spectrum_job.py`
(external worker, staging and recovery), under the inner `FRELLED 6` directory.
Small registration/stretch hooks connect them to the viewer. The existing science
module accepts an optional Analysis coordinate adapter. Numerical algorithms and
the historical standalone request path remain unchanged.

The panel retains the legacy grouping, with Beam weighting defaulting to Point.
X Default follows the Analysis convention, rest-frequency conversion and units,
including Pixels and Redshift. Explicit Channel is one based. X Auto uses the
region centre velocity ±2000 km/s, converts to the selected X convention and clips
analysis to the cube. Manual X offers endpoints or centre/half-width. Velocity
conversions use the selected/Analysis/native velocity convention where available,
otherwise optical velocity. Frequency uses the Analysis rest-frequency units.
Spatial centres remove display half-pixel offsets. Spectral centres do not.

Y Auto now uses median minus two MAD-derived noise sigmas, with 10% upper headroom
and finite constant-spectrum padding, in automatic plots and Qt. Manual Blender Y
uses native intensity units. Qt fields retain displayed SI units. Profile Auto uses
region spectral bounds. Mask Auto intersects projected region triangles with the
clipped extraction rectangle, including transformed/concave footprints. Independent
target-profile exclusion defaults on with a 50 km/s margin. Manual pairs are
additive and parsed without executing code. Masks exclude baseline samples, not
profile measurements or FITS voxels. Modifiers must be applied.

Hanning offers Off and compatible odd lengths 3–15. Width zero derives positive
odd widths rounded down per spatial dimension. An explicit positive odd width
applies to both. Baseline defaults to enabled, degree one, and subtraction for
display. Position fitting defaults off with the accepted three-pixel tolerance.

Submissions snapshot source identity, region geometry and settings. Selection or
setting changes cannot relabel a result. Jobs run in a contained Windows process
with per-region progress/errors and cancellation. One job/preview is active at a
time. Quick/Full outputs use unique `FRELLED 6/Mbspect/<run>/<region>/` folders.
"Open results folder" locates them. PNG/PS additionally publish region-named files
in the inner FRELLED directory, rejecting existing files. Private staged outputs
commit per region. Cancellation retains committed results and removes unfinished
products. Load/unregister cancels owned processes. Windows handle ownership also
terminates the worker when Blender exits. Results reconcile on reopening a blend.

"Cursor to fit" and "Mark fit" use only the chosen result's accepted fit, at the
original region spectral centre. They check the Analysis source identity. Markers
retain result metadata, follow stretch and preserve region selection. Scientific
completion remains separate from preview failure/closure. Graphical windows
identify their run and show original region/request settings.

## Checks actually run

**715 automated checks passed:** 84 new standalone controls checks, 32 new Blender
lifecycle checks, plus 173 M2, 141 M3, 120 M4 and 165 M5 regressions. Coverage includes
coordinate round trips, native-radio Auto limits, ascending/descending axes,
malformed masks, projected overlap, supplied M33 and NGC2903 cubes, changed sources,
collisions, staged publication recovery, immutable result identity, an accepted
synthetic fit, cursor/marker actions, save/reopen, partial cancellation, unexpected
exits, unavailable status and registration cleanup.

The isolated Windows Blender/Qt run verified continuing UI timer callbacks,
completion while the preview stayed open, marker creation and explicit preview
closure. Upper/lower panel screenshots were reviewed. Clipped labels found in
the first capture were corrected. The real Qt regression checked five successful
historical regions, exposure, switching, Quick products and closure. Its screenshot
was reviewed. Paths are in the M6 report. User acceptance remains pending.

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
