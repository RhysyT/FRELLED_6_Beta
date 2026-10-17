# Native views and voxel coordinates

Implemented 12 September 2026, following Rhys's acceptance of spectral stretch and velocity colours.

## Final coordinate contract

Rhys clarified that the cube itself should be reoriented, not the keyboard shortcuts. Data coordinates `(x, y, channel)` map to Blender `(X, Y, Z) = (x, channel, y)`. The sky therefore occupies Blender X/Z, with the spectral axis along Blender Y. Native Numpad 1 (Front) shows data XY; native Numpad 7 (Top) shows data XZ. Ctrl selects the opposite native views. No keymap overrides are installed.

The lower-left corner of each image starts at zero in its in-plane coordinates. An image of width/height N spans 0 to N, so each pixel occupies one Blender unit. Slice image n is placed at perpendicular coordinate n, not n+0.5. This is the explicit image-plane convention requested by Rhys, rather than a half-voxel-centred plane convention. Spectral image n lies at Blender Y = n * stretch; channel 0 stays exactly at zero. Side-projection texture rows retain their normal full-pixel footprints and original channel colours. Future pixel/WCS tools must distinguish image-plane indices from texel-centre positions within an image.

Stretch changes only Blender Y and remains shared between modes. Sparse slices retain their original indices. Framing and GPU preparation centre on `(Nx/2, Nz*stretch/2, Ny/2)` with extents in voxel units. Slider adjustments still preserve the current orbit centre/distance; importing another cube uses its centre.

## Implementation

- `viewer/geometry.py`: unit-sized, corner-based image quads; logical projection normals use the shared physical-axis mapping; 2D quads keep their perpendicular local coordinate zero and move through object location.
- `viewer/spectral.py`: data-to-Blender mapping, original-index positions, Y stretching, spectral UVs and in-place saved-viewer migration. Owned meshes carry coordinate version 3. Legacy centred 0.01-unit coordinates are converted once, snapping old float32 round-off back to the exact integer grid. Existing faces/materials/images remain; active and inactive modes migrate. The temporary development version-2 convention is also readable. Saved relative pan/zoom is transformed to the new units/orientation; repeated reopening is idempotent.
- `viewer/runtime.py` and `gpu_preparation.py`: new centre and voxel-unit extent for framing/preparation. Native Front exposed Blender's orthographic grid; FRELLED viewport setup now disables it alongside the previously hidden floor/axes. Selection outlines remain enabled.

The scalar PNG exporter/cache, shader transfer functions, palettes, UI and keymaps are unchanged. Velocity coordinates still identify original channels and survive the physical axis change. The earlier spectral-display report remains historical evidence; this coordinate contract supersedes its centred/spectral-Z geometry assumptions.

## Completed checks

Evidence: `work/viewer-checks/voxel-coordinates/`.

- `tools/check_voxel_geometry.py` / `geometry.json`: old populated v5 viewer migration keeps resources, mesh identities and appearance; spectral UVs agree within 1e-6. Migrated vertices exactly match fresh geometry. Factors 0/1/3.75/12.5, both modes, sparse first/last playback, channel-zero anchoring, repeated reopen and save/reopen pass. New 2D/3D construction also uses the new convention. A separate background v4-viewer upgrade passed.
- `tools/check_voxel_channels.py` / `channels/checks.json`: 28 Eevee renders of a synthetic channel-labelled sparse cube pass numerical channel-colour comparisons in XY/XZ/ZY, from both sides, at stretches 1 and 2.5, including first/last retained XY images in 2D. These outputs were rerun after the user's final axis/origin clarification.
- `tools/check_voxel_gui.py` / `gui.json`: a disposable sampled M33 import with isolated preferences passes simulated native Numpad 1/7 and Ctrl events, voxel-unit framing, unchanged framing during stretching, 2D channel zero at Y=0 and GPU preparation restoration. Native Front continues to work outside a FRELLED scene. The M33 Front screenshot was visually inspected.
- GPU restore testing initially used exact quaternion equality. Blender normalizes the Front-view quaternion on assignment, changing components by 5.96e-8; position and distance were exactly unchanged. The final check tolerates 1e-6 for quaternion components. No GPU-preparation implementation change was needed for this floating-point difference.
- The orthographic-grid property was verified in the local Blender API; its final suppression is a simple viewport-setting change after screenshot inspection. No additional full GUI run was made solely for that setting.

The preliminary shortcut-swap/integer-centre version was replaced after Rhys clarified the desired native-axis and image-corner conventions. Final evidence above describes the replacement, not that intermediate interpretation. No NGC2903 or settled FPS suite was repeated for this refinement. Normal mouse-orbit feedback remains pending. Custom edits to owned volume geometry/transforms are not preserved as authored scientific geometry during migration; unrelated scene resources are untouched. The development master and supplied FITS/cache images remain unchanged.
