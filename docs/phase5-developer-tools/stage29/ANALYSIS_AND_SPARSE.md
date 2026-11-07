# Stage 29 — spectrum limits, isosurface flux and sparse sampling investigation

Implemented/investigated on 6 November 2026. Ready for Rhys's review. Rhys accepted
the [preceding three UX changes](README.md), including the 2D-preview/3D transition.
This report covers only the next three assigned issues. Median sampling remains
an experiment and has not been added to production export controls.

On 7 November Rhys accepted the mask-aware spectral y-range and decided to keep
direct sparse sampling. Median/mean/peak aggregation options are deferred until
after release. They change the displayed data rather than providing a generally
“more accurate” sparse representation. The lower y-limit was subsequently changed
to the eligible plotted minimum minus 10% of its range, with the profile included.
The subsequent isosurface popup fix and
separate voxel-map safety control are recorded in
[the 7 November report](FLUX_POPUP_AND_VOXEL_LIMIT.md).

## Automatic spectrum limits

The preceding plot used all displayed channels to determine automatic y-limits.
A bright masked foreground could dominate the scale. Rhys clarified that the
source profile window must always count, even when masked for baseline fitting.

`spectrum_plot.y_limit_channels` selects unmasked channels plus the profile
window, restricted to the displayed spectral interval. The existing robust
lower limit, upper headroom and flat/empty fallback operate on those values.
Mask endpoints are inclusive. Reversed coordinate intervals work too. All finite
profile samples remain eligible, even where masks overlap the profile. A zeroed
profile retains its existing unset meaning.

The full spectrum is still drawn, so contaminating lines can extend outside the
visible y-range. Manual y-limits override automatic scaling. Annotation visibility
does not affect scaling. Extraction, baseline fitting, measurements and saved
scientific arrays are unchanged. Automatic SI intensity prefixes retain their
existing whole-spectrum policy, so a large masked line can still determine the
unit prefix while no longer determining the visible range.

The [synthetic plotted example](analysis/masked-spectrum.png) has a contaminant
1,000 times brighter than its source profile. The source remains visible, while
the masked contaminant is clipped. Its profile is itself masked for fitting.

## “Arbitrary” flux sums for isosurfaces

This special case was absent. The preceding action selected region meshes and
tested each candidate voxel centre against the evaluated mesh using a BVH.

`flux_sum.calculate` now also accepts selected generated isosurfaces. It takes
the resolved actual intensity level stored on each isosurface, including levels
originally specified as normalised values, and the **current evaluated bounding
box of its parent region**. `flux_sum_science.extract` selects finite Analysis
values **strictly greater** than that level, channel by channel. Equality, NaN
and infinity do not enter the sum. No isosurface mesh evaluation, enclosure test
or ray casting is used. The parent may have a rotated/edited shape: this shortcut
still deliberately uses its axis-aligned bounding box, as requested.

All qualifying components within that box count, including disconnected emission.
Moving or editing the isosurface mesh does not change this threshold selection.
Its stored level and the parent box determine the result. The current Analysis
FITS/header supplies intensities and coordinates, matching the existing flux
tool contract. This is not an integration of an interpolated mesh interior.

The same streamed pass accumulates the sums and collects original x,y,z indices
for an editable voxel map. It retains channel-width integration, beam correction,
accepted-header handling, source-change checks and map vertex limits. The map
belongs to the parent region and supports the existing edited-map “Recalculate”.
No new Python containment loop is required. Map creation/memory limits can still
dominate large selections. No large arbitrary-flux timing claim is made here.

Results identify the threshold and bounding-box rule. Each selected isosurface
and generated map retains its own result. Multiple selected levels on one parent
retain separate maps and results, with all results included in the parent history
record. The parent itself retains the last result, as before. Empty selections
and budget failures preserve earlier maps. Other arbitrary meshes keep the
existing BVH behaviour. The “Arbitrary” tooltip describes both paths. Rhys's full
help entry was not rewritten.

## NGC 2903 median-sampling experiment

Inspection confirmed that production sparse sampling literally extracts every
nth slice. There is no existing median aggregation. The supplied
`NGC2903_CO_21_p2_SN.fits` cube is 221 × 1,102 × 816 in array order, approximately
795 MB on disk. The original was opened read-only.

`prepare_stage29_sparse_comparison.py` prepares direct and experimental median
sets for sparse factors 4 and 8. Each pair uses exactly the same retained slice
positions and image count. For medians, contiguous bins are centred on those
positions, clipped at the cube edges. Interior boundaries fall halfway between
neighbouring positions. The median uses finite **raw** values before the normal
scalar encoding, with all-invalid bins remaining blank. Even-width bins cannot
be centred exactly on an integer coordinate, leaving a half-slice offset between
the representative median and retained plane position.

