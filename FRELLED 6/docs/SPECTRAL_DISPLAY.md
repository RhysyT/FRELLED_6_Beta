# Spectral stretching and velocity colours

Implemented 12 September 2026. Phase 1, Stage 3 is partially delivered: these two components are ready for normal-use feedback; multi-volume display remains outstanding.

## Behaviour

Advanced display controls now contains **Spectral stretch** and **Stretch to cube** on one row. The factor starts at 1, has a soft slider range of 0–10, and accepts larger finite values within Blender's float-property limits. Negative values clamp to zero. Zero flattens Z; returning to 1 restores the original geometry. The button uses original `Nx / Nz`, giving **3.75 for M33**, regardless of sampling. Stretch applies to all prepared projections in both modes, including hidden objects, about the origin. It does not change mesh coordinates or reframe the current view. A successful replacement resets it to 1; cancellation, failed activation and export-only retain it.

The new **Velocity colour map** panel follows Advanced display controls. It has the requested label and a live Enable/palette row, without an Update button. It defaults to disabled and **Basic rainbow** (`jet`); all 27 existing palettes are available. Each mode remembers its own velocity settings. Main palette and tint settings remain remembered, but their controls are disabled while velocity colours replace them.

In 3D, velocity colours are pure channel colours. Intensity still supplies the existing opacity calculation, including range/log, overall opacity, Clip Alpha, encoded-zero masking and optional brightness/contrast. Colour-only range/log controls are disabled. Brightness/contrast affect this mode only through Affect transparency.

In 2D, the channel colour is multiplied by the effective live intensity transfer after brightness/contrast. Independent colours chooses which range/log supplies that intensity. Output remains opaque and encoded-zero pixels are black. Disabling velocity colours restores the previous intensity palette/tint behaviour, including its established palette-minimum treatment of encoded zero.

## Implementation

- `viewer/spectral.py` owns absolute Z transforms, original-index slice positions, the additional `FrelledSpectral` UV layer and material connections. Moving XY quads update their Z location and four spectral UV coordinates on frame changes. Original `SliceUV` remains explicitly connected and active for scalar images.
- `viewer/velocity.py` adds the shader branch and a 256×1 float palette image per mode. The spectral coordinate stores channel centres for XY planes and runs along the spectral rows for XZ/ZY. The shader clamps `floor(q * Nz)` to the original channel bounds, then looks up the legacy coordinate `channel_index / Nz`. Discrete bands therefore agree across projections and are independent of sparse indices and stretching, including zero.
- `viewer/geometry.py` builds version-5 shared appearance groups with a Spectral input. The existing 4-pixel parameter texture uses channel 13 for Enable and channel 14 for original Nz. Enable changes only the parameter pixels; velocity palette changes rewrite the same small lookup image. No velocity PNGs, scalar conversions, mesh reconstruction or material-slot rebuilds occur during these controls.
- `viewer/modes.py` retains velocity settings in per-mode appearance banks, excluding shared stretch. Saved viewers upgrade both active and inactive groups/meshes in place. Missing old bank fields explicitly receive disabled/Basic rainbow defaults. Playback, lazy construction and restoration use the shared spectral helper.
- `viewer/jobs.py` explicitly restores stretch during activation rollback. `runtime.py` and `gpu_preparation.py` use stretched extents for initial/preparation framing; live slider changes preserve the camera. `display_parameters.py` packs both control and velocity images on save. `ui.py` provides the controls and mode-dependent disabling.

The scalar exporter, cache identities, cache formats, main palette definitions and master blend are unchanged. The existing launcher loads the external source after restarting Blender.

## Checks actually completed

Evidence is under `work/viewer-checks/spectral-display/`. Tests ran with the project Blender 5.2.1 installation. Earlier evidence and the supplied FITS files were preserved.

