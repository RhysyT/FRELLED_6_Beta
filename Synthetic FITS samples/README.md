# Synthetic FITS samples

Four completely artificial float32 cubes for testing FRELLED. No source observation pixels were used. Dimensions are **X × Y × channels**.

| File | Dimensions | Features | Size |
| --- | --- | --- | --- |
| [Synthetic_M33_shells.fits](Synthetic_M33_shells.fits) | 300 × 270 × 80 | Ellipsoidal shell, curved stream, bright knot and faint cloud | 25.9 MB |
| [Synthetic_M33_filaments.fits](Synthetic_M33_filaments.fits) | 300 × 270 × 80 | Helical filament, diagonal ribbon, compact cloud and faint envelope | 25.9 MB |
| [Synthetic_M33_layers.fits](Synthetic_M33_layers.fits) | 300 × 270 × 80 | Tilted warped layer with a cavity, separate knots and diffuse cloud | 25.9 MB |
| [Synthetic_NGC2903_ring.fits](Synthetic_NGC2903_ring.fits) | 816 × 1102 × 221 | Tilted ring, curved plume, small shell, bright knot and faint envelope | 794.9 MB |

Use **Export data range 0–1**, initially linear. All values are finite, non-negative, and normalized to a peak of 1. Roughly 68–74% of voxels are exactly zero. There is no random noise floor; faint extended features provide lower-intensity detail for exploring log/range controls.

Load one M33-sized sample normally, then select the others through **Multi-volume display → +** and press **Load selected file** for each. Use different palettes or tints for the entries. The NGC2903-sized sample matches the supplied NGC2903 cube's dimensions, so it can be overlaid with that cube; it cannot join an M33-sized assembly. Apply each source's appropriate export bounds when mixing synthetic and observed data.

These files have artificial zero-based pixel coordinates and arbitrary intensity units. Their dimensions match the supplied observations, but no physical/WCS registration or observational interpretation is implied. Spectral stretch defaults to 3.75 for the M33 dimensions and approximately 3.6923 for NGC2903.

[Projection preview](Preview.png) shows maximum-intensity projections on a common 0–1 scale. [samples.json](samples.json) records dimensions, ranges, empty fractions and sizes. The reproducible generator is [create_user_synthetic_cubes.py](../FRELLED%206/tools/create_user_synthetic_cubes.py); it refuses to overwrite existing sample files.