The normal shape-adjusted step is retained: factor 4 uses XY/XZ/ZY steps 4/16/12,
and factor 8 uses 8/32/24. There are 193 and 97 images respectively, across all
three projections. Median aggregation is smoothing along the projection normal,
not a median filter over each image's two visible axes.

`review_stage29_sparse_comparison.py` displays these sets through the production
Blender material/geometry pipeline, without publishing experimental bundles into
the shared repository. The paired screenshots use the same viewing quaternion,
framing, spectral stretch, Viridis colours, linear opacity range 1–5, opacity 0.1,
and export range −5–25. No per-method autoscaling or opacity compensation was
used. Axes are explicitly reset to the same view before capture.

| Sparse factor / view | Direct slices | Median bins |
| --- | --- | --- |
| 4, sky | [Screenshot](analysis/direct-4-sky.png) | [Screenshot](analysis/median-4-sky.png) |
| 4, oblique | [Screenshot](analysis/direct-4-oblique.png) | [Screenshot](analysis/median-4-oblique.png) |
| 8, sky | [Screenshot](analysis/direct-8-sky.png) | [Screenshot](analysis/median-8-sky.png) |
| 8, oblique | [Screenshot](analysis/direct-8-oblique.png) | [Screenshot](analysis/median-8-oblique.png) |

### Observations and assessment

Median is not visually pointless on this cube. Its sky views have markedly
cleaner backgrounds, and the broad source structure remains recognisable. Factor
8 looks more patchy, with much less diffuse surrounding brightness. Oblique views
still show separated planes and striping. Median aggregation does not restore
the omitted depth samples or remove that geometric sampling artefact.

Across the prepared XY images, the number of finite values above the fixed
display threshold 1 decreased by 59.0% at factor 4 and 78.2% at factor 8. These
counts mix noise and emission. They do not measure astrophysical completeness or
the amount of real flux removed. The visual change therefore should not be
interpreted simply as recovering the same source with less noise.

The median is not flux-preserving and can eliminate narrow features. For example,
a four-slice sequence `[0, 0, 10, 0]` has median 0, even when direct sampling happens
to retain the bright slice. Features occupying less than half a bin may vanish.
The effect grows as bins widen along the relevant spatial or spectral direction.

One sequential preparation run, including PNG encoding/writing, gave:

| Factor | Direct | Median | Median/direct |
| --- | ---: | ---: | ---: |
| 4 | 10.64 s | 112.13 s | 10.5× |
| 8 | 3.47 s | 63.74 s | 18.4× |

These are prototype single-process observations with warmed filesystem/source
state, not timings of an optimised production median exporter. They nevertheless
demonstrate additional computation and data access absent from direct sampling.
The faster direct timings at factor 8 reflect fewer output images. The median
still examines all bins and therefore much more of the cube.

**Assessment:** retain direct sampling as the default for quick exploration of
large cubes. Median can have value as an explicitly chosen smoothing operation,
but should not silently replace sparse sampling. It trades speed and sensitivity
to thin features for a cleaner display. Any production option should be a separate
decision, with its own cache identity and clear spatial/spectral resolution
meaning. No such option or cache change was implemented in this task.

## Validation and retained evidence

- [27 focused checks](analysis/checks.json), including actual spectrum drawing,
  masked profile/foregrounds, manual limits, unchanged data, descending intervals,
  analytical threshold indices/sums, strict boundaries, negative thresholds,
  standard beam corrections, parent bounds, real generated isosurfaces through
  the “Arbitrary” operator, a forbidden BVH path, edited map recalculation,
  multiple levels, empty/budget failure preservation and repeat registration.
- [Final runner result](analysis/regression-run.json): the new check plus
  `isosurfaces_light`, `flux_sum` and `flux_results_export` all passed.
  The existing `spectrum_plot` and `flux_sum` checks also passed in the
  [earlier run](analysis/spectrum-regression-run.json). Its first new fixture was
  incomplete. The focused fixture was subsequently given the required WCS,
  average extraction and assertions respecting existing SI unit scaling.
- [Sparse preparation statistics](analysis/sparse-comparison.json) and
  [eight capture records](analysis/sparse-screenshots.json). All eight screenshots
  were inspected, as was the masked spectral example. The first native comparison
  retained the previous axes layout between variants. Final captures explicitly
  reset the axes to make the labels match.
- Maintained-suite inventory and scoped Git whitespace checks passed. The new
  analysis check is maintained. The two NGC 2903 scripts are manual-validation
  utilities, excluded from routine regression execution.

Scientific fixtures, full experimental image sets, isolated configuration/settings
and GUI recovery outputs are disposable TEMP products. Only reports/screenshots
are retained here. Supplied FITS, production image repositories, existing viewers,
normal Blender preferences, protected legacy sources and Roadmap.md were not
changed. The full suite and complete animation export were not run. No additional
help-page review or production sparse-mode change was included.
