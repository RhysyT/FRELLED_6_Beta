M33 MINIMAL TRANSPARENCY COMPARISON

To try this test, open M33_Minimal_Transparency.blend directly in Blender 5.2.1.
FRELLED, FITS files and image folders are not needed. The file contains no scripts.
The display is deliberately just a translucent blue stack, not an M33 image.

The scene selector near the top right offers six scenes:

  A_XY_080_planes    80 planes, one minimal material for each plane
  A_XZ_270_planes   270 planes, one minimal material for each plane
  A_ZY_300_planes   300 planes, one minimal material for each plane
  B_XY_080_planes    80 planes, a single shared minimal material
  B_XZ_270_planes   270 planes, a single shared minimal material
  B_ZY_300_planes   300 planes, a single shared minimal material

The file opens on A_XY_080_planes. Each scene draws just its named projection.
Unlike FRELLED, this file does not switch projections automatically while orbiting.
The other scenes provide explicit comparisons of those projections.

The supplied M33 cube has 300 x 270 x 80 voxels. Each complete A or B set therefore
contains 650 planes. The spectral dimension is stretched by 3.75, matching
FRELLED's automatic initial stretch. Each projection uses one mesh with a quad
for each plane, matching FRELLED 6's arrangement. The A scenes also retain its
per-slice material slots. The B scenes test sharing one material instead.

For the comparison, it would help to:

1. Allow the initial shader compilation to finish.
2. Try rotating, panning and zooming in each A scene, then its matching B scene.
3. Compare normal and smaller window sizes, using approximately the same view.
4. Note which scenes feel smooth or sluggish. Rough observations are enough.

Material Preview is selected when the file opens. If the stack appears as a
solid grey shape, selecting Material Preview restores the intended material.
The view starts centred on the cube. Alt+Home can centre it on the 3D cursor again.
The objects remain selectable. Plain Blender's own input settings apply.

Interpretation:

If A is smooth while FRELLED is slow, geometry plus simple transparency is
manageable. Images, the full material or FRELLED's live updates remain candidates.
If B is much faster than A, the per-slice material arrangement warrants attention.
If both are slow and smaller windows help, simple transparent-stack drawing is
already expensive on that graphics setup. That still does not identify a driver
bug or establish a fundamental limit.

This removes image sampling and the full FRELLED shader together. It does not
separate their costs. Uniform transparency covers more of each plane than an
astronomical image normally would, so it is a baseline rather than a pixel-exact
reproduction of M33's workload. There are no WCS axes or FRELLED update handlers.

The optional Linux command, after opening a terminal in this extracted folder:

/home/rhys/Programs/blender-5.2.1-linux-x64/blender M33_Minimal_Transparency.blend

On a different machine, the executable path needs that machine's Blender location.
