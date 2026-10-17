# Region Mapping help review — 16 October 2026

**Status: accepted by Rhys.** The retained peak-map noise-suppression wording
means clipping noise from the display, not improving signal-to-noise. Rhys
considers that clear in context. The concise renzogram/contour treatment and
"AWAITING PHASE 3" development note are also accepted. The other re-check
corrections have been made. Earlier findings below are historical and must not
be treated as an outstanding acceptance checklist. Native rendering of the
existing three- and four-hashtag headings is now implemented with focused
[background and GUI validation](HELP_HEADINGS.md).

## Re-check after Rhys's revisions

Re-read the saved help file. The first-pass findings below are historical
context, not an acceptance checklist. No help text or application code was
changed and Blender was not run.

Rhys accepts the concise treatment of renzograms as a special contour case,
with the GUI showing which controls are available. Do not request a more
explicit distinction again. Minor extra qualifications are omitted to save
space. "AWAITING PHASE 3" is deliberately retained as a development note:
finishing Phase 2 does not constitute a public release.

The revision adds selected-region scope, map versus volume ranges, the
bounding-box/mesh distinction, the stored Selected colour extent, corrects the
moment-1 heading, expands isosurface opacity exceptions, clarifies segmentation
connectivity and grid requirements, and specifies Recalculate selection. Most
spelling corrections are present.

### Remaining functional wording in analysis-mapping.md

1. **Line 23:** "Factor" is a numeric field, not the name of the Linear/Multiply
   dropdown. It replaces "Step" when Multiply is selected. Suggested concise
   text: "Step / Factor: 'Linear' adds 'Step' between levels. 'Multiply'
   multiplies successive levels by 'Factor' (greater than 1, with 'Min' above
   zero)."
2. **Line 67:** "suppressing most of the noise (provided a suitable minimum value
   is chosen)" still conflates the display range with noise suppression. Peak
   extraction includes all finite input samples and retains positive noise
   peaks. In opaque mode, raising Min maps low values to the first colour. In
   transparent mode, the opacity transfer can visually hide them. The shortest
   correction is to remove the noise-suppression clause, retaining the useful
   statement about narrow emission. Alternatively, explicitly describe hiding
   low-valued displayed pixels in transparent mode.
3. **Line 73:** "adjust the minimum value to minimise the effects of noise"
   is misleading for moment 1. Min controls the low end of the calculated
   spectral-coordinate/velocity colour range. It is not an intensity cutoff
   and cannot exclude noisy input samples. Remove that final clause. The
   instruction to restrict the region to the source of interest can stay.

One new typo: line 103, `dimesions` → `dimensions`.

Four-hashtag heading support remains deferred while these content corrections
are outstanding. The accepted renzogram and Phase 3 wording is unrelated to
that deferral.

## First-pass review (historical)

## Scope

Reviewed [analysis-mapping.md](help/analysis-mapping.md) against the current
external Python source, following [TechGuide.md](../../docs/TechGuide.md).
This was a source-based content review. No help files or application code were
changed and Blender was not run. Four-hashtag headings and help-window layout
are explicitly deferred until the content is corrected. Line references below
refer to the draft reviewed on this date.

## analysis-mapping.md

The overall organisation, informal tone and level of explanation suit the panel.
The integrated-flux description, basic moment-2 explanation, renzogram concept,
survey list, RGB/band choice, region-axes appearance and XY orientation, shared
"Clip alpha" control and equivalence of "Flux voxel map" with "Arbitrary"
agree with the source. The following corrections would prevent users from
misinterpreting the controls or calculated results.

### Region selection and geometry (lines 3, 43, 49, 122)

Say near the beginning that operations act on **selected regions**, rather than
merely requiring a region to exist. A short description can keep the joke about
the obvious buttons while specifying their scope: "These buttons act on the
chosen map type for the selected regions."

An important missing distinction is that scientific image maps, integrated/peak
contours, renzograms, isosurfaces and segmentation maps use the region's
axis-aligned **bounding box**, rather than the exact interior of a sphere,
rotated cuboid or edited mesh. Survey footprints and axes also derive from that
box. Exact mesh membership is provided by "Arbitrary" / "Flux voxel map".
Suggested short addition: "Most maps use the box enclosing each region.
'Arbitrary' and 'Flux voxel map' instead use its actual mesh shape."

For "Cubes", explicitly say "axis-aligned bounding box" or explain that rotating
a region can enlarge the sampled box. It is not restricted to cuboid objects.

Evidence: `viewer/region_axes.py:28–36`, each product's `generate()` function,
`viewer/flux_sum.py:210–250`.

### Numerical parameters (lines 19–23)

