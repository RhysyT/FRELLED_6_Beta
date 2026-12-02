# Production intensity shading and automatic data levels

2 December 2026. **The initial production integration had major perspective artifacts,
now covered by the [perspective follow-up](PERSPECTIVE_FIXES.md).** The follow-up
also records Standard's `f74b59f` blocker policy and session navigation changes.
The subsequent [occlusion and Maximum follow-up](OCCLUSION_AND_MAXIMUM.md) records
the perspective depth repair, accelerated Maximum path and VC1 timings.
Eevee remains the default renderer. "Standard accumulation" remains the
default intensity method. No release package was rebuilt or published.

## Controls and behaviour

With "Direct GPU" selected in "Encoding", "Display controls" has two columns
headed "Colour scheme" and "Intensity shading", with the same spacing as the
opacity/colour range columns. The latter offers Standard accumulation, Maximum,
Sum, Mean, Median and Minimum. Its menu descriptions use the requested permanent
header followed by the method description on the next line. Eevee retains the
existing colour-scheme row. No separate faint-detail control was added.

"Auto data levels" appears beside "Affect transparency" in "Advanced display
controls". It uses the 1st/99th percentiles of finite projected intensities and
sets both opacity and colour minimum/maximum values. Direct GPU reductions use
the selected statistic. As explicitly agreed with Rhys, Eevee and Standard
accumulation use projected maximum as the fitting reference. Existing Main data
controls/export limits are not changed. Empty or constant projected ranges leave
the existing levels unchanged and report why fitting was unavailable.

Sum is unweighted. Its live range can extend beyond the original cube range,
bounded by the largest possible sample count across the loaded projections.
Switching back to a method with the original intensity range reapplies that
range. The existing display controls, including independent colour levels,
logarithmic mapping, brightness, contrast, tint, maximum opacity and clip alpha,
act after the reduction. These are sample-intensity statistics, not calibrated
integrals along an arbitrary physical direction.

Opaque-object occlusion is always used in Direct GPU when opaque blockers are
available. New reductions stop each ray at the nearest recognised surface.
Standard accumulation retains the accepted ordered-slice renderer and its opaque
depth test, which rejects slices behind that same surface. The follow-up restores
its `f74b59f` blocker policy, which skips meshes without material slots.
Reductions recognise those ordinary meshes too, matching the demo. There is no
occlusion-off control in production.

Only placeholder headings were added to the two runtime Help pages, for Rhys to
complete. Existing figures/animation exports still use Eevee. Their panels now
explicitly say that a nonstandard viewport method exports using "Standard
accumulation". Scientific exports and general transparent sorting were not added.

## Implementation

- [projection_gpu.py](../../FRELLED%206/viewer/projection_gpu.py): paged scalar-plane
  ray reductions, sparse/oblique/perspective sampling, source decoding, exact median
  ranks, clipping, opaque termination and the existing display transfer.
- [projection_data.py](../../FRELLED%206/viewer/projection_data.py): original finite
  masks retained as compressed bitmaps on the existing Blender image datablocks.
- [projection_raster.py](../../FRELLED%206/viewer/projection_raster.py): accelerated
  Maximum selection on existing slice geometry and shared scalar pages.
- [auto_data_levels.py](../../FRELLED%206/viewer/auto_data_levels.py): the intensity
  menu and projected-level fitting operators.
- [direct_gpu.py](../../FRELLED%206/viewer/direct_gpu.py): per-context preparation,
  selection, caching, failure recovery and rendering integration.
- [ui.py](../../FRELLED%206/viewer/ui.py),
  [geometry.py](../../FRELLED%206/viewer/geometry.py) and
  [modes.py](../../FRELLED%206/viewer/modes.py): controls, Sum range limits and saved
  display-bank membership. The enum is a saved display setting.

The new renderer uses existing encoded image pages and actual sampled plane
positions, avoiding a new 3D-texture dimension limit. Page counts are bounded by
the device's fragment-sampler capacity, with four samplers reserved for positions,
depth and appearance. Existing device/image and viewport budgets still apply.
It uses nearest-pixel scalar samples and the existing automatic projection choice.
Changing dominant projection can therefore change sparse sampling, as before.

Encoded values are decoded to intensities before Sum/Mean. Median selects exact
encoded ranks, then averages decoded central intensities for even counts. PNG8
and PNG16 use 8/16 search passes. Floating-point images use monotonic positive
float32 bit ranks. The source export range/precision still limits the values
available. Logarithmic display is applied after reduction, independently of
the stored encoding.

