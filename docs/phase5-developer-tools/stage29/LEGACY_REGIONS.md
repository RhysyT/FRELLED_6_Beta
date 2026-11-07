# Stage 29 — automatic legacy region-mask import

7 November 2026. Accepted by Rhys after successful testing with actual legacy
data. His Region mapping help edit is included unchanged. Region-import help
remains for him to update as planned.

## Detection and behaviour

The existing region Import operator recognises legacy rows automatically when
the filename begins with `BlenderMask` or `WCSMask` (case-insensitive). No format
or coordinate-order choice is added. Current 15-column self-describing masks keep
their existing behaviour, including import from arbitrary filenames.

| Legacy file | Columns | Imported geometry |
| --- | --- | --- |
| BlenderMask | Name Xpixel Ypixel Zpixel SizeX SizeY SizeZ | Stored unstretched Blender centre and full widths |
| WCSMask | Name RA Dec Velocity VelWidth | Decimal ICRS degrees, optical km/s, 5 × 5-pixel sky footprint |

Commented headers, absent headers, inline comments, whitespace, tabs and comma
separation are supported. The literal un-commented legacy column headings are
also recognised. UTF-8 BOM handling remains available. Invalid rows report their
line number and fail preflight before scene construction.

Only the trailing `_RegionWire` display suffix is discarded. Region prefixes
and counters use current naming rules: counters are padded to at least three
digits, with legacy zero counters mapped to 001. Existing skip/renumber conflict
handling is reused, including collisions with unrelated Blender objects and
incoming records. No existing object is overwritten.

Legacy shapes are cuboids. The reserved `WholeCube` prefix retains the current
`WHOLE_CUBE` tag and the supplied geometry. The importer creates one mesh per
region, rather than old wire/solid display copies.

## Legacy evidence and coordinate policy

Read-only inspection of the retained
[exporter](../../../inventory/exports/ExportRegionButton.py) confirms it wrote
Blender location X, Y divided by spectral stretch, and Z. Its sizes were the
corresponding scales, with spectral stretching removed from Y. The
[region constructor](../../../inventory/exports/AddRegionButton.py) and
[legacy importer](../../../inventory/exports/ImportRegions.py) first converted
the cube primitive to unit dimensions, so those scales are full box widths.
**Blender Y is spectral and Z is the second sky coordinate.** No Y/Z swap or
factor-of-two size correction is needed for BlenderMask rows.

The legacy [position helper](../../../inventory/exports/WhereAmI.py) exports
ordinary velocities in km/s, and the old importer samples velocity ± half-width
to determine spectral depth. The new `region_masks.LegacyWorld` uses an optical
velocity/ICRS `coordinates.Source`, independently of the current Analysis display
convention. It inverts the centre and both width endpoints through the Analysis
FITS WCS, obtaining an unstretched channel depth. Current spectral stretching is
then applied once by the normal import path.

Pixel masks preserve literal Blender positions. WCS masks honour supplied world
coordinates using FRELLED 6's current XY image convention: spatial pixel centres
have the half-pixel offset and spectral planes use integer channel coordinates.
Their sky widths are exactly five pixels along each spatial axis, including when
the FITS WCS itself is rotated. Nonlinear optical conversion on a frequency-axis
cube is handled by converting both endpoints, rather than assuming a constant
velocity/channel ratio.

`region_masks.read` detects the layout and normalises names. `regions.prepare`
supplies a lazy WCS converter only if an old WCS row is encountered. Pixel and
current-format imports therefore acquire no additional WCS requirement. The
existing transactional construction, selection and conflict operators are reused.
Export remains the current format.

## Validation and limits

**98 background assertions passed**: 49 focused legacy checks and 49 existing
region-regression checks. The focused script also passed its 49 assertions in an
isolated native Blender process. Imported meshes and their displayed dimensions
were visually inspected.

Focused coverage includes both layouts and optional headers, comma/tab rows,
filename gating, names/suffixes, zero counters, WholeCube naming, finite/nonzero
geometry, line errors, no partial import, RA wrap, negative declination,
descending velocity channels, optical interpretation independent of display
settings, nonlinear frequency-axis widths, 5 × 5 pixels, stretch, unchanged
current pixel/WCS masks, operator import, existing conflict rules, unrelated
object collisions, cursor/navigation preservation, unchanged FITS bytes and
save/reopen. The existing regression includes M33 current-WCS round trips for all
region shapes/projections, conflicts, rollback and display lifecycle.

Evidence: [focused checks](legacy-region-evidence/legacy.json),
[existing region checks](legacy-region-evidence/regions.json),
[run summary](legacy-region-evidence/validation.json) and
[native imported meshes](legacy-region-evidence/imported-regions.png).
The maintained check is `stage29_legacy_regions`, implemented by
`tools/check_stage29_legacy_regions.py`.

Rhys subsequently confirmed successful import using actual legacy data. The
automated checks used synthetic files reproducing the inspected export layouts.
No further checks were run for this acceptance handoff. No legacy executable,
protected source, input FITS or user
preferences were modified. Disposable outputs used `%TEMP%/FRELLED-stage29-legacy*`.
The full regression suite and a large-catalogue timing benchmark were not run.
Non-optical legacy input conventions are deliberately outside this assignment.