"Normalised" means each region's own finite range. For image maps and their
integrated/peak contours, that is the **calculated 2D map's** range. For
renzograms and isosurfaces, it is the **3D data inside the region's box**.
It is not the full FITS cube's range. Suggested concise wording:

> In "Normalised" mode, 0 and 1 correspond to the lowest and highest finite
> values for each region. Image maps and their contours use the calculated
> map's range. Renzograms and isosurfaces use the data range inside the region.

For images, Min/Max control the displayed range rather than selecting input
voxels. Values beyond the endpoints are clamped to the end colours in opaque
mode. In transparent mode, the transfer also controls opacity. This matters
particularly for the peak-map clipping claim below.

The field description omits **"Factor"**, which replaces "Step" with "Multiply"
spacing. A brief example would help: "Linear adds 'Step' to each level.
'Multiply' multiplies each level by 'Factor'." Multiply requires a positive
minimum and a factor greater than 1. Renzograms have a single "Level" instead
of Min/Max/Step, as the later description already explains.

Evidence: `viewer/maps.py:63–143`, `viewer/maps_science.py:133–148`,
`viewer/renzogram_science.py:30–70`, `viewer/isosurface_science.py:11–36,40–74`,
`viewer/flux_contour_science.py:12–18`, `viewer/mapping.py:640–678`.

### Colour controls (lines 31–39)

"Spectral position" versus "Contour level" applies to **integrated and peak
flux contours**. Renzograms use spectral position (or "Single colour"). They do
not offer a data-level colour mode.

The spectral-range choice is available for renzograms too. It is hidden when
"Single colour" is chosen. Suggested replacement for the opening explanation:
"Integrated and peak flux contours can be coloured by 'Spectral position' or
'Contour level'. Renzograms use spectral position. 'Single colour' is also
available."

For "Selected", add **"when the maps were generated"**. The combined extent
is stored at generation. Changing which regions are selected later does not
recalculate that extent. "Global" and "Local" are otherwise adequately
described.

Evidence: `viewer/mapping.py:701–721`, `viewer/flux_contours.py:60–73,178–204`,
`viewer/renzograms.py:43–51,119–137`.

### Live changes and regeneration (line 49)

The distinction is broadly correct. Name the renzogram's "Level" explicitly
among settings requiring regeneration. Changing a region's position, size or
shape also requires regeneration to sample the new data. Generated maps do not
continually recalculate their scientific contents as the region is transformed.

Optionally explain that generating again replaces that region's existing map
of the same type (and the same survey/band variant for survey images). This is
useful workflow information, without needing to describe internal object types.

### Peak flux map / contours (line 65)

Two claims need correction:

- **"Suppressing most of the noise":** the calculation takes the highest finite
  sample on each line of sight, with no noise filtering. Positive noise peaks
  can therefore be retained. The advantage for spectrally narrow emission is
  worth keeping, but remove the noise-suppression claim. A short alternative is
  "This avoids diluting narrow spectral features by integrating many empty
  channels, although positive noise peaks can also appear."
- **"The minimum data value ... acts as a clip":** it does not exclude FITS
  voxels from the peak calculation. In opaque image maps, subminimum values use
  the lowest colour. In transparent maps they disappear at the low end of the
  opacity transfer. In contours, Min is the lowest requested contour level.
  Suggested wording: "The minimum sets the low end of the displayed range,
  rather than a cutoff applied before calculating the peak."

The statement that peak-map values retain the original data units and scale is
appropriate. `maps_science.extract()` implements the maximum directly.

### Moment 1 (lines 67–69)

There is **no moment-1 contour product** in the dropdown. Remove "/ contours"
from this heading. Only integrated and peak flux have contour equivalents.

The explanation that integrating along the spectral axis may exclude weak
emission is misleading for this implementation. Moment 1 is a flux-weighted
mean using all finite samples in the chosen spectral range. There is no
intensity threshold or significance mask. Suggested replacement:

> Often known simply as velocity maps, these show the flux-weighted mean
> velocity at each sky position. Restrict the region's spectral range to the
> emission of interest, since noise and unrelated emission also contribute.

One short sentence for moments 0–2 could say that calculations use the selected
Analysis spectral convention. In particular, the moment-1 and moment-2 outputs
use that coordinate's units, so they are not necessarily velocities if frequency
or pixel coordinates are selected. The draft's moment-2 standard-deviation
description and scientific caveats are otherwise suitable.

Evidence: `viewer/mapping.py:34–46`, `viewer/maps_science.py:68–148`.

### Renzograms (line 81)

