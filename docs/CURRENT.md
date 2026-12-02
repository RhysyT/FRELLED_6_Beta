# Current handoff — intensity shading perspective repair, 2026-12-02

## Scope and next action

Rhys reported severe perspective/zoom artifacts at production checkpoint `3837680`,
unexpected Standard fallback, and confusing automatic projection changes during
orbit. **The perspective artifacts were reproduced in production M33 and traced
to float32 inverse/unprojection precision with the 0.001/10000 clipping range.**
The shader now constructs rays directly from the forward screen planes.
Standard retains its original Direct GPU slice renderer and explicitly uses the
`f74b59f` blocker-recognition policy. Its reported fallback was not reproduced.
Session-only automatic perspective switching is disabled and restored on teardown.
**Eevee remains the default renderer,
and Standard accumulation remains the default intensity method.** No release
archive, installed extension, public documentation or remote branch was updated.

With Direct GPU selected in Encoding, Display controls has adjacent columns
headed "Colour scheme" and "Intensity shading". The latter offers Standard
accumulation, Maximum, Sum, Mean, Median and Minimum. Its two-line descriptions
use Rhys's requested header and method wording. Eevee keeps the existing
colour-scheme row. No separate faint-detail control was added.

"Auto data levels" appears beside "Affect transparency" in Advanced display
controls for either renderer. It sets both opacity and colour minimum/maximum
from the central 98% of valid projected intensities. It uses the selected reduction
for nonstandard GPU modes. **Rhys explicitly chose projected maximum as the fitting
reference for Eevee and Standard accumulation.** Sum remains unweighted and its
live limits can extend beyond the source cube range. Help additions are only
PLACEHOLDER headings for Rhys to complete.

**Next:** Complete the Eevee-confirmation follow-up requested during this task,
then Rhys reviews production perspective/zoom, Standard and navigation behaviour.
A clarification is pending about hard failures: existing-style "Switch to Eevee"
and Cancel, versus Cancel only. The new fallback-label edit is not the final
confirmation implementation. No production acceptance or new default is implied.
[Perspective diagnosis and focused checks](intensity-shading/PERSPECTIVE_FIXES.md).
[Implementation, tests and screenshots](intensity-shading/README.md).

## Implementation paths and accepted behaviour

`viewer/projection_gpu.py` implements ray reductions over the existing paged
encoded image planes and their actual sparse positions. It does not impose a new
3D-texture dimension limit. Values are decoded before Sum/Mean. Median selects
exact PNG8/PNG16 or float32 ranks, averaging decoded central values for even counts.
Existing source encoding/export limits still determine the available intensities.
The ordinary display controls act after reduction, including separate colour
levels, logarithmic mapping, brightness, contrast, tint, opacity and clip alpha.

`viewer/projection_data.py` distinguishes invalid input from valid encoded zeroes.
It prepares compressed finite bitmaps from the original FITS source using
contiguous, bounded row-tile requests, retaining them on the existing Blender
image datablocks. HDU selection, FITS scaling, BLANK and singleton dimensions match
the exporter. No existing scalar PNG or shared bundle is rewritten. Prepared masks
survive packed saves and source-offline reuse. An older image with no mask needs
its original FITS file once for the new statistical views.

`viewer/direct_gpu.py` selects and caches the appropriate renderer. Standard
accumulation keeps the accepted ordered-slice implementation and `f74b59f`'s
material-slot blocker policy. Nonstandard methods terminate rays at the opaque
depth surface and also recognise ordinary meshes without material slots.
There is no occlusion toggle. Existing viewport,
region and camera clipping coefficients are reused. Unsupported combinations
retain their existing Eevee fallbacks. Source/capacity errors keep explanatory
status messages. `auto_data_levels.py` implements level fitting and the menu.
`ui.py`, `geometry.py` and `modes.py` provide layout, Sum ranges and saved settings.

Figures and animations still export through Eevee using Standard accumulation.
Their panels now state that limitation explicitly when another viewport method is
selected. General transparent sorting and exact mixed-colour parity remain
unsupported. Bright data can cover native overlays. Automatic fitting supports an
individual FITS volume and flat 2D slices, excluding paired-component displays and
heightfields. Larger datasets and complex transparent scenes are not marked tested.

## Validation actually run

The original main native suite records 322 passing checks, including 270 independent NumPy
reduction comparisons and eighteen finite-mask checks. Cases cover XY/XZ/ZY,
PNG8/PNG16/float32, linear/log encoding, oblique/reversed/perspective rays, sparse
subsets, multiple image pages, clipping and opaque termination. Counts agree
exactly. The largest tested absolute value difference is below 0.000004.

M33 was loaded through the production worker into an isolated project. All six
modes, Auto data levels, the existing transfer controls and Sum's expanded range
were exercised. Eevee 3D and flat 2D level fitting pass. Both changed panels and
the mode images were inspected. A separate fresh-process suite passes sixteen
checks for saved method/renderer restoration, mask persistence, standard-renderer
compatibility, ordinary opaque blockers, empty-view recovery, cache reuse and
teardown/re-registration. No task-owned Blender process remains.

The original checks are `tools/check_intensity_shading.py` and
`tools/check_intensity_reopen.py`. Settings, scientific outputs, repository and
project assets are isolated under `../Beta Release Testing/P55/`. Generated path
lengths were checked. The retained review file is
`P55/intensity/Project/Intensity.blend`, with standard source startup included.
Supplied FITS and normal preferences were not changed.

The perspective follow-up reruns the 270 numerical comparisons and eighteen
finite-mask checks successfully. `tools/check_intensity_perspective.py` adds 45
production M33 comparisons across all projection stacks, all five reductions and
three zoom distances. Ray counts agree exactly. Value comparisons exclude rays
within 0.001 pixel of nearest-pixel boundaries (at most 184 of 1147 per view).
The largest remaining absolute error is 0.00000215. Eighteen additional assertions
cover Standard selection, old/new blocker policy, mode switching, orbit,
projection toggling and preference restoration/re-registration. Native normal
and zoomed-out screenshots were inspected. These runs used isolated `P56/`
resources and did not save the P55 fixture. Larger-cube performance and Linux
remain untested. See the follow-up report for retained numerical evidence.

## Release and preceding work

Development remains on `phase3-project-assets`. Phase 5 is accepted at
`phase-5-complete`; main retains Phase 2. The public beta repository is the sole
origin. The archived private backup must receive no pushes, and this work does not
authorise a push. [Git scope](LOCAL_GIT.md).

The public release remains
[v6.0.0-beta.20261201.2](https://github.com/RhysyT/FRELLED_6_Beta/releases/tag/v6.0.0-beta.20261201.2).
Local Help refinements remain local. [Release report](stage49-public-release/README.md),
[manual correction](stage49-public-release/MANUAL_CORRECTION.md),
[local Help](local-help-menu/README.md).

The standalone P50/P51 demonstrations are preserved. Their
[cost and launcher follow-up](projection-probe/COST_AND_LAUNCHER.md) records the
installed-extension startup conflict and demo-only session helper. Those old
performance figures are not a benchmark of the new production page renderer.
[Pre-integration handoff](CURRENT_ARCHIVE_2026-12-02_PROJECTION_PROBES.md).
Preserve the accepted selection, scientific and storage behaviour, supplied FITS,
immutable shared PNGs and project assets.
[Storage](phase5-developer-tools/stage27/README.md).
