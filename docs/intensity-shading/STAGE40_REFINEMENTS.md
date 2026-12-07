# Stage 40 figure and animation refinements — 7 December 2026

Rhys tested the offscreen export implementation with standard 3D still figures,
3D turntables, 2D heightfields and maps with annotations, and reported all passed.
This batch addresses his four subsequent requests. It does not close Stage 40
ahead of his review or authorise another roadmap stage.

## Turntable preview

`animation_recording.py` now keeps the shared figure capture settings with a live
GPU preview. `figure_export.capture_state` has a `live_preview` option, used only
by that recording path. The offscreen helper pauses the draw handler during each
explicit frame draw, then restores existing GPU suppression before the next live
redraw. This prevents native Standard accumulation from replacing Maximum in the
preview or flashing between frames. The saved frame and movie encoding routes
retain their selected shader.

The focused check leaves a recording active across native redraws, verifies
actual GPU draw status/method after two frames, and checks suppression and
cancellation cleanup. A screenshot records the live Maximum preview. The full
export regression also exercises the existing image and MP4 routes.

## Blackground behind maps

`figure_blackground.vertices` now includes the evaluated bounds of visible
generated maps when choosing depth. This uses the shared map-product tag, covering
planar maps, contours, surfaces and other generated map geometry. It excludes
axes and ordinary annotations. The projected outline still comes solely from the
parent region, so moving the backing further away preserves the region silhouette
in orthographic and perspective views.

The existing sync path recomputes this placement as maps are generated, moved,
hidden or regenerated. The check generates real M33 flux and peak-intensity maps,
moves the peak map behind the region, checks both camera types and a further map
move, and verifies that a distant annotation has no effect. The saved Print image
shows the peak map with its backing behind it.

## Altitude mouse dragging

The RNA property already declared a degree range of −90 to +90. Its stored ID
property, populated when adopting a camera transform, instead carried a soft
range extending to floating-point extremes. Blender used that stored range for
mouse dragging. Azimuth uses a separate getter/setter and did not have this
problem.

`camera_animation.altitude_ui` repairs the stored range, step and precision when
adopting or syncing a camera. This covers existing saved cameras without changing
their altitude. Native mouse-event checks move both Altitude and Azimuth by about
0.5 degrees for the same 24-pixel drag. The check also simulates an older unbounded
stored range and verifies its repair.

## Movie browser and project selection

The movie-path operator now uses the existing `project_folder.output_operation`
gate. If a valid project is missing, it offers "Choose / create folder" or
"Use FITS file location" directly. After declaration and the normal project save,
the pending operation resumes in the original view and opens the movie browser.
No camera remains an immediate cancellation.

This reuses the established cancellation, image-placement and deferred-browser
handling. The native test checks cancellation, chooses a disposable project,
keeps the retained fixture's borrowed PNGs in place through the existing placement
decision, and checks the resumed movie browser and its default Movies directory.
The retained source blend's hash is checked afterwards.

## Evidence and bounds

The batch passes [21 focused checks](refinements/RESULTS.json) and
[60 export regression checks](refinements/EXPORT_REGRESSION.json).
Retained examples show the [live recording preview](refinements/recording-preview.png),
[peak map with blackground](refinements/peak-blackground.png),
[project offer](refinements/project-offer.png) and
[resumed movie browser](refinements/movie-browser.png). The
[before](refinements/ALTITUDE_BEFORE.json) and
[after](refinements/ALTITUDE_AFTER.json) Altitude metadata and
[focused log](refinements/CHECKS.log) retain the range and native-drag evidence.
Disposable runs are under `../Beta Release Testing/P63/`. Each run uses explicit
isolated Blender resources, management settings and an image repository. New
projects and generated maps belong to those disposable folders. No source FITS,
existing PNG set, retained P55 blend or normal Blender preferences are changed.

The existing offscreen export regression was rerun under `P62/` against the final
source. Earlier particle, velocity and mode suites were not all repeated for this
batch. Native Linux and other GPU/backend checks remain pending.

To repeat the focused Windows checks:

```powershell
./tools/run_offscreen_export.ps1 -Check refinements
```

The report's scope remains these four refinements, with the accepted colour and
FITS/particle occlusion limits from the [export implementation](GPU_EXPORT.md).
