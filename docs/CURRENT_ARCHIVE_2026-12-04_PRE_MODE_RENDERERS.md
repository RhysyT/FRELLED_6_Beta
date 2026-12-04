# Current handoff — Direct GPU flat 2D, 2026-12-03

## Scope and next action

Flat, single-volume 2D viewing is implemented in the development source and is
ready for Rhys's review. Direct GPU can remain selected when entering 2D.
XY/XZ/ZY, channel selection, sparse original indices, physical positions,
spectral stretch and playback use the existing 2D lifecycle. The GPU plane is
opaque and retains native colour controls, including encoded-zero handling.
The 3D intensity menu is hidden in 2D and restored with its appearance bank on
return. Eevee remains the default renderer and Standard the default intensity
method. [Implementation and evidence](intensity-shading/FLAT_2D.md).

**A tested boundary:** the post-view compositor covers native transparent
geometry in front of an opaque GPU plane. 2D therefore conservatively requires
Eevee when visible native mesh materials fail the existing opaque-material
recogniser. This includes transparency and unrecognised node graphs, even when
an object happens to be behind or outside the plane. The mode/renderer menus
explain the incompatibility. API changes and later scene edits use explicit
fallback confirmation. Cancel suppresses FITS rather than showing incorrect
ordering. No corresponding restriction was added in 3D.

Heightfields, more than one loaded cube in 2D, velocity colouring and half
precision remain on Eevee. The heightfield toggle now asks before switching.
In 3D, Direct GPU still permits several loaded cubes with only one visible at a
time. Simultaneous multi-volume overlays require Eevee. That policy was inspected,
not changed.

**Next:** Rhys reviews flat 2D and its conservative material fallback. Direct GPU
figures remain a separate assignment. Figures/animations still capture through
Eevee. No installed extension, release archive, public Help or remote branch was
updated. Export range policy and manual negative-range override remain accepted.
[Loading policy](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md).

## Rendering paths and accepted behaviour

2D reuses slice_gpu's continuous scalar transfer with opaque output. A channel
change replaces the scalar texture while retaining its shader, quad batches and
target. Only the active 2D projection is prepared. A visited projection retains
one current plane. Mode changes restore native object display types and release
preceding GPU renderers. The 2D depth pass recognises unmaterialled opaque meshes.
3D Standard retains its accepted legacy recognition policy.

Rhys reports essentially correct 3D viewing, occlusion and transparent-isosurface
appearance, with performance generally superior to Eevee. Maximum is under
consideration as the default after further checks. **The default is unchanged.**
Perspective opaque depth uses scaled reciprocal camera distance, retaining
precision with the existing 0.001/10000 clipping range. Standard uses ordered
slices. Maximum selects the largest encoded scalar with existing slice geometry,
then applies the display transfer. Other reductions retain rays. Exact Median,
unweighted Sum, finite masks and full spatial resolution remain.
[Occlusion and Maximum](intensity-shading/OCCLUSION_AND_MAXIMUM.md),
[perspective repair](intensity-shading/PERSPECTIVE_FIXES.md).

Live levels, independent colour/opacity ranges, logarithmic mapping, brightness,
contrast, tint and clipping remain. Sum has expanded live limits. Auto data levels
uses the central 98% of finite projected intensities. Rhys selected projected
Maximum as the fitting reference for Eevee and Standard. Help additions remain
placeholders. No shared PNG or bundle is rewritten for finite masks. Older data
without retained masks needs its original FITS source once.

Renderer/intensity changes remain locked through the first ready draw in the
initiating window. Failure/cancellation/loading/unregistration release the guard.
Unexpected GPU failures offer Eevee or Cancel. Accepted fallback selects Eevee
and Standard. Cancel retains GPU and restores a preceding working method where
possible, otherwise FITS remains suppressed with a reason. Approximate colour
retains its explicit confirmation. Session auto-perspective remains disabled.
[Transition lock](intensity-shading/TRANSITION_LOCK.md).

## Validation and practical limits

This task passes 112 isolated-plane/M33 lifecycle assertions, the existing 397
numerical volume/finite-mask assertions, 19 GPU confirmation checks, 26 transition
checks and two native heightfield-confirmation checks. XY/XZ/ZY screenshots,
normal 2D controls, the heightfield control and its confirmation were inspected.
Materialled and unmaterialled opaque quads agree with Eevee in front of and behind
a uniform slice in orthographic/perspective views. The transparency failure was
retained and its conservative fallback tested, including Cancel.

Blender 5.2.1 / RTX 2060 / OpenGL checks use isolated resources and numbered runs
under ../Beta Release Testing/P59/. The retained P55 project was opened without
saving. FITS inputs, shared PNGs, project assets and normal preferences were not
rewritten. Detailed receipts and harness corrections are in the feature report.
No new FPS benchmark, native Linux or Vulkan check was run. Prior full-resolution
VC1 timings and production perspective/occlusion evidence remain in their reports.

**Unresolved Vulkan report:** switching VLAGPS from Maximum to Standard once
produced continuous VK_ERROR_DEVICE_LOST messages and required Blender to close.
It is not reproducible. Resource lifetime, transient memory pressure and driver
fault remain hypotheses. The interface lock is not a diagnosed Vulkan repair.
General transparent sorting and overlay occlusion remain bounded limitations.

## Release and continuity

Development remains on phase3-project-assets, with Phase 5 accepted at
phase-5-complete. Main retains Phase 2. The public beta repository is the sole
origin. No push is authorised here. [Git scope](LOCAL_GIT.md).
The preceding handoff is preserved in the
[pre-2D archive](CURRENT_ARCHIVE_2026-12-03_PRE_FLAT_GPU.md).
Preserve supplied FITS, immutable PNGs, project assets and selection behaviour.
[Storage](phase5-developer-tools/stage27/README.md),
[public release](stage49-public-release/README.md), [local Help](local-help-menu/README.md).
