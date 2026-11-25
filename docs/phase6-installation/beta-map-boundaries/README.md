# Fractional map boundaries — 25 November 2026

Production-source changes for Rhys's final functionality batch. No extension or
installer was rebuilt and nothing was pushed. Rhys subsequently confirmed that
all requested changes work perfectly. Native Linux checks remain pending.

## `viewer/analysis.py`

The "Default" item now has the requested description:
"Use the native spectral quantity, rest frequency, and convention. Overrides the GUI value."
The property name supplies the tooltip heading "Spectral axis convention".
The panel explicitly suppresses its inline label to retain the existing layout.

Coordinate behaviour was checked without changing its implementation.
`coordinates.Source` uses the header's native spectral WCS in "Default", including
analysis header edits. Changing the GUI rest frequency does not replace a header
rest frequency. Without a header rest frequency, the existing fallback uses the
GUI value where required. Other conventions use the GUI rest frequency for output
conversion. The focused fixture checks "Default", "FELO", edited rest frequency
and edited spectral reference value, and verifies that the original FITS header
was not written.

## `viewer/navigation.py`

Resolver status uses the shared wrapping helper's normal 50-pixel margin instead
of its former 95-pixel margin. The inspected
[panel screenshot](coordinate-navigation.png) shows the production Navigation
draw with a synthetic resolver reply, alongside the production coordinate draw.
No live resolver request was made. A separate panel identifier expands the
coordinate draw for this disposable review because the template retains its
collapsed state even after the class's default is changed.

## `viewer/maps_science.py` and `viewer/maps.py`

Previously, selecting pixel centres and drawing their complete outer footprint
could leave gaps or extend outside a fractional region. The four scientific image
products now include every spatial pixel overlapping the region. The visible
four-vertex face follows the exact region bounds, clipped to the spatial extent
of the FITS cube. Explicit UVs locate that face within the extracted image's
original pixel footprint. No loose vertices or image resampling are needed.

This applies to integrated flux, peak flux, velocity and velocity dispersion.
The existing spectral channel selection and moment calculations are unchanged.
The shared `extent` function retains centre selection by default for its separate
flux-sum/voxel caller. Only scientific image extraction requests spatial overlap.
New edge pixels can affect the map's reported range because their visible parts
now fill the region. There is no spatial area weighting of their values.
Existing generated maps retain their saved geometry until regenerated.

[148 focused checks](footprint.json) pass: independent numerical arrays for all
four products over eight region configurations, exact clipped face bounds,
reconstruction of native positions from UVs, native image sizes, rejection outside
the cube, unchanged centre-selection default, transformed-region generation,
and fractional geometry/UV/packed-image persistence after a supported project
save and reopen. The fixtures cover integer bounds, both fractional edge cases,
mixed rounding directions, a region narrower than one pixel, and lower/upper/all
cube-edge crossings.

The inspected [Eevee render](fractional-maps.png) uses the production image
materials. Yellow outlines show requested regions. The upper pair fills those
regions, while the lower pair stops at the cube edge. The existing
[82 scientific-map regression checks](scientific-maps.json) also pass, including
numerical formulas, invalid pixels, appearance, legends, ownership, generation,
deletion, transactional failure and save/reopen. Its logged outside-region error
is an intentional rejection test.

## Check tools and retained output

`tools/check_beta_map_footprint.py` and `tools/review_beta_map_panels.py` run through
`tools/run_beta_os_checks.py`. Final outputs are in
`../Beta Release Testing/OS1/fp2/`, `fpreg/` and `fpgui2/`, with separate existing
Blender resource directories, working products, image repository and management
settings. The runner checks expected output path lengths. No cleanup was done.
These were Windows Blender 5.2.1 checks using small synthetic FITS data.
All six affected/check Python files passed syntax parsing and scoped whitespace
checks passed. Task-owned GUI windows exited after capture.

Harness corrections during checking: the initial fixture lacked required numbered
region names. Earlier render drafts included unrelated region/legend objects,
which are now hidden during rendering. A repeated save into a retained output
folder correctly refused a conflicting region-history file, so the final run used
a fresh folder. These required no additional production changes.

The known native Linux executable is
`/home/rhys/Programs/blender-5.2.1-linux-x64/blender`.