| Check | Result and evidence |
| --- | --- |
| Geometry and lifecycle | `tools/check_spectral_lifecycle.py`, `geometry-lifecycle.json`: M33 Nx/Nz, factors 0/1/3.75/10/12.5, non-negative and finite RNA values, unchanged mesh coordinates and X/Y scales, original sparse positions/UVs, first/intermediate/last playback frames across projections, single-channel meshes in both modes. |
| Live resources | All 27 velocity palettes and repeated Enable/stretch updates kept object, mesh, material, image and group counts fixed after preparation. |
| Migration and persistence | Old M33 viewer upgraded without replacing meshes; both groups became v5. Old inactive velocity defaults, separate mode snapshots, packed lookup/control images and save/reopen with stretch 12.5 passed. |
| Import lifecycle | Actual import-only cache loads launched no worker. Staged cancellation and injected final activation failure preserved the old dataset, resources, stretch and appearance. Successful replacement reset stretch; lazy preparation inherited a later factor and created only the loaded XY projection. A real tiny scalar export-only job retained viewer resources and appearance/stretch. |
| Shader references | `tools/check_spectral_render.py`, `renders/checks.json`: **24 Eevee renders**. Velocity-disabled 3D and 2D output was pixel-identical to the pre-change v4 shader at the tested non-neutral palette/tint/brightness settings. Linear/log conversions, negative export minima, linked/independent and reversed ranges, Clip Alpha and optional brightness/contrast alpha were compared to float64 references from quantized PNG values. Velocity Enable and palette changes left 3D alpha pixel-identical. Maximum measured RGB error was **0.0004871** in scene-linear units. Opaque alpha was exactly 1. |
| Channel orientation | `tools/check_spectral_channels.py`, `channels/checks.json`: **28 Eevee renders** of a synthetic channel-labelled sparse cube. XY/XZ/ZY voxel-centre colours agreed with channel/Nz references from both viewing sides, at stretches 1 and 2.5, with first/last retained XY playback images. This also exercises combined-mesh ordering. |
| Visible M33 | `tools/check_spectral_gui.py`, `gui.json`: live stretch/Enable/palette changes, unchanged framing and resource counts, six orbit directions, first 2D preparation inheriting stretch 3.75, actual timeline playback and coloured XZ slices. GPU preparation used stretched extents and restored the view exactly. |
| Bounded NGC2903 | One cached **XZ-only, factor-4, 69-slice** import; replacement reset, live stretch/palette/intensity changes and fixed resource counts passed. No conversion worker, dense load or settled FPS-suite repeat. |
| Panel inspection | Initial full-window screenshots hid the new lower controls below the window edge. A second M33-only check temporarily hid the two unrelated file panels in its disposable session, exposing the actual display/stretch/velocity panels. `M33-spectral-panels-3D.png` and `M33-spectral-panels-2D.png` were visually inspected; text, alignment and disabled controls were correct. Product panel visibility was not changed by this check. |

The GUI checks used a disposable copy of the empty master and isolated Blender user resources. Blender's preference autosave stayed inside that isolated test directory. The master SHA-256 remains `B307D7F9CFA53906AAC24E635B2AF946670114AEEDC95560AA5EA7BDAF9529AA`.

During validation, the finite-value test initially expected Python infinity to revert to the preceding value. Blender clamps it to its finite RNA maximum before the callback instead; the corrected assertion checks the actual requirement that the stored factor is finite. No product change was needed for that test assumption. Migration was tightened before final delivery so old inactive mode banks cannot inherit the other mode's velocity Enable/palette.

## Remaining limits

These are bounded numerical and scripted GUI checks, not a new mouse-interaction/FPS benchmark. Rhys's normal-use assessment remains pending, especially with larger loaded sets. First shader compilation, GPU eviction or other Blender activity can still produce delays. Rendering references cover Eevee; Cycles-specific parity has not been established here. Zero stretch preserves coordinates/colours but overlapping flattened 3D slices and edge-on side projections naturally have degenerate geometry.

Colours follow original channel order, not WCS velocity ordering. WCS interpretation, moment maps, legends, multi-volume display, automatic opacity compensation and full-range scalar storage remain outside this update.
