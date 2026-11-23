# Eevee lookup shader details

FRELLED displays a FITS volume using stacks of image-textured planes. Depending on the viewing direction, it chooses an appropriate projection and draws the slices in the corresponding order. Each image contains a scalar representation of the data, rather than its final colour. The material turns that scalar into emission colour and transparency.

The lookup shader speeds up this last calculation. It retains the existing slices, images, projection choice and transparency blending. It is not a replacement volume ray tracer, and it does not send the FITS array directly to a new custom GPU renderer.

## Why the original graph costs time

The general appearance graph has quite a lot to do for every shaded sample. It decodes the stored linear or logarithmic image value, applies the live opacity and colour ranges, handles independent logarithmic mappings, changes brightness and contrast, selects a colour scheme, applies the base-colour tint, and calculates the final opacity and "Clip alpha" cutoff.

These operations can involve logarithms, exponentials, branches represented by node mixtures, and reads from control or colour-scheme textures. Even though the graph is shared by many materials, its work still has to be evaluated for the fragments being drawn. Many transparent slices can cover the same screen pixel, multiplying that work. Sharing a node group saves duplication in the scene, but does not make all those fragment calculations happen only once.

## A finite set of possible inputs

PNG16 has only **65,536 possible stored scalar values**. Given a particular set of appearance controls, every one of those values always maps to the same colour and opacity.

FRELLED therefore calculates the complete mapping on the CPU when the appearance changes. It evaluates all 65,536 normalised values, including the stored encoding, independent ranges and logarithmic choices, brightness/contrast, colour scheme, tint, zero masking and opacity cutoff.

The result is a 256 × 256 RGBA image:

| Channels | Contents |
| --- | --- |
| R, G, B | Final emission colour, including the base-colour tint |
| A | Final individual-slice opacity |

The calculation uses higher-precision intermediate arrays and stores the finished table as float32. Its uncompressed RGBA pixel payload is approximately **1 MiB**, shared by the slices using that appearance group. The image uses "Non-Color" and channel-packed alpha, so Blender treats the values as a control table without applying an image colour transform or using alpha to alter the stored RGB values.

PNG8 fits the same table exactly. Its normalised code `n/255` corresponds to PNG16 index `257 × n`, so a separate lower-resolution table is unnecessary.

## The smaller node graph

At drawing time, the scalar image is still sampled using nearest interpolation. The lookup branch converts the resulting scalar `s` into an integer table index:

```text
k = floor(s × 65535 + 0.5)
column = k modulo 256
row = floor(k / 256)
```

The texture coordinates point to the centre of that entry:

```text
u = (column + 0.5) / 256
v = (row + 0.5) / 256
```

The lookup texture also uses "Closest" interpolation. Interpolating between neighbouring entries would be inappropriate near sharp opacity cutoffs or colour-scheme boundaries. The half-texel offsets ensure that the requested entry is sampled at its centre.

The texture's RGB output feeds an Emission node. Its alpha feeds a Mix Shader combining Transparent BSDF with that emission. This is the same transparency model described in [How opacity accumulates](technical-opacity.md), but the expensive mapping has already been calculated.

The GPU still performs scalar sampling, index arithmetic, a lookup, shading and blending. The saving comes from replacing repeated transfer calculations across many fragments with a single precomputed texture read.

## Updates and fallback

FRELLED records a signature of the encoding and appearance settings. An opacity, range or colour change updates the existing lookup image's pixels. Ordinary navigation and projection changes do not recalculate the table. The node graph is not rebuilt for every slider movement, and unchanged output connections are retained to avoid unnecessary shader recompilation.

The current lookup route is selected for **one FITS volume in 3D, using full-precision PNG8 or PNG16 textures**. Float TIFF/EXR, half-precision textures, velocity colouring, paired-component displays, multiple volumes and opaque 2D display retain the general shader. An unrepresentable or nonfinite table also falls back to that route.

This restriction matters. Enumerating PNG codes gives a complete finite input domain. An arbitrary float image is not restricted to that grid, and rounding it onto a PNG16 table could discard information. FRELLED therefore does not apply this optimisation indiscriminately.

The original appearance graph remains available in the same group behind an "Existing appearance" reroute. Switching routes changes the output connection rather than destroying the fallback. The lookup image is owned by its dataset and packed with supported project saves, so reopening a project retains the table.

## Precision and performance

The lookup implements the same intended transfer calculation, with the usual finite-precision differences between CPU calculations and GPU shader arithmetic. It cannot recover distinctions already lost when [encoding the slice images](technical-encoding.md). It can avoid some small residuals caused by evaluating a long numerical graph on the GPU.

The improvement is greatest when transfer calculations are a substantial part of the drawing cost. It does not reduce slice count, geometry, the original cube's texture memory, or the cost of blending many overlapping planes. "Sparse factor" and "Viewport pixel size" address different costs and can still be useful. The benefit therefore depends on the graphics card, viewport and scene, rather than being a fixed speed multiplier.

Implementation reference: `viewer/lookup_transfer.py` builds and selects the lookup branch. `viewer/transfer.py` and `viewer/palettes.py` define the CPU mapping. `viewer/geometry.py` and `viewer/volumes.py` update the appropriate appearance groups.
