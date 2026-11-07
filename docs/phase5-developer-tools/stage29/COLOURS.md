# Stage 29 — reversed colour schemes and negative survey images

7 November 2026. Implemented for review. Rhys accepted the preceding renzogram
assignment. Stage 29 remains open.

Follow-up: [CDS metadata mirrors and the wide colour-row correction](SURVEY_MIRRORS_AND_LAYOUT.md).

## Controls

“Reverse” is an unchecked checkbox to the right of the colour-scheme selector.
Its tooltip is exactly “Reverse the order of the colour scheme.”

| Product | Reverse |
| --- | --- |
| Integrated flux, peak flux, velocity and dispersion maps | Available |
| Integrated and peak flux contours | Available with a colour scheme |
| Isosurfaces | Available with a colour scheme |
| Single-band survey images | Available |
| RGB surveys, single-colour geometry, renzograms, segmentation, axes, voxel maps and vectors | Absent |

“Invert” is an unchecked checkbox to the right of the “Survey image” product
selector. Its tooltip is exactly “Show negative image.” It applies to RGB and
single-band survey images. For a single-band image, “Reverse” changes the order
of its colour scheme and “Invert” makes a negative of the resulting colours.
The two choices are independent.

The controls update existing matching products for selected regions and are
retained for generation and save/reopen. Survey edits follow the existing
survey/band variant matching. Other regions retain their own appearance.
Colour bars follow reversal. Numeric ranges, contour/surface levels and opacity
keep their existing meaning. Blank survey coverage remains blank.

Native review found the initial 75% dropdown allocation shortened “Reverse” in
the narrow panel. Reversal rows now allocate 68% to the dropdown, keeping the
checkbox label visible. The survey product selector retains a 75/25 split for
the shorter “Invert” label. Narrow colour rows put their heading above the row.

## Implementation

`palettes.table(scheme, reverse=False)` returns immutable forward or reversed
256-entry scene-linear RGBA tables. Scientific-map palette images cache the
direction alongside the scheme. `flux_contours` and `isosurfaces` use the same
table for their live material colours. Map and isosurface legends include the
direction in their appearance signatures. Shared spectral-contour bar identities
also distinguish forward and reversed schemes.

`surveys.settings` retains both flags. Survey palette images support reversal.
Applying survey appearance adds an Invert node to older materials in place,
between their final colour and emission. It complements final scene-linear RGB
after brightness/contrast and colouring. Alpha uses its existing independent
branch. Packed source cutouts are not rewritten or downloaded again for either
control. Old appearance records lacking the flags default to forward/positive.

`mapping.py` supplies saved flags, dispatch and conditional UI. Region-operation
history includes the applicable flags. Animation snapshots include reversal as
a fixed map appearance choice. Animation interpolation/export was not expanded.

## Validation

**541 background assertions passed**, comprising 216 focused assertions and six
existing groups: scientific maps (82), contours (48), spectral legends (23),
isosurfaces (61), survey science (47) and survey Blender lifecycle (64).
The focused check is maintained as `stage29_colours` in the regression runner.

Coverage includes every scheme's exact immutable reversal, all four scientific
maps, level/spectral contour colours, surface colours, matching legends, selected
regions, material/geometry preservation, old records/materials, exact tooltips,
unchecked defaults, UI inclusion/exclusion at 280/460-pixel test widths, saving
and reopening. Four isolated CPU Cycles renders test RGB and single-band positive/
negative pairs. Covered pixels complement RGB within 0.003 in scene-linear values,
with identical rendered coverage. PNGs were visually inspected as well.

Seven native Eevee/material-preview screenshots were inspected: map, contour,
surface scheme, single-colour surface, single-band survey, RGB negative and a
wide map panel. The visual harness calls the actual panel draw method through a
temporary sidebar/popup wrapper in an isolated configuration. Popup context fixes
were confined to the harness. No persistent UI classes or preferences were changed.

An early render fixture was obscured by other generated products. Isolating its
objects and using deterministic CPU sampling removed unrelated scene/antialiasing
effects. One standalone save check initially omitted its disposable repository
setting. The sandbox blocked the attempted default-repository database write.
The fixture now explicitly supplies disposable repository and management-settings
paths, including when run standalone. Final standalone and maintained-run checks
passed. No user data or production image sets were changed.

Evidence: [run summary](colour-evidence/validation.json),
[focused checks](colour-evidence/focused.json),
[native captures](colour-evidence/native.json),
[scientific maps](colour-evidence/scientific-maps.json),
[contours](colour-evidence/contours.json),
[spectral legends](colour-evidence/spectral-legend.json),
[isosurfaces](colour-evidence/isosurfaces.json),
[survey science](colour-evidence/survey-science.json),
[survey lifecycle](colour-evidence/survey-blender.json).

Visual examples: [narrow map](colour-evidence/map-reverse.png),
[wide map](colour-evidence/wide-map.png),
[surface scheme](colour-evidence/surface-reverse.png),
[single colour](colour-evidence/surface-single.png),
[single-band survey controls](colour-evidence/survey-band.png),
[RGB survey controls](colour-evidence/survey-negative.png),
[positive RGB](colour-evidence/rgb-positive.png),
[negative RGB](colour-evidence/rgb-negative.png),
[positive single band](colour-evidence/band-positive.png) and
[negative single band](colour-evidence/band-negative.png).

Tools: `tools/check_stage29_colours.py`, `tools/review_stage29_colours.py`.
Outputs were under `%TEMP%/FRELLED-stage29-colours*`. No live survey request,
full regression suite, animation export or large-scene benchmark was run.
Rhys's interactive review is next.
