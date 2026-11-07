# Stage 29 — main physical axes and angular offsets

7 November 2026. Accepted by Rhys with the caption follow-up below. Stage 29 remains open for the
second, separately assigned issue.

## Controls and scientific behaviour

The main "Sky coordinates" menu now includes "Physical" and "Angular offset".
"Physical" exposes the same manual distance/unit and optional systemic cz/H0
distance controls as region axes. The narrower main panel uses two rows labelled
"Distance" and "Systemic". These fields are hidden in other sky modes. Changes apply with
"Redraw", including changes to distance, units, systemic selection and H0.

Region "Physical" retains its established behaviour. Region "WCS" now shows an
"Offset" checkbox instead of the disabled physical fields. Enabling it generates
angular offsets about that region's centre. The redundant explanatory sentence
was removed. WCS/Physical tooltips now explicitly say "Analysis FITS file".
Region coordinate changes still require regenerating the selected regions' axes.

Both offset types use the existing spherical sky-offset rotation, including its
projection-specific pixel-centre convention. Main axes use the Analysis cube
bounds and regions use their existing bounds. Angular labels automatically share
arcseconds, arcminutes or degrees across both spatial axes and all projections.
Positive angular ticks carry an explicit plus sign. Titles identify the units.
Spectral coordinates, tick locations and conventions retain their previous
behaviour. Physical axes retain their distance conversion and automatic length
units. Systemic distances still require a positive redshift.

The new main selections use the native FITS celestial frame. Other analysis tasks
continue receiving absolute native world coordinates. Region WCS/Physical/Offset
selection is independent of the main offset selection. Existing ICRS/Galactic
main selections continue to set the region sky frame as before.

## Implementation

- `physical_axes.OffsetSource` shares the existing rotation between
  `PhysicalSource` and `AngularSource`.
- `coordinates.build_model` accepts angular offsets and stores their centre,
  method and units. Offset tick solving avoids absolute-longitude wrapping and
  sexagesimal formatting.
- `analysis` saves the new settings, draws conditional fields and includes
  physical parameters in the main model reuse check.
- `mapping`, `region_axes` and `region_history` retain the region angular choice,
  applied snapshots, selected-only redraw and operation history.

## Validation

`check_offset_axes.py`: **72 checks passed** in background Blender 5.2.1. These
cover independent Astropy spherical-offset comparisons and tick residuals for
native/ICRS/Galactic frames, rotated high-declination sky coordinates crossing
RA zero, all three projections, automatic angular units, signed labels and
unchanged spectral ticks. Blender checks cover main physical/angular modes,
manual and systemic parameter changes, invalid-distance retention, independent
region settings/centres, selected-only redraw, regeneration, history,
save/reopen, cached physical model reuse and registration cleanup.

Existing `physical_region_axes` (**62 checks**) and `region_axes` (**348 checks**)
also passed. These include supplied M33 data, physical distance/scaling and
spectral conventions, region geometry, ownership and lifecycle.

The maintained manifest and script inventory include the two new focused checks.
All runs use disposable TEMP output, isolated Blender configuration, management
settings and image repository. Supplied FITS data and retained reference fixtures
were not modified. An initial direct check omitted repository isolation and its
save was rejected by a read-only database. The maintained runner's isolated
rerun passed. The first visual harness hid a category needed by viewer setup;
the harness was corrected without changing production setup code.

Native visual review inspected seven captures with a **300-pixel main toolbar**
and **509-pixel region panel**. The new main fields fit across two rows. Native
and angular modes hide them, region WCS shows only "Offset", and physical region
controls retain their previous row. Selection outlines remain visible. The first
captures used Blender's collapsed factory toolbar. A repeat with the toolbar
expanded verified the actual fields. No broad performance or full regression
suite was run for this addition. The regression inventory audit passed.

Rhys accepted the addition and requested full "Distance"/"Systemic" labels in
the two-row controls. This caption-only follow-up also includes his unchanged
coordinate configuration and region mapping help edits. No Blender checks were
rerun for these text changes. The captures below retain the earlier abbreviations.

Retained evidence: [72 checks](offset-axes/checks.json),
[native review states and widths](offset-axes/gui-checks.json),
[existing regression summary](offset-axes/regressions.json).
Native captures: [main native](offset-axes/main-native.png),
[main physical](offset-axes/main-physical.png),
[main systemic](offset-axes/main-systemic.png),
[main angular](offset-axes/main-angular.png),
[region WCS](offset-axes/region-wcs.png),
[region angular](offset-axes/region-angular.png),
[region physical](offset-axes/region-physical.png).