Existing scalar exports conflate invalid samples with valid values encoded as
zero. The new path therefore prepares a finite mask from the original FITS source
once for each image that needs one. Header/HDU selection, singleton dimensions,
FITS scaling and BLANK handling match the exporter. Contiguous spectral/row tiles
avoid a full-cube copy and pathological per-column disk seeks. The nominal tile
request budget is 16 MiB, aside from library overhead and retained image masks.

Masks are saved with the image datablocks, including packed projects. Existing PNG
bytes, shared bundles and repository manifests are unchanged. A previously saved
project with no masks needs its original FITS file once to prepare the new views.
Prepared masks continue to work with the source offline. A changed source identity
is rejected rather than applying a mask to unrelated images. The original standard
renderer remains available without preparing these masks.

Ray and opaque-mesh passes use the existing viewport/region clipping coefficients.
The depth target is separate from the colour framebuffer during depth sampling,
avoiding framebuffer feedback. Transfers update small textures/uniforms while
retaining scalar pages. Expected source/capacity errors retain their explanatory
messages in the follow-up's Eevee-confirmation flow.
Changing among the five reductions also reuses those pages. Switching to/from
Standard accumulation selects its separate renderer.

## Checks actually run

The [main suite](../../tools/check_intensity_shading.py) records **322 passing
checks**, including 270 independent NumPy reduction comparisons and eighteen
finite-mask checks. [Numerical record](evidence/numerical.json),
[integration record](evidence/integration.json).

GPU reductions cover all five statistics in XY/XZ/ZY, PNG8/PNG16/float32, linear
and logarithmic source encoding, reverse and oblique views, perspective, clipping,
opaque stopping and sparse subsets. The tiny image-page limit deliberately forces
multiple pages. Counts agree exactly. The largest tested absolute value difference
was below 0.000004, within the declared float32 tolerance. Signed values, valid
zeroes, NaN and both infinities are included in these fixtures.

Finite masks were compared with the exporter's physical FITS values for true 3D
singleton cubes, squeezed 4D cubes and scaled integer data with BLANK pixels, in
all three projections. M33 was loaded through the production worker into the
isolated project. All six modes and their level fitting were exercised. Opacity/
colour transfers have independent numerical checks. Sum's fitted maximum exceeds
the source maximum. Eevee 3D and flat 2D fitting pass. Tooltips and cached masks
with an offline source are checked. Both changed panels and the M33 mode images
were visually inspected.

The [fresh-process suite](../../tools/check_intensity_reopen.py) passes **16 checks**:
saved method/renderer restoration, validity-mask persistence for every projection,
standard-renderer reuse, Eevee mesh restoration, a newly added unmaterialled opaque
blocker, empty-view preservation/recovery, transfer/method cache reuse, safe
heightfield exclusion and teardown/re-registration. [Reopen record](evidence/reopen.json).

Tests used the established Windows Blender 5.2.1, with isolated settings, project
assets, image repository and work paths under `../Beta Release Testing/P55/`.
Expected generated paths were checked below 240 characters. The final review file
is `P55/intensity/Project/Intensity.blend`. Its standard source startup text is
included. No task-owned Blender process remains. No normal preferences, supplied
FITS data or external image repository were changed.

The first full-viewer test fixtures needed the normal viewer marker, Standard/sRGB
settings and source startup text. Factory startup also obscured initial images
with the splash. Those fixture problems were corrected. The final native runs
show no shader fallback or GPU texture errors. The contiguous mask reader reduced
the M33 test's earlier per-column I/O delay without changing its finite-mask results.

![Direct GPU controls and maximum projection](evidence/maximum.png)

[Sum](evidence/sum.png), [Median](evidence/median.png), [Eevee layout](evidence/eevee.png).

## Remaining review scope

Larger cubes, more complex maps/isosurfaces, Linux, large-scene performance and
mixed transparency remain Rhys's next tests. Existing bounded opaque recognition
does not provide general transparent sorting or exact mixed-colour parity. Cursor
and other overlays can still be covered by bright data. Standard figures and
animations remain on Eevee. Automatic fitting supports an individual FITS volume
and flat 2D slices, excluding paired-component displays and heightfields. Unsupported
Direct GPU combinations now request Eevee confirmation as described in the
follow-up. No default-mode
change is implied by these checks.
