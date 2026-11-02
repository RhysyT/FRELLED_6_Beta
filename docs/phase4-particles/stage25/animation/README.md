# Particle display animation — 2 November 2026

Ready for Rhys's review. Rhys accepted all manual checks for the preceding
[minor refinements](../refinements/README.md). This is the final assigned Stage 25
feature, with the requested parameter-reference addition. Phase 4 acceptance is
not inferred from the implementation or automated checks.

## Behaviour

"Set start display" and "Set end display" now record loaded particle components.
Each component has three animated values: opacity, custom RGB colour and size.
Opacity/size refer to their multipliers when the recorded end display selects a
data column. RGB affects "Custom" colour. Column colour schemes remain fixed.
GUI endpoints interpolate these values linearly. Existing IDs identify components
independently of their names or list order.

The animation code was checked: supported non-numeric settings use the recorded
**end display** throughout, rather than switching at intermediate frames. The
same rule applies to particle method, GPU/native choice, column choices, colour
scheme, log toggles, visibility, reader settings and display-transfer ranges.
Changing a setting after recording the end display requires recording it again.
The three values are the only particle endpoint/per-frame numeric overrides in
this addition. Vector appearance and particle display-transfer cuts do not gain
numeric animation parameters here.

Readable display files expose `PARTICLE_OPACITY`, `PARTICLE_RGB` and
`PARTICLE_SIZE` for the component selected in the end display. Other components
use `PARTICLE.<uid>.OPACITY`, `.RGB` and `.SIZE`. Export example display files to
obtain those stable prefixes. The endpoint CONFIG interface accepts
`particles={'active': {'opacity': ..., 'colour': [...], 'size': ...}}`, or a UID
instead of `active`. Non-numeric per-frame overrides and invalid numeric values
are rejected. Missing display-file entries retain the evaluated prepared values.

Particle-only scenes can be prepared without loading a dummy FITS volume. They
still need a region and figure camera. Scripted startup from a saved particle-only
viewer uses an existing region. The FITS-only startup path remains available.
The particle source frame is explicitly tied to animation time, independently of
the scene frame used for a 2D FITS slice. Sequence gaps retain their normal hold
behaviour. Source identities are checked before preparing/rendering, and missing
or changed particle files are reported. Sources remain external dependencies.

## Implementation and capture

`viewer/particle_animation.py` owns particle snapshots, batched frame assignment
and GPU capture. `animation_setup.py`, `animation_frames.py`, the pure-Python
recipe/display-file registries and generated run summaries use that data. Existing
recipes without a particle section retain their saved-scene settings. No template
or maintained launcher changes were made.

The actual render check showed that Blender's normal viewport-render operator
captures native points but omits custom GPU particle draws. For frames containing
GPU particles, an offscreen viewport supplies the native scene colour, then the
existing particle shaders draw with the output camera matrices. Sharp GPU points
precede SPH halos. Frames without GPU particles retain the previous capture path.
Temporary images and the offscreen framebuffer are released each frame.

Blender's offscreen colour copy supplies no scene depth. The GPU particle pass
therefore uses a fresh depth buffer: GPU particle ordering is retained, but the
captured native/FITS scene does not occlude these GPU particles. The known FITS
occlusion limitation is not fixed, and mixed GPU/native depth parity is not
claimed. Static vector capture, vector parameter animation, particle source-file
interpolation and tracking-camera integration are outside this addition.

## Validation

The maintained selection passed particle background/viewport checks, the existing
particle display-control check, Stage 16 log interpolation, and Stage 16 display
files (**five entries**). Later particle checks also test the exact suggested
template additions and restoring the fixed end choices from deliberately changed
live controls. Retained results: [focused run](focused-regressions.json),
[final particle checks](particle-regressions.json), [background](background.json),
[viewport](viewport.json), [worker rendering](render-result.json),
[M33 integration](mixed-render-result.json), and [inventory](inventory-audit.json).
The final particle runs passed **38 background** and **51 viewport assertions**.

The background checks cover endpoint interpolation, RGB/vector shapes, boolean
rejection, GUI numeric limits, fixed end modes/columns, custom values versus
multipliers, exact display-file overrides, source-change rejection, old recipe
evaluation, CONFIG aliases and the actual template function's locals-based
return. The template example is changed only in memory for that test.

The viewport check uses the normal "Run animation" worker. Actual three-frame
200x200 images contain sharp GPU, SPH, native points and a column-multiplier
component. Red-to-blue changes and image differences are checked independently
in four quadrants. A sequence with a missing middle frame checks particle time.
M33 was then loaded with sparse XY slices for one mixed frame. The FITS volume
was hidden to isolate particle colour assertions, and no FITS re-export occurred.
No other supplied FITS data was loaded. The existing Stage 16 regressions use
their own tiny generated cubes. The full suite was not run.

Inspected [start](start.png), [middle](middle.png), [end](end.png), and
[M33/particle integration](mixed.png). Early failures were a test-region naming
error, a solid test box obscuring particles, shared fixture output paths, the
default map choice without an Analysis file, and the GPU capture/depth issue
described above. Final reports supersede those intermediate results. No unrelated
bug fixes were included.

## Documentation and suggested example

Among user-facing documentation, only
[the parameter reference](../../../../FRELLED%206/docs/ANIMATION_ENDPOINT_PARAMETERS.md)
was edited. The internal help, longer display-file guide and both example scripts
remain unchanged. All five Markdown links in the guide resolve to existing local
files (three unique targets). Rhys's MD Markdown Viewer & Editor scrolls to the
top instead of opening them, suggesting a viewer link-handling problem. Retain
the portable relative paths. Open the target files directly in that app, or use
a preview supporting local relative links, such as
[VS Code's Markdown preview](https://code.visualstudio.com/docs/languages/markdown).

Suggested additions inside `custom_values()` in a copy of `animate_display.py`:

```python
PARTICLE_OPACITY = 0.2 + 0.6*t
PARTICLE_RGB = [1-t, 0, t]
PARTICLE_SIZE = 0.5 + 1.5*t
```

Its existing return already includes uppercase local names, so no return change
is needed. For a particle-only setup, also change the existing FITS `OPACITY`
formula to `None`. Colour must use "Custom" for the RGB example to be visible.
Prepare the GUI animation again after changing endpoints or fixed settings.