"Each channel is given a separate channel" is a wording slip. Use "each
channel's contour is given a colour according to its spectral position".
The rest of the introductory explanation is useful. With multiple regions,
"Normalised" levels can correspond to different physical values in each
region, while a single region uses the same physical level in every channel.
That cross-region detail can remain in a longer guide if needed.

### Isosurfaces (line 87)

The lowest level is normally assigned a baseline opacity of 0.1, but if the
"Opacity" slider is below 0.1, it uses that smaller value instead. Thus
"always ... 0.1" needs a small qualification. The single-level exception is
correct. Suggested wording: "Lower levels grade down to 0.1, or to the slider
value if that is smaller. With only one level, the slider controls that surface
directly."

The transparent shader also emphasises edges, so this is a baseline opacity
rather than an identical value across the whole projected surface. That detail
can stay in later technical documentation. The "Clip alpha" description is
correct and does not need an implementation-level explanation: it hides lower
levels without regeneration.

Evidence: `viewer/isosurfaces.py:39–97,186–204`.

### Segmentation (lines 93–97)

The object grouping is by **detection ID**, not by spatial connectivity. A single
ID can contain disconnected patches, and they remain parts of the same mesh
object within that selected region. Replace "each contiguous group" with
"each detection ID found inside a selected region".

Add the practical requirement that the segmentation cube must use the **same
pixel grid as the Analysis cube**. Different dimensions are rejected when an
Analysis source is available. Matching dimensions alone do not register a
different WCS automatically. A simple sentence is enough: "Choose a mask FITS
cube aligned with the Analysis cube and with the same pixel dimensions."

Zero as background and the ID-based colour description agree with the code.
"Single colour" is an available exception to per-ID colours.

Evidence: `viewer/segmentation_science.py:23–88`,
`viewer/segmentation.py:30–36,96–116`.

### Axes (line 111)

The controls and fixed XY projection are correct. The axes themselves are
implemented. If "AWAITING PHASE 3" refers to producing final exported figures,
keep it clearly attached to that future workflow so readers do not infer that
the "Axes" map is unfinished. This is an optional clarity point.

### Flux voxel map and Sum flux (lines 115–128)

The shared "Arbitrary" / "Flux voxel map" operation, flux calculation, results
popup, beam/unit qualification and FITS-header editor reference agree with the
source. A vertex represents a **voxel centre**, which is useful wording here.

For "Recalculate", add the required selection: **select the edited voxel map
or its owning region**. It reads the current vertex positions, rounds them to
voxels, omits positions outside the cube and counts duplicate voxels once.
The first sentence is useful panel help. The sampling details can go in later
documentation.

The existing open-mesh caution is directionally reasonable. Avoid interpreting
"robust" as a guarantee for arbitrary malformed geometry. The implementation
warns for open/non-manifold meshes, and inspecting the generated cloud is the
appropriate practical check.

An optional useful final sentence is: "Use 'Flux results' to reopen the saved
results for selected regions or voxel maps." The popup displays at most two
selected results, and "Save results" exports that displayed snapshot. Full
results are retained in the region histories. Mention the two-result limit if
the help is intended to cover batch exports.

Evidence: `viewer/flux_sum.py:32–130,183–295,298–330,346–410`,
`viewer/flux_sum_science.py:37–148`, `viewer/mapping.py:444–455`.

### Spelling and small wording fixes

- Line 5: `inlcuding` → `including`.
- Lines 17, 23: `ajusted` → `adjusted`.
- Line 19: `self-explantory` → `self-explanatory`.
- Line 19: `quantitites` → `quantities`.
- Line 49: `rengeration` → `regeneration`.
- Line 49: `"Map types" selection below` → `"Map types" section below`.
- Line 57: `trasparent` → `transparent`.
- Line 65: `control effective acts` → `control effectively acts`, if the sentence
  is retained after the functional correction.
- Line 77: `inlcuded` → `included`.
- Line 81: replace the repeated `channel` wording as described above.
- Line 93: `segementation` → `segmentation`.
- Line 97: `designed at incorporating` → `designed for displaying`.
- Line 115: `Arbitray` → `Arbitrary`.
- Line 115: `cloud which each vertex is inside` → `cloud in which each vertex
  represents a voxel centre inside`.
- Line 120: `inaccuate` → `inaccurate`.
- Quote button/field labels such as "Min", "Max", "Step", "Factor", "Thickness",
  "Wire" and "Solid" where referenced in prose.

### Suitable for later documentation

Keep detailed moment formulae, signed weights, exact beam/spectral-unit
normalisation, mask registration, opacity rendering and voxel-cloud editing in
the later scientific/technical or workflow guides. A worked example comparing
Actual/Normalised across two regions would be useful, as would an example
comparing a bounding-box map with mesh-based flux summation. These do not all
need to be added to this panel help.
