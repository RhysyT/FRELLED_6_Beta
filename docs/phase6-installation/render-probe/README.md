# M33 minimal transparency comparison

Prepared on 19 November 2026 at Rhys's request. This is a standalone diagnostic
artifact, not a FRELLED runtime change or an installation candidate.

## Files and use

The local transfer is
`../Beta Release Testing/Packages/FRELLED_Minimal_Transparency_r1.zip`.
It contains one enclosing folder with `M33_Minimal_Transparency.blend`,
[README.txt](README.txt) and a SHA-256 manifest. The blend is about 410 KiB.
It can be opened directly in ordinary Blender 5.2.1 on Windows or Linux.
It has no images, external references, Text blocks, FRELLED startup or automatic
projection-switching scripts. No FITS inputs or installed extension are needed.

The maintained [builder](../../../tools/build_minimal_transparency_probe.py)
uses `viewer.work_paths` with `FRELLED_WORK_DIR` set to
`../Beta Release Testing/RP1/`. Final working outputs are under
`minimal-transparency-r2/`. The earlier r1 build is preserved. Sources are
authoritative; the diagnostic blend is a generated artifact outside Git.

## What is compared

The supplied M33 FITS header was read without modifying the file. It specifies
`NAXIS1=300`, `NAXIS2=270`, `NAXIS3=80`, with 32-bit floating-point input.
The scene matches FRELLED's voxel geometry, x/z/y display mapping and automatic
spectral stretch of `300/80 = 3.75`. Translation places the cube centre at zero.

| Projection | Planes in the active scene | A material slots | B material slots |
| --- | --- | --- | --- |
| XY | 80 | 80 | 1 |
| XZ | 270 | 270 | 1 |
| ZY | 300 | 300 | 1 |

Each projection uses one joined mesh with one quad per plane, matching FRELLED
6's current arrangement. Each complete A/B set contains 650 planes across three
scenes. Only the selected scene's projection is drawn. Scene names expose the
variant, projection and count. The saved initial scene is `A_XY_080_planes`.

Each A material contains only Transparent BSDF, Emission, Mix Shader and Material
Output nodes. Colour is constant blue and opacity is 0.02. B uses the same node
network and constants with one material shared across all its planes. Overlap is
enabled and culling/transparent shadows are disabled, as in the real slice
materials. Eevee viewport samples, reprojection, shadows and anisotropic filtering
match the viewer's relevant defaults. No lighting calculations or image sampling
are added. Objects remain selectable and selection outlines remain available.

This removes image sampling and the full transfer shader together. It does not
separate those costs or reproduce M33's spatially varying opacity. Constant
transparency contributes across the full plane. There are no WCS axes, FRELLED
panels or update handlers. It is a controlled baseline, not a pixel-identical
reproduction of the full viewer.

## Validation actually performed

The [saved-file checker](../../../tools/check_minimal_transparency_probe.py)
reopened the final blend in Blender 5.2.1 and passed all six scene audits:
plane/vertex counts, saved slice positions, per-slice or shared material slots,
minimal node types and alpha, render settings, no images/scripts/external paths,
and no FRELLED activation. The [audit](evidence/audit.json) retains the result.

Four real Eevee images were rendered: A/B for XY and ZY. Each A/B pair is
pixel-identical in the saved 8-bit RGB PNGs. This checks appearance equivalence,
not floating-point identity or interactive speed. The
[delivery receipt](evidence/delivery.json) records those comparisons, source and
artifact hashes, and the verified three-member transfer ZIP.

A separate visible Blender process opened the final artifact, drew Material
Preview and captured the [initial window](evidence/viewer.png). Its
[receipt](evidence/gui.json) records an NVIDIA RTX 2060, NVIDIA 576.88 and OpenGL
on the local Windows validation host. The window and scene were visually
inspected, including the fully framed [ZY rendered control](evidence/A_ZY_300_planes.png).
The test-owned GUI process exited. The background preparation saved splash
preferences only to the asserted isolated `RP1/profile/config` folder. It did not
write normal Blender preferences.

The first check attempt exposed an omitted `--` handling case in the new checker.
That checker was corrected before successful audits. The first build's optional
render camera cropped the cube, so the final build widened that camera and was
audited/rendered/opened again. Earlier jobs/logs remain under RP1. No FRELLED
runtime defect was fixed in this work.

**Gallifrey results received on 20 November:** both 80-plane XY scenes are smooth,
while the longer stacks remain laggy. Sharing a material helps XZ somewhat and
smaller windows help throughout. The [assessment and next tests](ASSESSMENT_2026-11-20.md)
retain interpretation, driver information and the limits of these observations.
No numerical Linux FPS or performance solution is established. Other machines'
minimal-probe results remain pending. The Windows checks above do not establish
Linux navigation parity.

## Navigation follow-up

Rhys confirms Robert successfully centred the viewport on the cursor (including
Alt+Home), but plain wheel input still appeared to pan and the orbit pivot seemed
not to update correctly. The installation was fresh. The mouse pointer was also
invisible until the splash was dismissed. These symptoms remain unresolved input,
navigation or startup/window-system issues. They are not attributed to a custom
keymap or user error. This standalone probe leaves Blender's input preferences
alone and can also provide a clean manual navigation comparison.
