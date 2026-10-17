# Scientific image maps

Implemented and accepted by Rhys on 24 September 2026 for Stage 8. The four true image-map products are:

- Integrated flux
- Peak flux
- Flux-weighted velocity (moment 1)
- Velocity dispersion (moment 2)

## Use

Choose an Analysis FITS file, select one or more regions, then use **FITS Analysis → Region mapping**. Choose the map and press **Generate**. Generation replaces only the same product belonging to the selected regions. The region switches to wire display so the map is not concealed.

**Select**, **Delete** and **Visibility** act on the chosen product for the selected regions. Appearance controls update existing selected-region maps without rebuilding their meshes. Statistics report the full finite range and the 5–95 percentile range in physical units.

## Scientific calculation

Spatial pixel centres inside the region determine the rectangular map footprint. The region's spectral extent determines the channels. Bounds outside the cube are clipped, while a region missing an axis completely is rejected.

For intensity `I`, spectral coordinate `v`, and the absolute coordinate width `Δv` measured at each channel boundary:

- Integrated flux: `Σ I Δv`
- Peak flux: `max(I)` over finite samples
- Velocity: `Σ(I Δv v) / Σ(I Δv)`
- Velocity dispersion: `sqrt(Σ(I Δv v²) / Σ(I Δv) - velocity²)`

Channel coordinates and widths use the selected Analysis convention and rest frequency. This preserves the simple legacy result on a linear spectral axis and also handles nonlinear or spatially correlated WCS axes. Signed intensity weights are retained. A moment pixel with no finite samples, zero total weight or invalid variance is transparent.

Integrated-flux units combine the FITS `BUNIT` with the Analysis spectral unit. Peak flux keeps `BUNIT`. Velocity and dispersion use the Analysis spectral unit.

## Display and placement

Each result is a four-vertex plane carrying a packed floating-point scalar image and colour-scheme lookup image. Actual/Normalised endpoints, Linear/Log stretch, colour scheme, brightness and contrast are live shader controls. Packed images persist in saved `.blend` files.

Opaque display makes every finite map pixel opaque. Transparent display uses the transferred image intensity as opacity and multiplies it by **Opacity**, so the slider is the maximum possible opacity. Invalid pixels remain transparent.

All planar products owned by one region share its rear spectral boundary. Scientific maps and survey-image variants are ordered deterministically and separated by exactly one Blender unit along the spectral axis. Surveys are placed behind the scientific maps. Deleting a product closes the gap. Spectral-stretch changes restack the complete group without changing the one-unit separation.

Each map also has a data-value colour bar in the XY/front view. It prefers five labelled ticks at rounded values on a 1/2/5 × 10ⁿ interval, accepts four or three, and falls back to evenly spaced ticks if necessary. Short unlabelled ticks mark fifths of the major interval. Tick positions and physical labels follow the current displayed range, including a reversed range. The gradient follows the map's colour scheme, Linear/Log transfer, brightness and contrast. The bar is packed into the `.blend` file. Only one bar is visible for each region, in this priority: isosurfaces, renzogram, integrated flux, peak flux, velocity, velocity dispersion, integrated flux contours, peak flux contours. Hiding or deleting a higher-priority product reveals the next bar. As with the renzogram and isosurface bars, it replaces the right-hand declination labels while visible. Existing saved scientific maps acquire their bars on the next viewer update. [Contour-specific bars and checks](FLUX_CONTOURS.md).

The visibility buttons act independently on their map products. Colour-bar objects are excluded from the button state, since priority can hide a bar while its map remains visible. In particular, peak flux can be hidden and revealed while a renzogram stays visible.

## Validation and limits

Blender 5.2.1 checks:

- `tools/check_scientific_maps.py`: 82 synthetic checks covering exact formulae, units, invalid/zero-weight samples, bounds clipping, all four operators, packed textures, ownership, survey coexistence, one-unit stacking, live appearance, transparency wiring, scaling conversion, colour-bar priority, rounded major/minor tick values and live positions (including reversed ranges), independent visibility button counts and the peak flux/renzogram toggle case, live colour/range updates, rename-safe actions, failed-generation rollback, deletion, save/reopen, saved-map bar migration and resource cleanup.
- `tools/check_scientific_maps_m33.py`: 27 checks on a 40×40-pixel, 20-channel region of the supplied M33 cube. All four maps generated with finite ranges, physical units, packed 40×40 textures and one-unit stacking.
- `tools/review_scientific_maps_viewport.py`: an Eevee review of two transparent maps stacked over an opaque blue plane. The inspected result shows both map textures, per-pixel opacity differences, the invalid-data hole and one integrated-flux colour bar labelled at 0, 20, 40 and 60 with smaller ticks between. Evidence is in `work/viewer-checks/scientific-maps/`.

The native-window automation bridge did not expose the launched Blender window, so the final visual evidence is a bounded Eevee render rather than a mouse-driven Material Preview session. No full volumetric FITS display was loaded for these checks. Map-to-map and map-to-survey overlay are covered; simultaneous appearance with volumetric FITS planes remains a non-critical review item. Arbitrary four-dimensional FITS/HDU selection has the same wider limitations as the existing Analysis path.
