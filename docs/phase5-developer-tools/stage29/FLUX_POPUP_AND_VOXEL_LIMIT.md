# Stage 29 — isosurface results and point-cloud safety limit, 7 November 2026

The popup correction and new safety control are ready for Rhys's review.
The spectrum limit formula and sparse-sampling production behaviour are unchanged.

## Decisions and spectrum limit reminder

Rhys accepted using unmasked spectral values plus the profile window for plotting
limits. He asked how the lower limit is determined before deciding whether to
adjust it. For finite eligible values y, the existing normal, non-flat rule is:

```text
m = median(y)
MAD = median(abs(y - m))
sigma = 1.4826022185 * MAD
lower = m - 2 * sigma
upper = max(y) + 0.1 * (max(y) - lower)
```

The lower bound is a robust scatter estimate, not the observed minimum. Negative
noise excursions or genuine negative features can therefore extend below it.
Flat values use symmetric padding of max(10% of abs(m), 0.1), and no eligible
finite values use the existing −0.1 to +0.1 fallback. No formula adjustment was
made. Manual limits still override automatic limits.

Rhys also decided to keep existing direct sparse sampling. Median, mean, peak or
other aggregation options are deferred post-release. Their effects are data
processing choices, not universally more accurate sparse representations. The
[preceding comparison](ANALYSIS_AND_SPARSE.md) remains evidence for that decision.
Roadmap.md was not edited.

## Empty automatic isosurface results

The actual supplied `AGESM33_Smaller.fits` reproduction used a WholeCube region,
one actual isosurface level 0.01 and only the isosurface selected. “Arbitrary”
completed a 162,706-voxel sum and saved it on the surface and parent. The popup
was empty because `mapping.execute` requested a region-only snapshot, which
excluded the selected isosurface. “Save results” correctly found no result in
that empty snapshot. The numerical calculation itself had completed.

Preserved proof: [baseline data/snapshot](isosurface-refinement-2026-11-07/baseline.json)
and [empty popup](isosurface-refinement-2026-11-07/baseline-empty-popup.png).

Automatic “Arbitrary” and voxel-map generation reports now explicitly include
selected isosurface sources. Selected stale voxel maps remain excluded from
those calculation reports. “Cubes” still reports only the selected regions,
while manual result inspection and edited-map recalculation retain their
existing selection rules. The immutable popup snapshot still feeds the Save
button. Its error text now also names isosurfaces as supported result sources.

The completed console report is flushed immediately. In the baseline run its
buffered text appeared at process exit. No console/preferences setting was
changed. The threshold-selection, channel integration and beam corrections are
unchanged by this fix.

Changed implementation: `mapping.py` passes `include_isosurfaces` on the automatic
popup, and `flux_sum.result_snapshot`/`FRELLED_OT_flux_results` honour it while
keeping the region/source filter separate from selected voxel maps.

## Separate “Point cloud voxels” limit

The Safety limits table now has its own “Point cloud voxels” row, directly after
“Contours/surfaces”. It defaults to 1,000,000 with “Apply” enabled, a soft maximum
of 10,000,000 and minimum 1. Larger typed values are still allowed. Its saved
properties are `point_cloud_voxels` and `point_cloud_voxels_apply`.

All new flux voxel maps use this limit: incremental mesh-containment selection,
streamed isosurface threshold selection and final point-cloud construction.
The limit applies to each generated map. Existing edited-map recalculation does
not create a larger map and retains its preceding behaviour. Disabling the
contour/surface limit no longer disables the point-cloud limit, and the converse
is also independent. Failure preserves earlier maps/results.

`flux_sum.check_voxel_budget` uses the common counter validator with the separate
limit name and a voxel-specific error message. Other map callers retain their
default contour/surface vertex budget. The full help entry was not rewritten.

## Checks and evidence

- [38 focused checks](isosurface-refinement-2026-11-07/analysis-checks.json): prior
  plotting/threshold science checks plus automatic source filtering, stale-map
  exclusion, unchanged “Cubes” filtering, point-cloud defaults/soft range,
  enabled/disabled limits, inclusive boundary, contour independence, preservation
  on failure, and saved value/Apply state after reopening. No large allocation
  was made to test the 1-million/10-million controls.
- [53 safety checks](isosurface-refinement-2026-11-07/safety-checks.json) passed.
  Existing flux-sum and results-export regressions passed. The maintained
  flux-sum guard now tests the dedicated voxel budget rather than the unrelated
  contour/surface default.
- [Seven native checks](isosurface-refinement-2026-11-07/gui-checks.json) passed on
  the real M33 reproduction. The actual popup contains the result. A simulated
  click on “Save results” opens the native browser, and its confirmed export
  matches exactly the displayed immutable snapshot:
  [exported text](isosurface-refinement-2026-11-07/M33_isosurface_flux.txt).
- Inspected screenshots: [populated popup](isosurface-refinement-2026-11-07/m33-isosurface-results.png),
  [native Save browser](isosurface-refinement-2026-11-07/m33-save-results.png),
  [Safety panel](isosurface-refinement-2026-11-07/point-cloud-safety-limit.png).
  The safety panel is shown at a readable sidebar-equivalent width. The test
  widens only its temporary popover presentation, not the production layout.
- [Final GUI/flux run](isosurface-refinement-2026-11-07/final-run.json) passed.
  The [earlier combined run](isosurface-refinement-2026-11-07/initial-run.json)
  contains the passing background/safety/export checks. Its first GUI fixture
  tried to position a click from popup bounds that Blender reported as zero
  during Python drawing. The final click uses inspected screenshot coordinates.
  Inventory audit and scoped Git whitespace checks passed.

All generated viewers, configuration, settings and mutable test products used
isolated TEMP roots. The original FITS file, production images, user preferences
and existing viewers were not changed. The full suite, additional M33 variants
and large arbitrary-mesh performance were not rerun. Stage 29 remains in progress.
