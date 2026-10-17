# M33 Eevee material prototype

## Open and explore

Double-click **Open_M33.cmd** in this folder. It starts the project-local Blender 5.2.1, opens **M33_Eevee_5.2.1.blend**, and explicitly runs `collection_switcher.py`. It does not enable automatic Python execution globally. This launcher expects the current project folder structure.

The cube is already loaded and all 650 textures are packed into the approximately 8 MB blend file. Opening it needs no FITS processing or scientific imports. The standalone blend can be moved elsewhere; the launcher needs adjusted paths if moved.

- Middle mouse: orbit. Mouse wheel: zoom. Shift+middle mouse: pan.
- Numpad 7 / 1 / 3: XY / XZ / ZY. Ctrl plus those keys: opposite directions.
- Use **Material Preview** (the saved default after Rhys's successful test).
- With the pointer over the 3D viewport, F3 → **M33 Stop Switching** freezes the current projection; **M33 Start Switching** restarts it. Both commands are also in the viewport's **View** menu.
- If opening the blend directly with scripts disabled, it still shows the initial XY stack. Run its embedded `collection_switcher.py` in the Text Editor to start switching, or use the launcher.

No custom GUI is generated. The largest visible 3D viewport controls the three collections. Only one projection is visible at once; the script updates collection visibility only when the choice changes. A small hysteresis avoids flickering near equal viewing angles. It is a prototype for a single viewing window, not a multi-window display manager.

## What is being tested

FITS → greyscale slice PNGs → individual textured planes, with one stack for each orthogonal projection. There are **80 XY + 270 XZ + 300 ZY = 650 planes**, with no reverse-angle duplicates and no joined meshes. Every object's origin is at its own slice centre so Eevee can sort objects by depth.

FITS axes 1/2/3 map to Blender X/Y/Z respectively, centred at the origin with 0.01 Blender units per pixel. No WCS axes, physical-coordinate scaling, spectral stretching, sparse sampling or FITS analysis are implemented. This is an explicit coordinate convention for this prototype, not a claim of exact legacy scene-coordinate parity.

For each finite data value greater than 0.001:

```
s = clamp((log10(value) - log10(0.001)) / (log10(1.0) - log10(0.001)), 0, 1)
greyscale = s
opacity = s
```

Values at/below the lower cutoff and non-finite values become transparent black. This fixed mapping is baked into the images. It is not the later live scalar-transfer-function implementation.

Materials use an Image Texture with **Non-Color** input and **Closest** sampling, feeding an **Emission** shader and the factor of a **Transparent/Emission Mix Shader**. Strength is 1. There are no lights; world is black. Materials use **BLENDED**, transparency overlap enabled, backface culling disabled and transparent shadows disabled. Emission/Transparent is a deliberate lightweight equivalent of the emission/alpha intent in the supplied Principled-material recipe; it excludes unintended lighting contributions. Standard colour management is used, without AgX tone mapping.

## Texture precision

Textures are **16-bit greyscale PNGs**. One scalar feeds both colour and opacity, avoiding separate copies of identical greyscale data. Blender reads these as float image buffers; sampled decode errors were below 3.1e-8 relative to the encoded scalar. `use_half_precision=False` requests full precision for the GPU image to avoid discarding precision gained in the PNG.

On this dataset, rounding to 16-bit produced a maximum normalised-scalar quantisation error of about **0.00000763**, versus **0.00196** for rounding to 8-bit (approximately 257 times finer steps). This comparison concerns the mapped texture, not original measurement accuracy. No controlled visual 8-bit/16-bit comparison has yet established a perceptible improvement. Higher precision can help avoid colour/alpha stepping but cannot recover previously clipped data.

The supplied FITS stores 32-bit floating-point values. Neither that fact nor this prototype establishes whether the original measurements came from a 16-bit source. The display may still end in an 8-bit monitor/output image; fine texture precision can matter during compositing before that final conversion. Full-precision image buffers may cost more GPU memory; this small test does not set the large-cube policy.

## Verification and result

**Rhys's interactive verification, 2026-09-05:** after switching to Material Preview, the appearance looked “perfect”; view rotation worked correctly and updated the view correctly. This is the acceptance evidence for the first material/projection test. It does not yet establish joined-mesh performance or larger-cube suitability. The saved default was subsequently changed to Material Preview without changing the materials or texture data.

Automated evidence:

- Builder checked 16-bit PNG decoding and orientation for a middle slice of every projection.
- Reopened the packed blend in Blender 5.2.1, confirmed packed images and material flags, and rendered all six axis directions plus an oblique view.
- Compared six native-resolution axis renders with CPU back-to-front alpha compositing of the same PNG values. With antialias filtering minimised for that comparison, mean absolute sRGB errors were **0.00128–0.00148** (less than 0.4 of an 8-bit output step), with maximum errors below **0.00633** (less than two output steps). See `render-checks.json` and `review/`.
- The first filtered comparison had larger edge/detail differences; the repeated minimally filtered comparison separated raster filtering from transparency ordering. These are image-compositing checks, not measurements of astrophysical quantities.
- CPU comparison supports correct ordering/orientation in these six views. It is not an exhaustive test of all oblique directions, transparency modes or GPU hardware.

The assistant visually inspected the saved oblique render. Native GUI screenshot capture failed twice with `SetIsBorderRequired: No such interface supported (0x80004002)`, so no assistant mouse-orbit verification is claimed. A separate programmatic viewport-check launch did not produce its completion JSON during this session; it is not counted as a passed test. Rhys's direct observation supplies the interactive result.

During development, the new switcher initially assumed an `Event.timer` attribute, which Blender 5.2 does not expose. This was corrected to elapsed-time-throttled TIMER handling before final delivery. The final external and embedded scripts agree. No legacy source was modified.

The missing F3 commands were subsequently traced to missing menu entries: modern Blender searches menus, so registering the operators alone was insufficient. Both commands are now appended to the viewport View menu. Background Blender 5.2.1 checks verified both operator registrations, the menu callback's entries, no duplicate callback after running twice, and the Stop action. The updated embedded text was saved and reopened with unchanged object/mesh/material/image counts. Actual F3 visibility still needs interactive confirmation. Reopen through the launcher to load this correction. `tools/update_m33_switcher.py` reproduces this focused update and check without rebuilding the cube.

The first background render took about 24 seconds; subsequent small directional renders were below a second in that process. Those times include different warm-up conditions and are **not viewport FPS benchmarks**. The oblique preview is `review/M33_oblique.png`.

## Rebuild

From the project root:

```powershell
& './blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/build_m33_material_test.py
```

The builder reads only the reference M33 FITS, writes images and reports here, and saves the prototype. It does not execute FRELLED's legacy pipeline. The external `textures16/` directory allows inspection/reproduction but is not needed for viewing the packed blend.

Next step, when authorised: compare alternative plane/cube construction methods against this working separate-plane baseline. Keep this material test available for comparison.
