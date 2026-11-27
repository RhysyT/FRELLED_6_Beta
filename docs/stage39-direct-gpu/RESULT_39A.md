# Stage 39A drawing and compositing result

27 November 2026. **39A is ready for review for its bounded Windows feasibility
scope.** The experiment supplies a drawing approach for 39B: ordered scalar pages,
the production lookup, RGBA16F accumulation and a final conversion into Blender's
overlay colour space. Native cube surfaces can be suppressed using the object's
“Bounds” display while preserving its selection outline. No production renderer,
default, saved template or installer has changed.

## Colour conversion and image checks

The [relocation handoff](HANDOFF_39A.md) retained an unexplained brightness
difference over black. A new [constant-layer diagnostic](../../tools/probe_stage39a_composition.py)
reproduces it without M33, textures or a transfer lookup: eight layers with known
colour and alpha have the expected floating-point composite but brighter dark
colours on screen. Drawing at POST_PIXEL instead of POST_VIEW does not bypass it.

Blender 5.2.1's [display-transform shader](https://raw.githubusercontent.com/blender/blender/v5.2.1/source/blender/imbuf/opencolorio/shaders/gpu_shader_display_transform_frag.glsl)
merges the overlay in a gamma-2.2 UI working space after the scene display
transform. Supplying scene-linear RGB directly therefore does not reproduce the
scene's Standard/sRGB output. The diagnostic's measured overlay values predict
the displayed change using that conversion. Its
[16 samples](evidence/c3/report.json) compare the original route, correction and
alternative composition modes on black and grey.

The experiment now converts the complete premultiplied floating-point stack to
Standard/sRGB and then raises those RGB values to 2.2 for the overlay merge.
Alpha is retained. The conversion happens once per output pixel, without
recalculating the lookup or changing the slice pass. Ordinary linear reference
targets bypass this conversion. See `composite` in
[check_stage39a.py](../../tools/check_stage39a.py).

**24 corrected native viewport comparisons pass** their declared mean-error
limits, using all three projections, both viewing sides, greyscale/Viridis and
black/grey backgrounds. Repeated Eevee reference frames are identical. Maximum
mean absolute displayed-RGB differences across cases are:

| Measurement | Maximum mean difference on the 0–1 scale |
| --- | --- |
| Whole viewport crop | 0.000877 |
| Signal | 0.00322 |
| Faint signal | 0.00350 |

The [contrast metrics](evidence/v1/contrast-metrics.json) use signal contrast
relative to the known background, so grey background pixels cannot dilute the
signal/faint measures. All cases have nonempty signal and faint masks. The
original [capture report](evidence/v1/report.json) used absolute displayed
brightness for its masks, which made its grey-background faint mask empty.
The contrast metrics supersede those mask-specific values without changing the
declared limits of 0.002/0.006/0.004 or acquiring different images.

The largest individual channel difference is **0.259**, at a white wire-box pixel
that the custom volume attenuates. The reference RGB is (1, 1, 1), versus about
(0.741, 0.776, 0.808). This exposes the accepted coexistence/depth limitation,
rather than establishing per-pixel parity. The mean checks include these pixels.
The retained [black Eevee](evidence/v1/XY-viridis-1-0.0-0-eevee.png) /
[corrected custom](evidence/v1/XY-viridis-1-0.0-1-float.png) and
[grey Eevee](evidence/v1/ZY-viridis--1-0.12-0-eevee.png) /
[custom](evidence/v1/ZY-viridis--1-0.12-1-float.png) were visually inspected.

The previous **45 assertions**, including the exact full PNG16 scalar/lookup
checks and **24 linear-target comparisons**, remain applicable from
[a7](evidence/a7/report.json). Scalar packing, sampling and ordering code did not
change. They were not rerun merely to reproduce settled results. This pass adds
six assertions across the final composition, viewport and selection runs, plus
the 24 comparisons reanalysed from retained native captures.

## Surface suppression and selection

With overlays hidden, both WIRE and BOUNDS suppress native cube colour and give
**zero mean pixel difference** from the custom pass with transparent native
materials. The original lookup stays connected, and the original object remains
visible to Blender. This avoids both a hidden replacement object and rendering
hundreds of transparent native slices as the normal suppression mechanism.

WIRE floods the selected view with slice edges. **BOUNDS is the preferred
candidate:** the original object remains selected and its clean orange outline
is visible (1,606 detected outline pixels). The
[three passing checks](evidence/s2/report.json) and
[selected Bounds capture](evidence/s2/selected-BOUNDS.png) retain the result.
This verifies API selection and the visible outline, not a complete mouse-picking
or interaction regression. Those belong to 39B. The first selection attempt
stopped on WIRE's unsuitable outline; the second records both candidates and
checks BOUNDS specifically.

## Integration contract and limitations

- Keep a floating-point accumulation target. The earlier precision test shows
  why direct repeated blending into the native 8-bit overlay is less suitable.
- Initial colour support is the tested **Standard/sRGB, Look None, exposure 0,
  gamma 1** configuration. Other view/display transforms need an explicit route
  or Eevee fallback. This is not general OpenColorIO support. Alpha blending
  against arbitrary native imagery is approximate because the scene and overlay
  merge use different working spaces.
- Correct opaque-depth sharing is not implemented. The volume can cover objects
  or attenuate wire outlines that Eevee would place in front. This is an allowed
  optional tradeoff under Rhys's accepted performance priority. Clipping, richer
  coexistence and captures remain 39C work.
- For 39B, preserve/restore each owned object's display type when switching,
  failing, unregistering or temporarily using Eevee for captures. Keep the native
  materials and geometry intact. Verify actual picking, scene/context ownership,
  packed reopen, parameter updates and failure recovery before exposing the option.
- Scalar pages remain about 26 MB per M33 projection, plus a 1 MiB lookup and
  8 bytes per RGBA16F target pixel. The 128 MiB scalar-page budget excludes native
  images, target/lookup allocations and driver overhead. No per-frame CPU readback
  or upload was added to the custom drawing path.

## Performance and next action

The [earlier short RTX timings](HANDOFF_39A.md#remaining-appearance-and-performance-questions)
remain preliminary offscreen pipeline intervals, not presented FPS. They were
not repeated to imply a new performance result. No Gallifrey performance gain
over the current production lookup is established by 39A. The earlier direct-GPU
probe compared a different recipe.

**Next milestone: 39B**, integrating the optional single-volume path and its
controls. A bounded Gallifrey comparison becomes particularly useful once that
path runs in the viewer, before broader 39C work or any default decision. No new
Gallifrey package was produced in this pass.

New outputs use isolated `G39/c1`, `c2`, `c3`, `v1`, `s1`, `s2` jobs. The complete
13-job budget is about **226 MB decimal**, retained without cleanup. New-run
longest paths were 108–110 characters. Final budgets for
[composition](evidence/c3/budget.json), [viewport](evidence/v1/budget.json) and
[selection](evidence/s2/budget.json) are retained. All six newly recorded Blender
PIDs were absent at closeout. Six experiment Python files passed syntax parsing,
and scoped whitespace checks passed. No full regression or installation run was
needed for this experiment-only change.
