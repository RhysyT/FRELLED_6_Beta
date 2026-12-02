# Revised projection demo: occlusion and launcher

The later [cost measurement and ordinary-launch diagnosis](COST_AND_LAUNCHER.md)
supersede the launcher uncertainty below. The blend itself is unchanged.

2 December 2026. **Demo only, awaiting Rhys's occlusion review and production GUI
instructions.** Rhys accepts the usefulness of all six modes, wants Sum to remain
unweighted and wants "Fit contrast to view" preserved. "Faint detail" was useful
in the demo but is not expected to need a separate production control. Production
implementation is explicitly deferred until after this review and the GUI discussion.

## Revised file

The new demonstration is in `../Beta Release Testing/P51/M33-projection/`, relative
to the checkout root. To open it, use `Open_M33_Projection.cmd` beside
`M33_Projection.blend`. The original P50 demonstration was not overwritten.

The initial "Sky" view has three spheres: cyan in front of the cube, orange inside,
and magenta behind it. The green cube and 3D cursor are outside the volume.
"Opaque object occlusion" switches ray termination off/on for comparison.
Normal Blender objects can be added. A sun light makes added ordinary materials
visible in Material Preview. The existing controls and view presets remain.

## Cursor, scene composition and depth

The original builder explicitly hid the native 3D cursor. Its fullscreen opaque
image also covered the native scene, even where no cube sample was present.
Simply showing the cursor would not have made a useful occlusion experiment.

The revised shader returns zero colour/coverage for rays without included samples.
The final image uses premultiplied composition over the native scene, with dark
pixels allowing the scene to show through. For each reduced RGB pixel, coverage
is its largest display RGB component. Accumulation also retains at least its
computed alpha. This preserves the first demo's RGB appearance against black.
It is a display convention, not a physical opacity of a maximum, mean or median.
Composition is in display space and does not establish exact mixed-colour parity
with the production renderer.

A separate evaluated-mesh depth pass records the nearest recognised opaque
surface. Every ray stops there. Maximum, sum, mean, median and minimum use only
included samples in front of that surface. Accumulation composites only that
foreground segment. The sample grid and unweighted sum are unchanged.
"Fit contrast to view" uses the same opaque termination.

The depth pass recognises simple opaque material outputs and ordinary meshes
without material slots. Transforms are evaluated every draw, and geometry changes
invalidate cached batches. Hidden meshes, wire/bounds references and "In Front"
objects do not stop rays. Solid shading treats visible solid meshes as opaque.
In Material Preview, transparent or unrecognised material graphs do not stop rays.
This is a separate, bounded probe implementation following production's opaque
mesh approach. Production modules were not changed or imported by the embedded demo.

The native cursor is now enabled and visible outside the cube. Overlays can still
be attenuated when projected over bright data. Transparent objects, curves and
text do not receive general interleaved depth sorting. Pixel-size differences at
mesh silhouettes and mixed colours remain limitations for assessment. F12 and
FRELLED exports still do not capture this viewport-only probe.

## Launcher

The revised command file selects its own directory, constructs an explicit blend
path, checks both files, and starts Blender with trusted startup enabled before
the blend argument. It retains `FRELLED_BLENDER` and forwards additional arguments.
Missing files produce a visible diagnostic.

The actual `.cmd` was exercised from another working directory, with spaced paths,
and the resulting Blender process verified the intended `bpy.data.filepath` and
embedded startup. The original launch failure was not reproduced or attributed
to a specific cause. No global script trust or normal preferences were changed.

## Checks and images

The revised delivery passes:

- 223 numerical, controls, save and lifecycle checks from the first demo suite.
- 265 occlusion/launcher checks, including fourteen native captures.
- Nine fresh-process saved-copy checks, including cursor visibility, reference
  meshes, occlusion state, controller identity and the unchanged supplied FITS hash.

[Base checks](occlusion/checks.json), [occlusion/launcher checks](occlusion/occlusion-checks.json),
[reopen checks](occlusion/reopen.json), [build record](occlusion/build.json).
The external test source is [check_projection_occlusion.py](../../tools/check_projection_occlusion.py).

The independent NumPy oracle checks axial/reversed/oblique rays stopped before,
within and behind the cube, plus sparse/cutoff perspective rays. Actual rasterised
mesh tests cover adding a mesh without materials, moving it and editing its
geometry. Counts agree exactly and the foreground reductions meet the same
numerical tolerance. The largest tested absolute reduction difference is below
0.000018. The very small tilted-plane raster has a depth tolerance equivalent to
less than 0.003 voxel, while its reduction/count checks remain independent and
unchanged. Accumulation has a separate foreground-subset reference. Transparent
mesh exclusion and zero volume contribution in front of the cube are also checked.

All six modes were captured in sky and oblique views, and maximum was also
captured with occlusion disabled in each view. The images were inspected: the
front object remains clear, the embedded object receives only foreground data,
and the rear object is visible through dimmer projection pixels. Median/minimum
can cover much of the rear scene because their chosen contrast makes noise bright.
The cursor and outside reference are visible. These are native Windows results,
not Linux or production-integration validation. No task-owned Blender process remains.

![Sky occlusion comparison](occlusion/sky-occlusion-comparison.png)

![Oblique occlusion comparison](occlusion/oblique-occlusion-comparison.png)

[Native controls and cursor](occlusion/sky-maximum-depth.png),
[maximum with occlusion disabled](occlusion/sky-maximum-no-depth.png).

**Next:** Rhys tests the revised demo, then describes the desired production GUI.
No production changes are to be made before that discussion.
