_This document needs work to describe the other intensity shaders which Direct GPU provides, but it should convery at least the basics of what this is._


# Direct GPU renderer details
FRELLED's "Direct GPU" renderer provides an alternative way to draw the FITS cube in the interactive viewport. It uses the same exported scalar images, slice positions and colour/opacity mapping as the supported Eevee lookup display, but draws the slices through FRELLED's own GPU shaders. Direct GPU is the default for new viewers, with "Standard accumulation" as the default intensity shader. Eevee continues to draw other scene objects.

The main benefit is responsiveness when navigating large cubes or changing their appearance. Region clipping can also remain much smoother. The gain depends on the machine, cube and scene. Practical tests have shown benefits on both TIMEWIMEY and Gallifrey, although Gallifrey remains slower. This is not a fixed speed multiplier or a guarantee for every graphics card.

## From scalar images to GPU drawing
The renderer starts with the images already loaded by FRELLED. It can use packed images when the external image files are unavailable. It does not read the original FITS array on every redraw or create another persistent image repository.

Each slice's scalar pixels are copied into a tile within a larger GPU texture. These textures are divided into pages which fit the graphics card's texture-dimension limits. The scalar pages use 32-bit floating-point storage for all four exported image formats (PNG8, PNG16, TIFF32 and EXR32). In a scene with several volumes, only the visible volume's slices are copied when preparing its pages.

Sampling uses the closest scalar pixel within each tile. Texture coordinates are constrained to that tile, so adjacent slices in a page do not blend into one another. The original slice coordinates and UVs determine where the samples appear. Slice order is retained across page boundaries and reverses when the viewing direction requires it.

The original Blender objects and materials remain available. During custom drawing, their display changes temporarily to "Bounds", suppressing native cube surfaces while retaining the objects for selection, outlines and fallback. Switching to Eevee restores their previous display type.

## Colour, opacity and accumulation
The [Eevee lookup shader](technical-eevee-lookup.md) already calculates a complete colour/opacity table for all 65,536 PNG16 codes. Direct GPU reuses that calculation. PNG8 values occupy the exact subset of entries numbered `257 × n`, where `n` is the stored byte value.

For PNGs, the shader reads the scalar and selects the corresponding table entry. TIFF32 and EXR32 can distinguish values closer together than one PNG16 step. For these formats the shader calculates colour and opacity directly from the floating-point sample, using the volume's own export encoding and live display settings. For example, narrowing the display range can reveal differences between two values that would have occupied the same PNG16 entry.

Both paths support live ranges, logarithmic mapping, colour scheme, tint, brightness, contrast, opacity and "Clip alpha". Changing these controls updates the appearance without uploading the scalar pages again.

The accumulation image uses RGBA16F: four half-precision floating-point colour/alpha channels, occupying eight bytes per output pixel. This is separate from the "Half precision textures" option. That option concerns the source data textures and must currently be disabled for Direct GPU. Full-precision source sampling and half-precision colour accumulation describe different parts of the pipeline.

Slices are blended in viewing order, with nearer slices attenuating the colour behind them. Their combined opacity follows the model in [How opacity accumulates](technical-opacity.md):
```text
Combined opacity = 1 - product(1 - individual slice opacity)
```
The resulting brightness is a visualisation of overlapping emission and transparency. It is not an integrated flux measurement. The current renderer does not implement maximum-intensity projection: faint contributions can still accumulate through many slices.

## Blender colour management
After the whole stack has accumulated, a final shader composites its image into Blender's viewport overlay. Blender processes scene imagery and overlays through different colour transformations. Directly supplying the accumulated scene-linear RGB to the overlay would produce an incorrect displayed brightness, especially for faint emission.

The compositor therefore converts the accumulated RGB to Standard/sRGB display values and then to the overlay's gamma-2.2 working representation. Alpha is retained. This conversion is performed once per output pixel, after slice accumulation.

The current supported Blender scene settings are:

| Setting | Required value |
| --- | --- |
| Display device | sRGB |
| View transform | Standard |
| Look | None |
| Exposure | 0 |
| Gamma | 1 |
| White balance | Disabled |
| Colour curves | Disabled |

These are separate from FRELLED's live appearance controls. Choosing "Direct GPU" with other Blender colour settings opens a warning. "Use Direct GPU anyway" draws FITS with the Standard/sRGB conversion, so its brightness or colours may differ from the other scene objects. Cancelling keeps the current renderer. Without that explicit choice, changing to unsupported settings in Blender's own colour controls triggers Eevee fallback.

The correction gives close agreement with the accepted Eevee comparisons, but combining the custom image with arbitrary native scene colours remains approximate. Exact pixel-by-pixel equality is not implied.

## Clipping and other objects
Viewport clipping uses the same world-space planes and tolerance as the native FRELLED route. Region and figure-camera clipping use the evaluated region's local bounding box, including its transform and tolerance. Combined clipping retains samples inside both definitions. Region/camera clipping affects the FITS cube only. Viewport clipping also affects the opaque depth pass described below.

Enabling "Region clip" switches the single active selected region to "Wire" once. Its display can be changed afterwards. Disabling clipping retains the current display choice.

For recognised opaque mesh materials, FRELLED draws cached object geometry into a separate depth buffer before drawing the cube. Cube samples behind an opaque surface are rejected. An object in front of the cube can remain unobscured, while an object inside it receives contributions only from the slices in front of its surface. Opaque scientific maps remain opaque at invalid pixels as well.

The recognised materials include direct Emission, Diffuse and Glossy outputs, Principled materials with constant opacity 1, ordinary opaque non-node materials and FRELLED's opaque scientific-map output. Opaque survey images use a recognised Emission output. This is a bounded set of material graphs, rather than a second implementation of Blender's material system.

Hidden, wireframe, "Bounds" and "In Front" objects do not act as opaque blockers. Curve contours, text, particles and vectors have their own drawing paths. They can be drawn alongside the cube, but full mutual occlusion is not established for those combinations.

Transparent surfaces cannot be represented by an opaque depth buffer. Useful transparent plane maps have been confirmed in practical use, but general transparent ordering remains limited. Isosurfaces or other complex surfaces may be covered by the FITS display. To inspect them, the available choices include hiding "Show FITS" or using "Eevee".

Mesh artifacts can occur, especially around detailed silhouettes and during rotation. Different sampling of native objects and the custom volume/depth image can contribute to edge differences. The exact cause of every reported artifact has not been established. The 3D cursor can also be attenuated or covered at high cube opacity because it lies below the final custom composition. These remain accepted limitations of the optional renderer.

## Resolution, preparation and memory
"Viewport pixel size" controls the custom accumulation resolution. A value of 2 uses approximately half the viewport width and height, reducing the number of output pixels to roughly one quarter. The result is enlarged using nearest sampling. This reduces drawing work but can make edges and small features coarser. "Automatic" currently uses a factor of 1 for Direct GPU.

The first time a volume is shown, FRELLED prepares its loaded projections and retains them for rotation and subsequent blinking. Showing another volume for the first time can therefore take longer than switching back. GPU memory use grows with the volumes shown. "Sparse factor" continues to change which physical slices are drawn, with the associated effects on detail and accumulated opacity.

Scalar pages require approximately four bytes per allocated texel, including unused tile space. A full RGBA32F lookup texture requires 1 MiB. The colour target requires eight bytes per output pixel, with approximately four additional bytes per pixel when opaque depth is needed. Cached opaque geometry, native images and driver allocations add further memory use. These figures describe individual resources, not the entire application's memory footprint.

Resources are owned by scene, projection and viewport context. Additional views can therefore increase memory use. GPU handles are runtime resources, not saved project data. Loading, undo, dataset replacement and teardown invalidate or release the relevant resources. Packed projects rebuild the custom resources from their saved images.

The normal drawing path does not read completed GPU images back to the CPU. Hardware limits or resource failures can still prevent activation. FRELLED restores Eevee and reports the reason. After a drawing failure, switching "Renderer" to "Eevee" and then back to "Direct GPU" allows an explicit retry.

## Current support and exports
Direct GPU can display one FITS volume at a time in 3D. PNG8, PNG16, TIFF32 and EXR32 are the formats of the generated slice images. The input cube is still a FITS file. Full precision textures are required.

To blink between loaded volumes, use the eye buttons in "Multi-volume display". Showing one volume hides the others. Clicking its eye again hides it, leaving the other scene objects in view. Selecting a row chooses which volume's appearance controls to edit. A newly added volume is shown immediately. When switching from Eevee with several eyes enabled, Direct GPU keeps the selected volume if it is visible, otherwise the first visible volume in list order. To overlay volumes, select "Eevee" beside "Blink mode", disable "Blink mode" and enable the required eyes.

"2D" automatically uses Eevee and restores the preceding renderer on returning to "3D". "Multi component" is available only with Eevee. Half precision textures, "Wireframe", "Plain surface" and starting VR retain their confirmation before leaving Direct GPU. Disabling half precision, returning to "Full data" or "Fully rendered", or ending VR can offer to restore a previously used Direct GPU renderer. "Continue with Eevee" keeps Eevee and the newly selected setting. "Restore Direct GPU" is on the right. Clicking outside or pressing Escape leaves this choice pending until a button is selected. Known occlusion artifacts still allow normal use of Direct GPU.

"Velocity colour map" works with Direct GPU for a single volume. Enabling it selects "Standard accumulation" and remembers the previous intensity shading. Disabling it restores that choice. Selecting another "Intensity shading" asks whether to disable velocity shading or cancel the change. Channel colours follow the same original spectral channels as Eevee, with intensity controlling opacity.

Native Blender controls, background rendering, display preparation and GPU allocation failures can still cause temporary native drawing.

Saved figures and camera animations currently use Eevee, with this policy stated in their panels. Capture temporarily restores native cube drawing and restores the interactive state afterwards, including on cancellation or failure. The existing scientific analysis and map-generation operations continue to use their own data-processing paths.

Implementation reference: `viewer/direct_gpu.py` manages eligibility, activation, composition and lifecycle. `viewer/slice_gpu.py` packs and draws scalar pages. `viewer/opaque_gpu.py` supplies recognised opaque depth. `viewer/gpu_clipping.py` supplies clipping coefficients. `viewer/lookup_transfer.py` defines the shared lookup, and `viewer/figure_export.py` and `viewer/animation_recording.py` manage native captures. See also [Encoding precision and dynamic range](technical-encoding.md) and [Improving performance](improve-performance.md).
